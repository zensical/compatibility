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

# Observed differences

These are specific baseline boundaries, not whole-case exemptions. Exact
pairs live in `case.json`; changed or resolved pairs fail until reviewed.

| Surface | Current contract |
| --- | --- |
| Blog home titles | Native retains the configured navigation label; upstream usually shows only the site title. Exact titles remain checked. |
| Blog navigation labels | `navigation-title` and `root-flat` preserve specific heading/configuration differences. |
| Empty blog / pagers | Exact empty archive and empty pager differences are recorded. Routes and contents remain compared. |
| Continuation ancestors | Native retains a view label upstream omits on some author/archive/category continuation pages. |
| Blog raw HTML assets | Native resolves assets from the post source directory; upstream uses the generated route or view. Exact URL and excerpt fields are recorded. |
| Git author site sorting | Site contribution order is descending in native and ascending upstream when contribution and line-count displays are disabled. Exact ordered records, rendered links, items, and text are checked. |
| Git co-author mailmaps | Mailmap identities are applied to co-author trailers by native. Original trailer names and emails are retained upstream. Exact metadata and rendered identity fields are checked. |
| Ignored Git site authors | Ignored identities are omitted from native site output. Zero-line identities are retained upstream. Only the exact additional identity, list item, link, and resulting summary text are accepted. |
| Git authors fallback | Empty summary variables are supplied by native on fallback. Those variables are left undefined upstream. Exact template-default text pairs are checked; inline placeholders and absent `git_info` must match. |
| Authors YAML | Upstream publishes `blog/people.yml`; native treats it as internal configuration. Other output files remain compared. |
| Meta bookkeeping | Public metadata matches; native omits Material's private `__extends`. |
| Generated meta descriptions | Generated metadata is HTML-escaped upstream and retained as plain text by Zensical. Exact metadata pairs and matching rendered descriptions are checked. |
| Meta-description fallback lengths | Upstream entity lengths are used for fallback; text lengths are used by Zensical. Exact metadata and site-fallback pairs are checked. |
| Pre-escaped meta descriptions | Pre-escaped front matter is decoded upstream and retained literally by Zensical's UI escaping. Exact rendered description and CSV field pairs are checked. |
| Tags export | Native deliberately omits the configured legacy JSON export. |
| Tags hierarchy / shadow listings | The demo records exact child heading-depth and default shadow-membership differences. Named shadow listings stay observed. |
| Disabled tags | In Zensical 0.0.67, `tags.enabled: false` still renders metadata tag labels. The isolated control checks the exact visible label difference on cold/warm builds before reporting xfail. |
| Disabled search | Native emits an empty search index; MkDocs emits no index. Both remove the UI and all indexed sections. Exact index presence remains checked. |
| Headingless search titles | Native uses the explicit navigation label for the root search result; Material uses the front matter title. The exact title pair is checked; section content and targets remain compared. |
| Audio controls | Upstream adds controls even when disabled. Native honors `audio_controls: false`; only the exact controls flags are accepted differences. |
| Callout aliases | `important` and `caution` are mapped to other types by the upstream plugins. Their original type names are retained by Zensical. Exact class pairs are checked; titles, content, and expansion states remain compared. |
| Lightbox defaults | Default width, height, and caption-position attributes are omitted by Zensical. Only their exact absence is accepted. Configured dimensions and captions remain compared. |
| Lightbox page opt-out | Page metadata `glightbox: false` is ignored by the candidate. Exact unwanted image wrappers are checked on cold/warm builds before xfail is reported. |
| Hidden weighted sections | A previous-page link to a hidden section index is emitted by Zensical but omitted upstream. Both `headless_included` values are checked before xfail is reported. Navigation, publication, and all other page connections remain compared. |
| Awesome-nav unlisted pages | Core `not_in_nav` pages are filtered before glob matching by MkDocs awesome-nav and restored by Zensical. Exact additional navigation entries and `nav.pages` memberships are checked before xfail is reported. Explicit unlisted entries are rejected by MkDocs in strict mode; the specific diagnostic and successful native output are required. |
| Literate-nav unpublished entries | Directory inference retains excluded and draft links with a `None` title in MkDocs. Those entries are removed by Zensical. Exact navigation entries and `nav.pages` memberships are checked before xfail is reported; routes, sitemap, and search remain compared. |
| Leading exclamation marks | A leading `!` is percent-encoded by MkDocs and retained literally by Zensical. Exact canonical, sitemap, and search URL differences are checked with both URL modes before xfail is reported. |
| Cached table data | A changed CSV cell is retained by the native Markdown cache. The exact stale cell and visible text are checked before xfail is reported. Recovery is required after a clean build. |
| Include-markdown processing order | Included files are expanded after native macros, data interpolation, and table-reader, as with plain Snippets. Included expressions are processed upstream. Exact visible text and table contents are checked, including source and data edits. |
| Include-markdown relative URLs | Relative links and image paths are rewritten from the included source directory upstream. Literal URLs are retained by native Snippets. Exact destinations are checked with both URL modes; the disabled rewrite control must match. |
| Include-markdown options | Global heading offsets and per-inclusion section boundaries and heading offsets are ignored natively. Whole-file text and original heading levels are required by exact assertions. |
| Include-markdown discarded indentation | The first includer line remains indented upstream with `preserve_includer_indent=false`. All includer indentation is removed natively. Exact code and visible text are checked. |
| Include-markdown Snippets precedence | Explicit `dedent_subsections=false` overrides mapped native dedenting. The configured base path restriction is also retained. Exact code or the specific native missing-snippet diagnostic and successful oracle output are required. |
| Privacy fragments | Earlier image fragments are accumulated on shared upstream File objects. Each fragment is retained independently by native privacy. Exact image and resource URL pairs are required before xfail is reported. |
| Privacy custom media | Dependencies are discovered through custom expressions upstream, but only CSS and JavaScript are patched. Custom text resources are also patched natively. Exact local and downloaded text pairs are checked. |
| Privacy JavaScript dependencies | Root-relative URLs with the site's base path are emitted by Zensical so dependencies resolve from nested pages and local previews. Exact differences from upstream relative and deployment-host URLs are checked. |
| Privacy and cached minification | A remote CSS dependency is retained by the upstream minifier with `cache_safe` enabled. A local dependency is emitted natively. The exact URL pair is checked; asset references and emitted-byte fingerprints remain compared. |
| Privacy and lightbox wrappers | Default wrapper dimensions and caption position are emitted upstream, while href is retained only in the native wrapper. Only the exact attribute presence/value pairs are accepted in both plugin orders. |
| Offline search files | `search/search_index.js` and `search/search_index.json` are emitted upstream; `search.js` and `search.json` are emitted by Zensical. Each script must contain its corresponding JSON data. With search disabled, an empty script is emitted only by Zensical. |
| LLM Markdown syntax | Equivalent escaping, angle-bracket link destinations, and block spacing are normalized through Markdown parsing. File membership, element structure, text, targets, order, and code whitespace remain compared. |
| Inline media text | Upstream replacement drops following text from Markdown and raw HTML, including the search index. Native preserves and indexes it; only the named trailing tokens may differ. |
| RSS blog summaries | Four description fields differ only in whitespace between heading and paragraph. |
| Social typography | Only two named cards allow mean RGB error 4 instead of 1; measured maximum is about 3.636. Metadata, paths and sizes must match. |
| Social cached SVG | Upstream retains red pixels after the SVG edit; native renders blue. SVG/title checkpoints require one exact decoded pixel pair plus separate lifecycle expectations. Layout editing returns to normal comparison. |
| Social custom context | Oracle must emit both cards and `page.file.src_uri` metadata; native must reject with its layout-expression undefined-value diagnostic. Only then is this case xfailed. Other diagnostics, timeouts, native success and oracle failures fail normally. |
| Macros metadata titles | Rendered metadata titles are supplied to theme templates by native; source metadata titles are retained by MkDocs Macros. Exact source/rendered pairs are checked. |
| Macros duplicate navigation | The explicit label on a duplicate page reference is retained by native. The first page title is reused by MkDocs. The exact duplicate label pair is checked. |
| Macros syntax diagnostics | The source line label is worded differently. The exact label pair, line number, error message, and source code are checked. |
| Macros nested YAML | Earlier nested mapping keys are retained by MkDocs Macros and replaced by native. The exact missing-key difference is checked before xfail is reported. |
| Macros local import errors | Import errors inside the default `main.py` are ignored by MkDocs Macros and rejected by native. Oracle output and the native dependency diagnostic are checked before xfail is reported. |
| Notebook source downloads | Source URLs are omitted natively when `include_source` is disabled. Reserved source filename characters are percent-encoded when downloads are published. Exact URL pairs and source bytes are checked. |
| Notebook Jupytext metadata | Jupytext kernel declarations are retained as page metadata upstream. Only first-cell page front matter is exposed by Zensical. Authored page metadata remains compared. |
| Notebook site math | MathJax is always injected upstream. With site Markdown processing, math is owned by configured site extensions and JavaScript in Zensical. Exact loader presence and configured URLs remain observed. |
| Notebook embedded images | Local images are also embedded in native site Markdown mode. Upstream image URLs remain external in that mode. Exact image URL/byte pairs and edit/deletion behavior are checked. Missing image URLs are rebased from the notebook source directory natively. |
| Notebook MathJax URLs | Relative custom component URLs are rebased from the notebook source by Zensical and from the rendered page upstream. Exact resolved URLs are checked. |
| Notebook sanitization | Active Markdown and rich-output scripts are retained upstream with site Markdown processing. Those scripts are escaped by Zensical's sanitization pass. Exact heading, text, output, script-presence, and token differences are checked. |
| Notebook empty tag lists | An empty removal list is indexed unconditionally upstream. The specific `IndexError` diagnostic and successful native output are required. |

