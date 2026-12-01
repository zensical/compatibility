<!--
Copyright (c) 2026 Zensical and contributors

SPDX-License-Identifier: MIT
All contributions are certified under the DCO

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to
deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
sell copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE SOFTWARE.
-->

# Git authors coverage

The baseline is pinned to `mkdocs-git-authors-plugin==0.10.0`. Authorship is compared with Zensical's native implementation through the public CLIs in separate environments.

## Fixtures

Twenty-one isolated cases and one exclusion-plugin combination are provided. Independent Git repositories are created for both builder copies. Fixed author and committer identities, timestamps, and source mutations are declared in `case.json`. Git must be available on `PATH`.

The following behavior is checked:

- Page and site summaries, complete `git_info` records, committed author timestamps, line counts, and contribution percentages.
- Linked and plain names, custom `{name}` and `{email}` fields, escaped braces, and explicit contribution sorting.
- Empty-line counting, ignored authors, positive thresholds, and the exact threshold boundary. Single-author pages are retained.
- Co-author trailers, duplicate primary-author credit, primary-author mailmaps, and co-author mailmaps.
- Exact and recursive exclusions, ignored commits, untracked pages, and tracked empty pages.
- Disabled output, missing-repository rejection, fallback, and placeholders inside inline and fenced code.
- Cold and unchanged warm builds, pending source edits, commits without another source edit, and page removal.

An ignored revision's hash is written by the runner and supplied through `ignore_commits`. No tracked `.git` directories or host repository histories are used. Fixture creation and commit checkpoints are described in [the case format](cases.md#git-histories).

## Observations

Rendered summaries are observed independently from structured template data. Author order, link text and targets, list items, duplicate entries, complete committed timestamps, counts, percentages, and unresolved placeholders are retained.

Summary whitespace and list-item boundaries are normalized. Only the build-clock timestamp for `not.committed.yet` is replaced with `<worktree>`, after its timestamp format is validated. Its identity, counts, and percentages remain compared. Committed timestamps are never removed.

Four intentional differences are checked through exact pairs or exact additional members: site contribution sorting, co-author mailmap identities, ignored zero-line site identities, and fallback template-variable presence. Every other field remains compared. The contracts are listed under [observed differences](differences.md).

Missing probes, changed metadata, wrong links, reordered authors, duplicate summary items, malformed worktree timestamps, and unresolved placeholders are checked by extractor tests. Reproducible commit hashes, fixed identities, pending-edit commits, and invalid fixture paths are checked by history-helper tests.

Retained HTTP preview, `enabled_on_serve`, missing executables, shallow history, linked worktrees, symlinked source repositories, and generated pages are outside these paired build contracts. No internal cache-hit claim is made by unchanged warm output.

## Run the cases

A development candidate containing git-authors support must be selected:

```sh
.venv/bin/python -m pytest tests/test_plugins.py --combinations -k git-authors --zensical-python=../zensical-zensical/.venv/bin/python
```

Extractor and fixture-helper tests can be run without either builder:

```sh
.venv/bin/python -m pytest tests/test_git_authors.py
```
