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

"""Ensure notebook observations detect content and publication regressions."""

from base64 import b64encode
import json

from compatibility.notebooks import extract
from compatibility.runner import compare


def page(site, *, output="  exact  output\n", source="demo.ipynb", image=b"image", control="Copy", widget_value=5):
    """Write authored content alongside independent runtime and metadata probes."""
    site.mkdir(exist_ok=True)
    image_url = "data:image/png;base64," + b64encode(image).decode()
    facts = {"title": "Notebook", "meta": {"description": "Notebook metadata"}, "toc": [{"title": "Heading", "url": "#heading", "level": 1, "children": []}]}
    state = {"state": {"slider": {"state": {"value": widget_value}}}}
    (site / "index.html").write_text(
        '<link rel="canonical" href="https://example.test/docs/guide/">'
        '<article class="md-content__inner"><div class="jupyter-wrapper">'
        '<div class="jp-Notebook" data-jp-theme-light="true">'
        '<div class="jp-MarkdownCell"><h1 id="heading">Heading'
        '<a class="anchor-link" href="#heading">¶</a></h1>'
        f'<img src="{image_url}" alt="Attachment"></div>'
        '<div class="jp-InputArea"><pre>  indented = 1\n</pre>'
        f'<button class="notebook-copy">{control}</button>'
        '<div class="clipboard-copy-txt">unrendered duplicate</div></div>'
        f'<div class="jp-OutputArea-output"><pre>{output}</pre></div>'
        '</div></div></article>'
        f'<script id="compatibility-notebook">{json.dumps(facts)}</script>'
        f'<a data-notebook-source href="{source}">Download</a>'
        f'<script type="application/vnd.jupyter.widget-state+json">{json.dumps(state)}</script>',
        encoding="utf-8",
    )
    return site


def test_notebook_extraction_retains_metadata_headings_code_and_outputs(tmp_path):
    site = page(tmp_path / "site")

    observed = extract(site)["pages"]["index.html"]

    assert observed["title"] == "Notebook"
    assert observed["meta"] == {"description": "Notebook metadata"}
    assert observed["headings"] == [{"level": "h1", "id": "heading", "text": "Heading"}]
    assert observed["inputs"] == ["  indented = 1"]
    assert observed["outputs"] == ["  exact  output"]
    assert observed["toc"] == [{"title": "Heading", "url": "#heading", "level": 1}]
    assert observed["source"] == "https://example.test/docs/guide/demo.ipynb"


def test_prompt_display_styles_preserve_direction_and_execution_count(tmp_path):
    # Upstream and native prompts use different spacing and punctuation.
    site = page(tmp_path / "site")
    html = (site / "index.html").read_text()
    prompts = ('<div class="jp-InputPrompt">In&nbsp;[1]:</div>'
               '<div class="jp-InputPrompt"><span>In </span>[1]</div>'
               '<div class="jp-OutputPrompt">Out[2]:</div>'
               '<div class="jp-InputPrompt">In&nbsp;[&nbsp;]:</div>'
               '<div class="jp-InputPrompt">unexpected prompt</div>')
    (site / "index.html").write_text(html.replace('<div class="jp-Notebook"', prompts + '<div class="jp-Notebook"'))

    observed = extract(site)["pages"]["index.html"]["prompts"]

    assert observed == ["In[1]", "In[1]", "Out[2]", "In[]", "unexpected prompt"]


def test_copy_controls_are_excluded_but_changed_output_remains_visible(tmp_path):
    left = extract(page(tmp_path / "left"))
    right_site = page(tmp_path / "right", control="Different UI control")

    assert not compare(left, extract(right_site), [])

    page(right_site, output="CHANGED")
    assert "CHANGED" in compare(left, extract(right_site), [])


def test_embedded_image_bytes_and_widget_state_are_retained(tmp_path):
    left = extract(page(tmp_path / "left"))
    right_site = page(tmp_path / "right", image=b"corrupted", widget_value=9)

    difference = compare(left, extract(right_site), [])

    assert "sha256" in difference
    assert '"value": 9' in difference


def test_download_bytes_and_missing_sources_remain_observable(tmp_path):
    left_site = page(tmp_path / "left")
    right_site = page(tmp_path / "right")
    (left_site / "demo.ipynb").write_bytes(b"original notebook")
    (right_site / "demo.ipynb").write_bytes(b"corrupt notebook")
    left = extract(left_site)

    assert compare(left, extract(right_site), [])

    (right_site / "demo.ipynb").unlink()
    assert "demo.ipynb" in compare(left, extract(right_site), [])


def test_widget_difference_cannot_hide_a_broken_download_url(tmp_path):
    left = extract(page(tmp_path / "left"))
    right = extract(page(tmp_path / "right", source="wrong.ipynb", widget_value=9))
    rule = {"path": "/pages/index.html/widget_states/0/state/slider/state/value", "mkdocs": 5, "zensical": 9, "reason": "A fixture-specific widget state difference is accepted."}

    difference = compare(left, right, [rule])

    assert "wrong.ipynb" in difference
