# Copyright (c) 2026 Zensical and contributors

# SPDX-License-Identifier: MIT
# All contributions are certified under the DCO

# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to
# deal in the Software without restriction, including without limitation the
# rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
# sell copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
# IN THE SOFTWARE.

"""Keep authorship regressions and deterministic Git fixtures observable."""

import copy
import json
from pathlib import Path

import pytest

from compatibility import runner
from compatibility.git_authors import extract

PAGE = '<span class="git-page-authors git-authors"><a href="mailto:alice@example.test">Alice</a></span>'
SITE = '<span class="git-authors"><ul><li><a href="mailto:alice@example.test">Alice</a>: 4 lines (100.0%)</li></ul></span>'


def metadata():
    """Return one author's complete page and site statistics."""
    author = {
        "name": "Alice", "email": "alice@example.test",
        "last_datetime": "Mon Jan  1 12:34:56 2024 +0200",
        "lines": 4, "lines_all_pages": 4,
        "contribution": "100.0%", "contribution_all_pages": "100.0%",
    }
    return {"page_authors": [author], "site_authors": [copy.deepcopy(author)]}


def write_page(site, info, *, page=PAGE, listing=SITE):
    """Write independently observable template and inline probes."""
    (site / "index.html").write_text(
        '<div id="compatibility-git-content">' + page + '</div>'
        '<div data-git-authors-summary="page">' + page + '</div>'
        '<div data-git-authors-summary="site">' + listing + '</div>'
        '<script id="compatibility-git-info" type="application/json">' + json.dumps(info) + '</script>',
        encoding="utf-8",
    )


def test_all_author_fields_and_rendered_summaries_are_observed(tmp_path):
    info = metadata()
    write_page(tmp_path, info)

    observed = extract(tmp_path)["pages"]["index.html"]

    assert observed["info"] == info
    assert observed["summaries"]["page"] == {
        "present": True, "text": "Alice",
        "links": [{"text": "Alice", "href": "mailto:alice@example.test"}], "items": [],
    }
    assert observed["summaries"]["site"]["items"] == ["Alice: 4 lines (100.0%)"]
    assert observed["inline"] == [observed["summaries"]["page"]]
    assert observed["unresolved"] == []


@pytest.mark.parametrize(("field", "changed"), [
    ("name", "Bob"), ("email", "bob@example.test"),
    ("last_datetime", "Tue Jan  2 12:34:56 2024 +0200"),
    ("lines", 2), ("lines_all_pages", 9),
    ("contribution", "50.0%"), ("contribution_all_pages", "33.33%"),
])
def test_author_data_changes_cannot_be_hidden_by_summary_normalization(tmp_path, field, changed):
    info = metadata()
    write_page(tmp_path, info)
    before = extract(tmp_path)

    info["page_authors"][0][field] = changed
    write_page(tmp_path, info)

    assert runner.compare(before, extract(tmp_path), [])


def test_link_targets_author_order_and_unresolved_tags_remain_observable(tmp_path):
    write_page(tmp_path, metadata())
    before = extract(tmp_path)

    write_page(tmp_path, metadata(), page=PAGE.replace("mailto:alice@example.test", "mailto:wrong@example.test"))
    assert "wrong@example.test" in runner.compare(before, extract(tmp_path), [])

    bob = PAGE.replace("Alice", "Bob").replace("alice@example.test", "bob@example.test")
    write_page(tmp_path, metadata(), page=PAGE + bob)
    ordered = extract(tmp_path)
    write_page(tmp_path, metadata(), page=bob + PAGE)
    assert runner.compare(ordered, extract(tmp_path), [])

    write_page(tmp_path, metadata(), page="{{ GIT_PAGE_AUTHORS }}")
    assert extract(tmp_path)["pages"]["index.html"]["unresolved"] == ["{{ GIT_PAGE_AUTHORS }}"]
    assert runner.compare(before, extract(tmp_path), [])


def test_equivalent_list_whitespace_is_normalized_but_duplicates_are_retained(tmp_path):
    write_page(tmp_path, metadata())
    before = extract(tmp_path)

    spaced = SITE.replace("<li>", "\n  <li>").replace("</li>", "</li>\n")
    write_page(tmp_path, metadata(), listing=spaced)
    assert extract(tmp_path) == before

    repeated = SITE.replace("</ul>", '<li><a href="mailto:alice@example.test">Alice</a>: 4 lines (100.0%)</li></ul>')
    write_page(tmp_path, metadata(), listing=repeated)
    assert runner.compare(before, extract(tmp_path), [])


