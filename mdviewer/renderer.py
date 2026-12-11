"""Local GFM-style rendering. No network or Qt dependency in this module."""
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
import re
import secrets
import unicodedata

from .math import math_plugin
from .alerts import alerts_plugin
from .emoji import emoji_plugin

import bleach
import yaml
from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

ASSETS = Path(__file__).parent / "assets"
DEFAULT_PAGE_WIDTH = 1100
MIN_PAGE_WIDTH = 640
MAX_PAGE_WIDTH = 2400
MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdown", ".mkd", ".txt"}
TABULAR_DELIMITERS = {".csv": ",", ".tsv": "\t"}
FRONT_MATTER_START = re.compile(r"\A\ufeff?---[ \t]*\r?\n")
FRONT_MATTER_END = re.compile(r"^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)", re.MULTILINE)


@dataclass(frozen=True)
class Heading:
    level: int
    title: str
    anchor: str


@dataclass(frozen=True)
class Document:
    html: str
    headings: list[Heading]
    words: int
    info: dict[str, str] = field(default_factory=dict)


def slugify(text: str) -> str:
    # Match GitHub's familiar heading anchors, including non-Latin letters.
    text = text.lower()
    text = "".join(c for c in text if c in "-_ " or unicodedata.category(c)[0] in "LN")
    return text.replace(" ", "-")


def highlight_code(code: str, language: str, _attrs: str = "") -> str:
    try:
        lexer = get_lexer_by_name(language, stripnl=False, ensurenl=False) if language else None
    except ClassNotFound:
        lexer = None
    if lexer is None:
        return "<pre><code>" + escape(code) + "</code></pre>"
    content = highlight(code, lexer, HtmlFormatter(nowrap=True))
    if not code.endswith("\n") and content.endswith("\n"):
        content = content[:-1]
    return f'<pre class="highlight"><code class="language-{escape(language, quote=True)}">{content}</code></pre>'


def can_view_path(path: Path) -> bool:
    suffix = path.suffix.lower()
    if suffix in MARKDOWN_SUFFIXES or suffix in TABULAR_DELIMITERS or suffix == ".ipynb":
        return True
    try:
        get_lexer_for_filename(path.name)
        return True
    except ClassNotFound:
        return False


def render_document(source: str, path: Path, theme: str = "light", **options) -> Document:
    """Render a document preview or display a text file as literal source code."""
    if "\x00" in source:
        raise ValueError("This appears to be a binary file. Please open a text or source file.")
    suffix = path.suffix.lower()
    if suffix == ".ipynb":
        from .notebook import render_notebook
        return render_notebook(source, path, theme, **options)
    if suffix in MARKDOWN_SUFFIXES:
        return render_markdown(source, path, theme, **options)
    if suffix in TABULAR_DELIMITERS:
        from .tabular import render_tabular
        return render_tabular(source, path, theme, delimiter=TABULAR_DELIMITERS[suffix], **options)
    try:
        lexer = get_lexer_for_filename(path.name, source, stripnl=False, ensurenl=False)
        code = highlight(source, lexer, HtmlFormatter(nowrap=True))
        # HtmlFormatter terminates the last display line even when the file does not.
        if not source.endswith("\n") and code.endswith("\n"):
            code = code[:-1]
        language = lexer.name
    except ClassNotFound:
        code = escape(source)
        language = "Plain text"
    body = (f'<p class="reader-source-label">{escape(path.name)} · {escape(language)}</p>'
            f'<pre class="highlight"><code>{code}</code></pre>')
    return _render_page(body, source, path, theme, [], **options)


def split_front_matter(source: str) -> tuple[str, dict[str, str]]:
    opening = FRONT_MATTER_START.match(source)
    if not opening:
        return source, {}
    closing = FRONT_MATTER_END.search(source, opening.end())
    if not closing:
        return source, {}
    try:
        metadata = yaml.safe_load(source[opening.end():closing.start()])
    except (yaml.YAMLError, ValueError, RecursionError):
        return source, {}
    if not isinstance(metadata, dict):
        return source, {}

    info = {}
    for key in ("title", "author", "tags"):
        value = metadata.get(key)
        if isinstance(value, str) and value.strip():
            info[key.capitalize()] = value.strip()
        elif key in ("author", "tags") and isinstance(value, list):
            entries = [item.strip() for item in value if isinstance(item, str) and item.strip()]
            if entries:
                info[key.capitalize()] = ", ".join(entries)
    return source[closing.end():], info


def render_markdown(source: str, path: Path, theme: str = "light", *,
                    page_width: int = DEFAULT_PAGE_WIDTH, heading_links: bool = False,
                    copy_code: bool = True, table_scroll: bool = True) -> Document:
    source, info = split_front_matter(source)
    body, headings = render_markdown_fragment(source)
    return _render_page(body, source, path, theme, headings, page_width=page_width,
                        heading_links=heading_links, copy_code=copy_code, table_scroll=table_scroll,
                        info=info)


