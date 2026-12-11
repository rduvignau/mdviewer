import json
import re
from pathlib import Path
import unittest
from mdviewer.renderer import render_document, render_markdown_fragment


class AlertTests(unittest.TestCase):
    def test_all_types_and_adjacent_alerts(self):
        kinds = ['NOTE', 'TIP', 'IMPORTANT', 'WARNING', 'CAUTION']
        body, headings = render_markdown_fragment('\n\n'.join(f'> [!{kind}]\n> Body {i}.' for i, kind in enumerate(kinds)))
        self.assertEqual(body.count('class="markdown-alert markdown-alert-'), 5)
        for kind in kinds:
            self.assertIn(f'class="markdown-alert markdown-alert-{kind.lower()}"', body)
            self.assertIn(f'class="markdown-alert-title">{kind.capitalize()}</p>', body)
            self.assertNotIn(f'[!{kind}]', body)
        self.assertFalse(headings)

    def test_body_blocks_links_math_and_headings_survive(self):
        body, headings = render_markdown_fragment('''> [!tip]
>
> First **bold** and [link](next.md), $x^2$.
>
> ## Heading
>
> - One
> - Two
>
> ```python
> print("hello")
> ```
>
> Last paragraph.

# Outside
''')
        for expected in ['<strong>bold</strong>', 'href="next.md"', 'class="math inline"', '<ul>', 'class="highlight"', 'Last paragraph.']:
            self.assertIn(expected, body)
        self.assertEqual([h.title for h in headings], ['Heading', 'Outside'])
        self.assertLess(body.index('</div>'), body.index('id="outside"'))

    def test_literal_and_nested_content_unchanged(self):
        for source in ['> Normal quote\n> [!NOTE]', '> [!OTHER]\n> Text',
                       '> [!NOTE] extra title\n> Text', '> \\[!NOTE]\n> Text',
                       '```markdown\n> [!NOTE]\n> Text\n```',
                       '    > [!NOTE]\n    > Text', '`[!NOTE]`',
                       '> > [!NOTE]\n> > Nested', '- Item\n\n  > [!NOTE]\n  > Nested']:
            with self.subTest(source=source):
                body, _ = render_markdown_fragment(source)
                self.assertNotIn('class="markdown-alert', body)
                self.assertIn('[!NOTE]' if 'NOTE' in source else '[!OTHER]', body)

    def test_empty_marker_and_blank_line_body(self):
        for source in ['> [!NOTE]', '> [!NOTE]\n>\n> Text', '> [!NOTE]  \r\n> Text']:
            body, _ = render_markdown_fragment(source)
            self.assertIn('markdown-alert-note', body)
            self.assertEqual(body.count('markdown-alert-title'), 1)
            self.assertNotIn('[!NOTE]', body)

    def test_notebook_markdown_and_untrusted_html(self):
        source = json.dumps({'nbformat': 4, 'cells': [
            {'cell_type': 'markdown', 'source': '> [!WARNING]\n> <img src="x" onerror="bad()"> **Careful**'},
            {'cell_type': 'code', 'source': '> [!NOTE]', 'outputs': []}]})
        doc = render_document(source, Path('/tmp/test.ipynb'))
        article = doc.html.split('<article', 1)[1].split('</article>')[0]
        self.assertIn('markdown-alert-warning', article)
        self.assertIn('<strong>Careful</strong>', article)
        self.assertNotIn('onerror', article)
        self.assertEqual(article.count('class="markdown-alert markdown-alert-'), 1)
        self.assertIn('[!NOTE]', re.sub(r'<[^>]+>', '', article))