## Expansion findings

These MkDocs/plugin differences describe verified improvements in Zensical.
Their tests pass after validating exact differences and all other contracts:

| Surface | Verified behavior |
| --- | --- |
| API generation and exclude order | Putting exclude before api-autonav publishes the excluded module upstream, including search and inventory. Native excludes it in either order. |
| AutoAPI defaults | Upstream omits Home, collapses package children and publishes generated summary Markdown as a page. Native retains the hierarchy and treats generated summaries as control files. |
| AutoAPI + literate-nav + exclude | Upstream generated summary retains the excluded link and fails strict mode with the specific missing-target warning. Native builds without that API page. |
| Retained HTTP RSS | Upstream retains old item versions, duplicates current items on rebuilds and keeps deleted-page items. Native emits only current published pages. Exact item contents and occurrence counts are checked at each checkpoint. |
| Disabled tag listings | Material links a tag label to a missing listing fragment. Native keeps the label unlinked. The exact MkDocs link and native absence remain checked. |
| Excluded extra templates | Configured extra templates are evaluated by MkDocs despite `exclude_docs` or `draft_docs` matches. They are skipped before evaluation by Zensical. The specific MkDocs undefined-function diagnostic and successful native publication contracts are required. |

The new publishing compositions use `social.concurrency: 1`. Default upstream
concurrency timed out twice during the shared inherited-color rebuild; those
failures remain failures in the saved experiment runs. See [expansion](expansion.md)
for evidence and a bounded concurrency probe. No timeout is treated as xfail.