def render_markdown_fragment(source, *, used=None, images=None, embedded_images=(), doc_id=None, html_cleaner=None):
    md = (MarkdownIt("gfm-like", {"html": True, "highlight": highlight_code})
          .use(tasklists_plugin).use(footnote_plugin).use(math_plugin).use(alerts_plugin)
          .use(emoji_plugin))
    env = {"docId": doc_id} if doc_id else {}
    tokens = md.parse(source, env)
    headings = []
    used = used if used is not None else set()
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            inline = tokens[i + 1]
            title = "".join(t.content for t in (inline.children or [])
                            if t.type in {"text", "code_inline", "image", "math_inline"})
            title = title or inline.content
            base = slugify(title)
            anchor = base
            suffix = 0
            while anchor in used:
                suffix += 1
                anchor = f"{base}-{suffix}"
            used.add(anchor)
            token.attrSet("id", anchor)
            headings.append(Heading(int(token.tag[1]), title, anchor))
        # Preserve GFM table alignment without allowing arbitrary inline CSS.
        if token.type in {"th_open", "td_open"} and token.attrGet("style"):
            align = token.attrGet("style").split(":")[-1].strip().rstrip(";")
            if align in {"left", "right", "center"}:
                token.attrSet("align", align)
            token.attrSet("style", "")
    if images:
        for token in tokens:
            for child in token.children or []:
                if child.type == "image" and child.attrGet("src") in images:
                    child.attrSet("src", images[child.attrGet("src")])
    rendered = md.renderer.render(tokens, md.options, env)
    body = html_cleaner(rendered) if html_cleaner else clean_html(rendered, embedded_images=embedded_images)
    return body, headings


def clean_html(rendered, *, embedded_images=()):
    allowed_tags = {
        "a", "p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "em",
        "del", "s", "blockquote", "ul", "ol", "li", "pre", "code", "span", "div",
        "table", "thead", "tbody", "tfoot", "tr", "th", "td", "img", "input", "label",
        "details", "summary", "kbd", "sub", "sup", "dl", "dt", "dd", "abbr", "mark",
        "section", "caption", "b", "i", "u", "samp", "var",
    }
    def image_attribute(tag, name, value):
        if name == "src":
            return not re.sub(r"[\s\x00-\x20\x7f-\x9f]", "", value).lower().startswith("data:") or value in embedded_images
        return name in {"alt", "width", "height", "class", "id", "title"}
    def link_attribute(tag, name, value):
        if name == "href":
            return not re.sub(r"[\s\x00-\x20\x7f-\x9f]", "", value).lower().startswith("data:")
        return name in {"class", "id", "title"}
    return bleach.clean(rendered, tags=allowed_tags, attributes={
        "*": ["class", "id", "title"], "a": link_attribute,
        "img": image_attribute,
        "input": ["type", "checked", "disabled"], "details": ["open"],
        "ol": ["start"], "li": ["value"], "th": ["align", "colspan", "rowspan"],
        "td": ["align", "colspan", "rowspan"],
    }, protocols={"http", "https", "mailto", "file"} | ({"data"} if embedded_images else set()), strip=True)


def _render_page(body, source, path, theme, headings, *, page_width=DEFAULT_PAGE_WIDTH,
                 heading_links=False, copy_code=True, table_scroll=True, info=None):
    page_width = max(MIN_PAGE_WIDTH, min(MAX_PAGE_WIDTH, int(page_width)))
    nonce = secrets.token_hex(16)
    base = path.resolve().parent.as_uri() + "/"
    css = (ASSETS / "github-markdown.css").read_text()
    css += "\n" + (ASSETS / "reader.css").read_text()
    css += "\n" + HtmlFormatter(style="github-dark" if theme == "dark" else "friendly").get_style_defs(".highlight")
    script = (ASSETS / "reader.js").read_text()
    math_assets = ""
    if 'class="math ' in body:
        katex = ASSETS / "katex"
        math_css = (katex / "katex.min.css").read_text()
        math_css = math_css.replace("url(fonts/", "url(" + (katex / "fonts").resolve().as_uri() + "/")
        css = math_css + "\n" + css
        engine = (katex / "katex.min.js").resolve().as_uri()
        copy_tex = (katex / "copy-tex.min.js").resolve().as_uri()
        math_script = (ASSETS / "math.js").read_text()
        math_assets = (f'<script nonce="{nonce}" src="{engine}"></script>'
                       f'<script nonce="{nonce}">{math_script}</script>'
                       f'<script nonce="{nonce}" src="{copy_tex}"></script>')
    diagram_assets = ""
    loading_class = ""
    if 'class="reader-diagram"' in body:
        loading_class = ' class="reader-diagrams-loading"'
        engine = (ASSETS / "mermaid" / "mermaid.min.js").resolve().as_uri()
        diagram_script = (ASSETS / "diagrams.js").read_text()
        diagram_assets = (f'<script nonce="{nonce}" src="{engine}"></script>'
                          f'<script nonce="{nonce}">{diagram_script}</script>')
    # Only bundled application scripts execute; document scripts and network loads do not.
    html = f'''<!doctype html>
<html lang="en"{loading_class} data-theme="{theme}" data-heading-links="{str(bool(heading_links)).lower()}" data-copy-code="{str(bool(copy_code)).lower()}" data-table-scroll="{str(bool(table_scroll)).lower()}" style="--reader-page-width: {page_width}px"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src file: data:; font-src file:; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; base-uri file:; form-action 'none'">
<base href="{escape(base, quote=True)}"><title>{escape(path.name)}</title>
<style>{css}</style></head><body class="hand-mode">
<article class="markdown-body" aria-label="Document">{body}</article>
{math_assets}
{diagram_assets}
<script nonce="{nonce}" src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script nonce="{nonce}">{script}</script></body></html>'''
    return Document(html, headings, len(re.findall(r"\S+", source)), info if info is not None else {})