def test_only_worktree_clock_timestamps_are_normalized(tmp_path):
    info = metadata()
    for authors in info.values():
        authors[0].update(name="Not Committed Yet", email="not.committed.yet")
    write_page(tmp_path, info)
    before = extract(tmp_path)

    for authors in info.values():
        authors[0]["last_datetime"] = "Tue Jan  2 12:34:56 2024 +0200"
    write_page(tmp_path, info)
    assert extract(tmp_path) == before
    assert before["pages"]["index.html"]["info"]["page_authors"][0]["last_datetime"] == "<worktree>"

    # Worktree counts and malformed timestamps must still fail comparison.
    info["page_authors"][0]["lines"] = 99
    write_page(tmp_path, info)
    assert runner.compare(before, extract(tmp_path), [])

    info["page_authors"][0]["last_datetime"] = "invalid timestamp"
    write_page(tmp_path, info)
    with pytest.raises(AssertionError, match="invalid uncommitted timestamp"):
        extract(tmp_path)


@pytest.mark.parametrize("missing", ["compatibility-git-info", "data-git-authors-summary", "compatibility-git-content"])
def test_missing_probes_are_rejected(tmp_path, missing):
    write_page(tmp_path, metadata())
    path = tmp_path / "index.html"
    path.write_text(path.read_text().replace(missing, "missing-probe"), encoding="utf-8")

    with pytest.raises(AssertionError, match="probe missing"):
        extract(tmp_path)


def test_null_metadata_does_not_hide_empty_or_undefined_summaries(tmp_path):
    write_page(tmp_path, None, page="__UNDEFINED__", listing="__UNDEFINED__")
    before = extract(tmp_path)

    write_page(tmp_path, None, page="", listing="")
    after = extract(tmp_path)

    assert before["pages"]["index.html"]["info"] is None
    assert after["pages"]["index.html"]["info"] is None
    assert runner.compare(before, after, [])


def history():
    """Define a fixed two-author history using fixture mutations."""
    return [
        {"author": "Alice", "email": "alice@example.test", "date": "2024-01-01T12:34:56+0200", "message": "Create", "paths": ["docs"]},
        {"author": "Bob", "email": "bob@example.test", "date": "2024-02-02T01:02:03-0500", "message": "Edit", "paths": ["docs/index.md"], "mutations": [{"path": "docs/index.md", "before": "Original", "after": "Revised"}], "revision_file": "ignored.txt"},
    ]


@pytest.mark.parametrize("default_newline", ["\n", "\r\n"])
def test_git_histories_are_independent_reproducible_and_ignore_host_identity(tmp_path, monkeypatch, default_newline):
    # Windows newline translation is simulated so source byte regressions are detected on every OS.
    write_text = Path.write_text

    def write_with_default_newline(path, data, *args, **kwargs):
        kwargs.setdefault("newline", default_newline)
        return write_text(path, data, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", write_with_default_newline)
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "wrong-repository"))
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Wrong author")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "invalid inherited date")
    hashes = []
    for name in ("mkdocs", "zensical"):
        project = tmp_path / name
        (project / "docs").mkdir(parents=True)
        (project / "docs/index.md").write_text("# Original\n\nAlice line.\n", encoding="utf-8", newline="\n")

        runner.prepare_history(project, history())

        hashes.append(runner.git_command(project, "rev-parse", "HEAD"))
        assert (project / "ignored.txt").read_bytes() == (hashes[-1] + "\n").encode("utf-8")
        assert runner.git_command(project, "log", "-1", "--format=%an|%ae|%aI") == "Bob|bob@example.test|2024-02-02T01:02:03-05:00"

        # LF source bytes, including empty lines, must be preserved through mutation and commit.
        assert (project / "docs/index.md").read_bytes() == b"# Revised\n\nAlice line.\n"
        assert runner.git_command(project, "show", "HEAD:docs/index.md") == "# Revised\n\nAlice line."

    assert hashes[0] == hashes[1]


def test_commit_checkpoint_records_a_pending_edit_without_another_source_change(tmp_path):
    (tmp_path / "docs").mkdir()
    page = tmp_path / "docs/index.md"
    page.write_text("# Original\n", encoding="utf-8")
    runner.prepare_history(tmp_path, history())
    before = runner.git_command(tmp_path, "rev-parse", "HEAD")
    page.write_text("# Pending edit\n", encoding="utf-8")
    pending = page.read_bytes()

    commit = history()[1] | {"author": "Carol", "email": "carol@example.test", "mutations": []}
    runner.commit_history(tmp_path, commit)

    assert page.read_bytes() == pending
    assert runner.git_command(tmp_path, "rev-parse", "HEAD") != before
    assert runner.git_command(tmp_path, "log", "-1", "--format=%an") == "Carol"


@pytest.mark.parametrize("path", ["../outside", ".git/config", "/absolute", ".", r"\rooted", r"C:\absolute", "C:relative", r"\\server\share\file", r"..\outside", r".git\config"])
@pytest.mark.parametrize("field", ["paths", "revision_file"])
def test_git_fixture_paths_must_stay_inside_the_project(path, field):
    commits = history()
    commits[0][field] = [path] if field == "paths" else path

    with pytest.raises(AssertionError, match="Git path escapes project"):
        runner.validate_history(commits)
