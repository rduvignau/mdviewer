import unittest
from html.parser import HTMLParser
from pathlib import Path
from mdviewer.renderer import render_document, can_view_path


class CodeText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_code = False
        self.text = ''
    def handle_starttag(self, tag, attrs):
        if tag == 'code': self.in_code = True
    def handle_endtag(self, tag):
        if tag == 'code': self.in_code = False
    def handle_data(self, data):
        if self.in_code: self.text += data


class SourceTests(unittest.TestCase):
    def test_python_keeps_literal_source_and_whitespace(self):
        source = '\n\ndef hello():\n\treturn "<script>alert(1)</script> ``` # title"'
        doc = render_document(source, Path('/tmp/example.py'))
        article = doc.html.split('<article', 1)[1].split('</article>')[0]
        text = CodeText(); text.feed(article)
        self.assertEqual(text.text, source)
        self.assertIn('class="k"', article)
        self.assertNotIn('<script>', article)
        self.assertEqual(doc.headings, [])

    def test_extensions_filename_and_plain_fallback(self):
        for name in ['test.py', 'main.cpp', 'app.js', 'data.json', 'Makefile']:
            self.assertTrue(can_view_path(Path(name)), name)
        source = '# literal heading\n<script>never execute</script>\n'
        doc = render_document(source, Path('/tmp/file.unrecognised-extension'), 'dark')
        self.assertIn('Plain text', doc.html)
        self.assertIn('data-theme="dark"', doc.html)
        self.assertIn('&lt;script&gt;', doc.html)
        self.assertEqual(doc.headings, [])
        md = render_document('# Real heading', Path('/tmp/file.MD'))
        self.assertEqual(md.headings[0].title, 'Real heading')

    def test_binary_rejected(self):
        with self.assertRaisesRegex(ValueError, 'binary'):
            render_document('some\x00bytes', Path('/tmp/file.bin'))
