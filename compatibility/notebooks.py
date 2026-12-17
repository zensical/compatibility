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

"""Compare notebook rendering, runtime configuration, and published sources."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

from compatibility.checks import html, routes


def _image(source: str, base: str) -> str | dict:
    """Fingerprint embedded bytes while retaining external image URLs."""
    if source.startswith("data:"):
        kind, payload = source.split(",", 1)
        return {"mime": kind.split(";", 1)[0][5:], "sha256": hashlib.sha256(base64.b64decode(payload)).hexdigest()}
    return urljoin(base, source)


def _output(node) -> str:
    """Retain preformatted output and exclude rich HTML wrapper whitespace."""
    preformatted = node.select_one("pre")
    if preformatted is not None:
        return preformatted.get_text().removesuffix("\n")
    return node.get_text().strip()


def _prompt(node) -> str:
    """Compare prompt direction and execution count across display styles."""
    text = node.get_text().strip()
    match = re.fullmatch(r"(In|Out)\s*\[\s*(\d*)\s*\]:?", text)
    if match:
        return f"{match.group(1)}[{match.group(2)}]"
    return text


def _toc(items: list) -> list:
    """Retain heading hierarchy while flattening the template's JSON probe."""
    result = []
    for item in items:
        result.append({name: item[name] for name in ("title", "url", "level")})
        result.extend(_toc(item["children"]))
    return result


def extract(site: Path) -> dict:
    """Observe notebook content, metadata, runtime URLs, and published sources."""
    pages = {}
    for route in routes(site):
        soup = html(site / route)
        canonical = soup.select_one('link[rel="canonical"]')
        base = canonical["href"] if canonical else "https://example.test/"
        article = soup.select_one("article.md-content__inner")
        assert article is not None, f"missing article: {route}"
        wrapper = article.select_one(".jupyter-wrapper")
        probe = soup.select_one("#compatibility-notebook")
        assert probe is not None, f"missing notebook metadata probe: {route}"
        facts = json.loads(probe.get_text())
        download = soup.select_one("a[data-notebook-source]")
        page = {"title": facts["title"], "meta": facts["meta"], "notebook": wrapper is not None,
                "source": urljoin(base, download["href"]) if download else None}
        if wrapper is not None:
            # UI controls, CSS, generated UUIDs, and script implementations are
            # excluded. Authored content and runtime configuration are retained.
            for control in wrapper.select(".anchor-link, .headerlink, .notebook-copy, .clipboard-copy-txt, .celltoolbar"):
                control.decompose()
            notebook = wrapper.select_one(".jp-Notebook")
            modern = soup.select_one("script[data-zensical-mathjax], script[data-mkdocs-jupyter-mathjax]")
            legacy = next((node for node in soup.select("script[src]") if "mathjax" in node["src"].lower()), None)
            mathjax = None
            if modern is not None:
                if modern.has_attr("data-mkdocs-jupyter-mathjax"):
                    mathjax = json.loads(modern["data-mkdocs-jupyter-mathjax"])
                else:
                    source = modern["data-mathjax-url"]
                    mathjax = {"url": source}
                mathjax = {"url": urljoin(base, mathjax["url"])}
            elif legacy is not None:
                mathjax = {"url": urljoin(base, legacy["src"])}
            page.update({
                "headings": [{"level": node.name, "id": node.get("id"), "text": node.get_text(" ", strip=True)} for node in wrapper.select("h1, h2, h3, h4, h5, h6")],
                "markdown": [node.get_text(" ", strip=True) for node in wrapper.select(".jp-MarkdownCell")],
                "inputs": [node.get_text().removesuffix("\n") for node in wrapper.select(".jp-InputArea pre")],
                "outputs": [_output(node) for node in wrapper.select(".jp-OutputArea-output")],
                "prompts": [_prompt(node) for node in wrapper.select(".jp-InputPrompt, .jp-OutputPrompt") if node.get_text(strip=True)],
                "images": [{"source": _image(node.get("src", ""), base), "alt": node.get("alt"), "title": node.get("title")} for node in wrapper.select("img")],
                "links": [{"text": node.get_text(" ", strip=True), "url": urljoin(base, node.get("href", ""))} for node in wrapper.select("a[href]")],
                "admonitions": [node.get_text(" ", strip=True) for node in wrapper.select(".admonition")],
                "math": [node.get_text() for node in wrapper.select(".arithmatex, .math")],
                "toc": _toc(facts["toc"]),
                "theme_light": notebook.get("data-jp-theme-light") if notebook else None,
                "mathjax": mathjax,
                "requirejs": any("require" in node["src"].lower() for node in soup.select("script[src]")),
                "widget_views": [json.loads(node.get_text()) for node in soup.select('script[type="application/vnd.jupyter.widget-view+json"]')],
                "widget_states": [json.loads(node.get_text()) for node in soup.select('script[type="application/vnd.jupyter.widget-state+json"]')],
                "unsafe_scripts": [node.get("id") for node in soup.select("script[data-compat-unsafe]")],
                "tokens": sorted(set(re.findall(r"\bCOMPAT_[A-Z_0-9]+\b", wrapper.get_text(" ")))),
            })
        pages[route] = page
    # Source and data bytes are retained separately from their download links.
    downloads = {path.relative_to(site).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in sorted(site.rglob("*")) if path.is_file() and path.suffix in {".ipynb", ".py", ".csv", ".dat"}}
    return {"pages": pages, "downloads": downloads}
