"""Static nbformat 4 previews. Notebook code and output scripts never execute."""
import base64
import binascii
from dataclasses import replace
from html import escape
from html.parser import HTMLParser
import json
import re
from urllib.parse import unquote, quote
import xml.etree.ElementTree as ET

from pygments.lexers import find_lexer_class_by_name
from pygments.util import ClassNotFound

from .renderer import (render_markdown_fragment, clean_html, highlight_code, _render_page)


_ANSI = re.compile(r'\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))')
_IMAGE_TYPES = ('image/svg+xml', 'image/png', 'image/jpeg', 'image/gif', 'image/webp')


def text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(part, str) for part in value):
        return ''.join(value)
    return ''


def plain(value, *, error=False):
    content = _ANSI.sub('', text(value))
    return '<pre class="nb-output-text' + (' nb-error' if error else '') + '">' + escape(content) + '</pre>'


def image_url(data):
    """Use image contexts for SVG; disable DTDs/entities before XML validation."""
    for mime in _IMAGE_TYPES:
        value = text(data.get(mime))
        if not value:
            continue
        try:
            if mime == 'image/svg+xml':
                # Matplotlib includes a public SVG DOCTYPE. Remove it without fetching it.
                value = re.sub(r'<!DOCTYPE[^>]*>', '', value, flags=re.I)
                if re.search(r'<!ENTITY|<!DOCTYPE', value, re.I):
                    continue
                if ET.fromstring(value).tag.rsplit('}', 1)[-1] != 'svg':
                    continue
                raw = value.encode('utf-8')
            else:
                raw = base64.b64decode(re.sub(r'\s+', '', value), validate=True)
                valid = {'image/png': raw.startswith(b'\x89PNG\r\n\x1a\n'),
                         'image/jpeg': raw.startswith(b'\xff\xd8\xff'),
                         'image/gif': raw.startswith((b'GIF87a', b'GIF89a')),
                         'image/webp': raw.startswith(b'RIFF') and raw[8:12] == b'WEBP'}
                if not valid[mime]:
                    continue
            return 'data:' + mime + ';base64,' + base64.b64encode(raw).decode('ascii')
        except (ValueError, binascii.Error, ET.ParseError):
            continue
    return None


