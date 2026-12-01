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

"""Observe rendered authorship summaries and public template data."""

import json
import re
from pathlib import Path

from compatibility.checks import html, routes


def summary(node) -> dict:
    """Keep author order, rendered text, link targets, and list items."""
    items = [" ".join(item.get_text().split()) for item in node.select("li")]
    return {
        "present": node.select_one(".git-authors") is not None or "git-authors" in node.get("class", []),
        "text": " ".join(items) if items else " ".join(node.get_text().split()),
        "links": [{"text": link.get_text(), "href": link.get("href")} for link in node.select("a")],
        "items": items,
    }


def extract(site: Path) -> dict:
    """Read output probes without importing either generator or plugin."""
    pages = {}
    for route in routes(site):
        soup = html(site / route)
        marker = soup.select_one("#compatibility-git-info")
        assert marker is not None, f"Git authors metadata probe missing: {route}"
        info = json.loads(marker.get_text())
        if info is not None:
            assert set(info) == {"page_authors", "site_authors"}, f"invalid Git authors metadata: {route}"
            for authors in info.values():
                for author in authors:
                    # Only the build-clock timestamp of uncommitted lines is
                    # normalized; identity, counts, and contributions are retained.
                    if author["email"] == "not.committed.yet" and author["last_datetime"] is not None:
                        assert re.fullmatch(r"[A-Z][a-z]{2} [A-Z][a-z]{2} [ 0-9][0-9] \d{2}:\d{2}:\d{2} \d{4} [+-]\d{4}", author["last_datetime"]), "invalid uncommitted timestamp"
                        author["last_datetime"] = "<worktree>"
        summaries = {}
        for kind in ("page", "site"):
            probe = soup.select_one(f'[data-git-authors-summary="{kind}"]')
            assert probe is not None, f"Git authors {kind} summary probe missing: {route}"
            summaries[kind] = summary(probe)
        content = soup.select_one("#compatibility-git-content")
        assert content is not None, f"Git authors inline probe missing: {route}"
        pages[route] = {
            "info": info,
            "summaries": summaries,
            "inline": [summary(node) for node in content.select(".git-authors")],
            "unresolved": re.findall(r"\{\{\s*git_(?:page|site)_authors\s*\}\}", content.get_text(), flags=re.IGNORECASE),
        }
    return {"pages": pages}