## Semantic normalization

- Authorship summary whitespace and list-item boundaries are normalized. Author and link order, duplicate items, link targets, complete committed timestamps, line counts, contributions, and all `git_info` fields are retained. Only the changing timestamp of a `not.committed.yet` identity is replaced with `<worktree>` after its format is validated. Names, emails, counts, and contributions remain compared.

- Meta-description CSV data rows are sorted because builder traversal order differs. Empty records from upstream Windows newline translation are ignored. Embedded CRLF field endings are normalized to LF. Headers, duplicate rows, URLs, empty fields, and other decoded field content are retained.

- Internal links are resolved before comparing destinations; queries and
  fragments remain checked.
- Blog excerpt whitespace is collapsed. Permalink controls, page tag badges
  and the reserved `__skip` heading ID are excluded from visible text/IDs.
  Full post text, headings, links and images remain checked. View-level theme
  prev/next traversal and theme/search implementation files are outside this
  extractor; post relations remain observed.
- RSS channel build timestamps and generator strings are omitted. Item dates,
  content and order remain checked. Field order is canonicalized without
  reordering repeated items or categories.
- Material uses a set for equally close tag targets. Ties are sorted for
  comparison; membership, nearer-before-farther ranking and the primary
  rendered link's membership in the nearest group are enforced.
- Social compares decoded pixels, independent of PNG encoding. Full images
  remain in artifacts.

- Navigation ignores an empty child `<nav>` container, preserving every
  actual child, label, link and group. Links resolve from the real homepage
  canonical URL, including site URL subpaths.
- Search comparison aggregates records by page URL and checks explicit
  fixture tokens in `publication`, after validating every published page and
  fragment target. The focused `search` extractor retains section titles,
  full locations, tags and per-section fixture tokens. Segmentation, ranks and
  full search-engine equivalence are outside these contracts; complete original
  indexes remain in artifacts.
- Material's private metadata `__extends` paths use `/` in reports on every
  operating system. The full inheritance path sequence remains checked.
- RSS item enclosures are observed separately from other child fields so
  missing attachments cannot shift description/date/link pointers. Repeated
  enclosures keep their original order and attributes.
- HTTP server binding origins are restored to the shared fixture `site_url`
  before semantic comparison. Paths, queries and fragments stay intact;
  actual bind URLs and downloaded HTTP responses are recorded.

- The privacy fixture origin is retained as `privacy.test`; the actual loopback proxy authority is normalized if it occurs in selected extractors. Redundant leading `./` URL prefixes and six-character asset digests are normalized by `privacy`. Fingerprint validity is retained after comparison with emitted bytes. Paths, query digests, fragments, attributes, dependency URLs, and binary hashes remain observed. Actual request counts and origins are retained in separate HTTP artifacts.