class StaticHTML(HTMLParser):
    """Discard active output content before the shared Markdown sanitizer."""
    blocked = {'script', 'style', 'iframe', 'object', 'embed', 'canvas', 'form', 'base', 'link', 'meta'}
    void = {'embed', 'base', 'link', 'meta', 'img', 'br', 'hr', 'input', 'source', 'wbr'}

    def __init__(self, images=None):
        super().__init__(convert_charrefs=True)
        self.parts, self.suppressed = [], []
        self.images = images or {}
        self.embedded = set(self.images.values())

    def handle_starttag(self, tag, attrs):
        if self.suppressed:
            if tag in self.blocked and tag not in self.void:
                self.suppressed.append(tag)
            return
        if tag in self.blocked:
            if tag not in self.void:
                self.suppressed.append(tag)
            return
        attributes = []
        for name, value in attrs:
            value = value or ''
            if tag == 'img' and name == 'src':
                value = self.images.get(value, value)
                if value.startswith('data:') and value not in self.embedded:
                    header, sep, payload = value.partition(',')
                    mime = header[5:].split(';')[0].lower()
                    if sep and mime in _IMAGE_TYPES:
                        if ';base64' in header:
                            try:
                                decoded = base64.b64decode(re.sub(r'\s+', '', payload), validate=True)
                                bundle = {mime: decoded.decode('utf-8')} if mime == 'image/svg+xml' else {mime: payload}
                            except (ValueError, UnicodeError):
                                bundle = {}
                        else:
                            bundle = {mime: unquote(payload)} if mime == 'image/svg+xml' else {}
                        value = image_url(bundle) or ''
                        if value:
                            self.embedded.add(value)
            attributes.append(f' {name}="{escape(value, quote=True)}"')
        if tag == 'input':
            attributes.append(' disabled')
        self.parts.append('<' + tag + ''.join(attributes) + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.void:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.suppressed:
            if tag == self.suppressed[-1]:
                self.suppressed.pop()
        elif tag not in self.blocked and tag not in self.void:
            self.parts.append('</' + tag + '>')

    def handle_data(self, data):
        if not self.suppressed:
            self.parts.append(escape(data))

    def render(self, source):
        self.feed(source)
        self.close()
        return clean_html(''.join(self.parts), embedded_images=self.embedded)


def _has_content(html):
    return bool(re.sub(r'<[^>]*>', '', html).strip()) or '<img ' in html


def _attachment_images(cell):
    attachments = cell.get('attachments', {})
    if not isinstance(attachments, dict):
        return {}
    result = {}
    for name, bundle in attachments.items():
        if isinstance(bundle, dict):
            url = image_url(bundle)
            if url:
                result['attachment:' + name] = url
                # Markdown parser normalises spaces and other characters in URLs.
                result['attachment:' + quote(name, safe='/')] = url
    return result


def _output(output, used, doc_id):
    kind = output.get('output_type')
    if kind == 'stream':
        return plain(output.get('text'), error=output.get('name') == 'stderr'), text(output.get('text'))
    if kind == 'error':
        traceback = output.get('traceback')
        message = '\n'.join(traceback) if isinstance(traceback, list) and all(isinstance(t, str) for t in traceback) else ''
        message = message or (text(output.get('ename')) + ': ' + text(output.get('evalue')))
        return plain(message, error=True), message
    data = output.get('data', {})
    if not isinstance(data, dict):
        data = {}
    url = image_url(data)
    if url:
        dimensions = ''
        metadata = output.get('metadata', {})
        mime = url[5:].split(';')[0]
        sizing = metadata.get(mime, {}) if isinstance(metadata, dict) else {}
        if isinstance(sizing, dict):
            for dimension in ('width', 'height'):
                size = sizing.get(dimension)
                if isinstance(size, (int, float)) and 0 < size <= 100000:
                    dimensions += f' {dimension}="{int(size)}"'
        return f'<div class="nb-output-image"><img src="{url}" alt="Saved notebook output"{dimensions}></div>', ''
    if 'text/html' in data:
        html = StaticHTML().render(text(data['text/html']))
        if _has_content(html):
            return '<div class="nb-output-html">' + html + '</div>', re.sub(r'<[^>]*>', ' ', html)
    if 'text/markdown' in data:
        value = text(data['text/markdown'])
        html, _ = render_markdown_fragment(value, used=used, doc_id=doc_id, html_cleaner=StaticHTML().render)
        return html, value
    if 'text/latex' in data:
        value = text(data['text/latex']).strip()
        if value.startswith('$$') and value.endswith('$$'):
            value = value[2:-2].strip()
        elif value.startswith('$') and value.endswith('$'):
            value = value[1:-1].strip()
        elif value.startswith(r'\[') and value.endswith(r'\]'):
            value = value[2:-2].strip()
        return '<div class="math block">' + escape(value) + '</div>', value
    if 'text/plain' in data:
        return plain(data['text/plain']), text(data['text/plain'])
    if 'application/json' in data:
        value = json.dumps(data['application/json'], ensure_ascii=False, indent=2)
        return plain(value), value
    return '<p class="nb-output-unavailable">No saved static preview for this output.</p>', ''


def _code_language(language_info, kernel):
    aliases = tuple(filter(None, (text(language_info.get('pygments_lexer')).strip(),
                                  text(language_info.get('name')).strip(),
                                  text(kernel.get('language')).strip()))) or ('python',)
    if aliases[0].lower() in {'ipython', 'ipython3'}:
        aliases += ('python',)
    for alias in aliases:
        try:
            find_lexer_class_by_name(alias)
        except ClassNotFound:
            continue
        return alias
    return aliases[0]


def render_notebook(source, path, theme='light', **options):
    try:
        notebook = json.loads(source)
    except (ValueError, RecursionError) as error:
        raise ValueError('This notebook is not valid JSON: ' + str(error)) from error
    if not isinstance(notebook, dict) or type(notebook.get('nbformat')) is not int or notebook.get('nbformat') != 4 or not isinstance(notebook.get('cells'), list):
        raise ValueError('Cannot preview this notebook. Md Viewer supports Jupyter notebook format 4 (.ipynb).')
    metadata = notebook.get('metadata', {})
    metadata = metadata if isinstance(metadata, dict) else {}
    language_info, kernel = metadata.get('language_info', {}), metadata.get('kernelspec', {})
    language_info = language_info if isinstance(language_info, dict) else {}
    kernel = kernel if isinstance(kernel, dict) else {}
    language = _code_language(language_info, kernel)
    parts, headings, words, used = [], [], [], set()
    counts = {'code': 0, 'markdown': 0, 'raw': 0}
    output_count = 0
    for index, cell in enumerate(notebook['cells']):
        if not isinstance(cell, dict) or cell.get('cell_type') not in counts:
            raise ValueError(f'Cannot preview notebook cell {index + 1}: invalid or unsupported cell type.')
        kind = cell['cell_type']
        counts[kind] += 1
        value = text(cell.get('source'))
        if not isinstance(cell.get('source', ''), (str, list)) or (isinstance(cell.get('source'), list) and not all(isinstance(t, str) for t in cell['source'])):
            raise ValueError(f'Cannot preview notebook cell {index + 1}: invalid source text.')
        words.append(value)
        if kind == 'markdown':
            images = _attachment_images(cell)
            # Resolve image attachments in Markdown tokens and embedded HTML images.
            html, cell_headings = render_markdown_fragment(value, used=used, images=images,
                embedded_images=set(images.values()), doc_id=f'cell-{index}', html_cleaner=StaticHTML(images).render)
            parts.append('<section class="nb-cell nb-markdown">' + html + '</section>')
            headings.extend(cell_headings)
        elif kind == 'raw':
            parts.append('<section class="nb-cell nb-raw">' + plain(value) + '</section>')
        else:
            count = cell.get('execution_count')
            count = str(count) if type(count) is int and count >= 0 else ' '
            parts.append(f'<section class="nb-cell nb-code"><div class="nb-input"><span class="nb-prompt">In [{count}]:</span>'
                         + highlight_code(value, language) + '</div>')
            outputs = cell.get('outputs', [])
            if not isinstance(outputs, list) or not all(isinstance(o, dict) for o in outputs):
                raise ValueError(f'Cannot preview notebook cell {index + 1}: invalid saved outputs.')
            for output_index, output in enumerate(outputs):
                html, output_text = _output(output, used, f'output-{index}-{output_index}')
                output_count += 1
                words.append(output_text)
                prompt = ''
                if output.get('output_type') == 'execute_result':
                    result_count = output.get('execution_count')
                    label = str(result_count) if type(result_count) is int and result_count >= 0 else count
                    prompt = f'<span class="nb-prompt nb-output-prompt">Out[{label}]:</span>'
                parts.append('<div class="nb-output">' + prompt + html + '</div>')
            parts.append('</section>')
    body = '<div class="nb-notebook">' + '\n'.join(parts) + '</div>'
    doc = _render_page(body, '\n'.join(words), path, theme, headings, **options)
    return replace(doc, info={'Type': 'Jupyter notebook · saved outputs',
        'Cells': f'{len(notebook["cells"])} ({counts["markdown"]} Markdown, {counts["code"]} code, {counts["raw"]} raw)',
        'Saved outputs': str(output_count), 'Code language': language})
