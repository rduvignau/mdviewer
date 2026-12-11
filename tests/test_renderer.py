import unittest
from pathlib import Path
from mdviewer.renderer import render_document, render_markdown


class RenderingTests(unittest.TestCase):
    def render(self, source, theme="light"):
        return render_markdown(source, Path('/tmp/reader test/notes.md'), theme)

    def test_gfm_features_and_code(self):
        doc = self.render('''# Title

| left | right |
| :-- | --: |
| **bold** | ~~old~~ |

- [x] Complete

```python
print("hello")
```

www.example.com
''')
        for expected in ('<table>', 'align="right"', '<strong>bold</strong>', '<s>old</s>',
                         'type="checkbox"', 'checked', 'class="highlight"', 'class="nb"', 'href="http://www.example.com"'):
            self.assertIn(expected, doc.html)

    def test_unique_heading_anchors(self):
        doc = self.render('# Hello, *World*\n## Hello World\n## Hello World-1\n## Hello World\n## 日本語\n')
        self.assertEqual([h.anchor for h in doc.headings],
                         ['hello-world', 'hello-world-1', 'hello-world-1-1', 'hello-world-2', '日本語'])
        self.assertEqual(doc.headings[0].title, 'Hello, World')

    def test_github_emoji_in_markdown_text(self):
        doc = self.render('# Ideas :bulb:\n\n'
                          '**:warning:** :+1: :thumbsup: :woman_technologist: 🧪\n\n'
                          '| Status |\n| --- |\n| :white_check_mark: |\n\n'
                          '[See :bulb:](notes.md#ideas)')
        self.assertEqual(doc.headings[0].title, 'Ideas 💡')
        self.assertIn('<strong>⚠️</strong> 👍 👍 👩‍💻 🧪', doc.html)
        self.assertIn('<td>✅</td>', doc.html)
        self.assertIn('<a href="notes.md#ideas">See 💡</a>', doc.html)

    def test_emoji_shortcodes_stay_literal_in_code_escapes_and_urls(self):
        doc = self.render(r'\:bulb: :octocat: :unrecognised_emoji: `:bulb:` <code>:bulb:</code>'
                          '\n\n```\n:bulb:\n```\n\n'
                          '<https://example.org/:bulb:> https://example.org/:bulb:\n\n'
                          '[Link](notes.md#:bulb:)')
        article = doc.html.split('<article', 1)[1].split('</article>', 1)[0]
        self.assertNotIn('💡', article)
        self.assertIn(':bulb: :octocat: :unrecognised_emoji:', article)
        self.assertEqual(article.count('<code>:bulb:</code>'), 2)
        self.assertIn('<pre><code>:bulb:\n</code></pre>', article)
        self.assertEqual(article.count('<a href="https://example.org/:bulb:">https://example.org/:bulb:</a>'), 2)
        self.assertIn('href="notes.md#:bulb:"', article)

    def test_yaml_front_matter_is_document_information(self):
        source = """\ufeff---
title: "Field notes: KDE & Markdown"
author: [Ada Lovelace, Grace Hopper]
tags:
  - research
  - kde
generated: 2026-12-11
---
# Observations

One result.
"""
        doc = self.render(source.replace('\n', '\r\n'))
        self.assertEqual(doc.info, {'Title': 'Field notes: KDE & Markdown',
                                    'Author': 'Ada Lovelace, Grace Hopper',
                                    'Tags': 'research, kde'})
        self.assertEqual([heading.anchor for heading in doc.headings], ['observations'])
        self.assertEqual(doc.words, 4)
        self.assertIn('<p>One result.</p>', doc.html)
        self.assertNotIn('Lovelace', doc.html)
        self.assertNotIn('2026-12-11', doc.html)

    def test_yaml_front_matter_accepts_scalar_fields_and_yaml_end_marker(self):
        doc = self.render('---\nauthor: Ada Lovelace\ntags: kde\n...\n# Notes')
        self.assertEqual(doc.info, {'Author': 'Ada Lovelace', 'Tags': 'kde'})
        self.assertEqual([heading.anchor for heading in doc.headings], ['notes'])
        doc = self.render('---\ntitle: Only metadata\n---')
        self.assertEqual(doc.info, {'Title': 'Only metadata'})
        self.assertEqual(doc.words, 0)

    def test_invalid_or_misplaced_front_matter_stays_markdown(self):
        for source, visible in (
            ('---\ntitle: [broken\n---\n# Notes', 'title: [broken'),
            ('---\ntitle: Unclosed\n# Notes', 'title: Unclosed'),
            ('---\nOrdinary heading\n---', 'Ordinary heading'),
            ('---\ntitle: !!python/object:example.Tagged {}\n---', 'example.Tagged'),
            ('---\ndate: 2026-02-31\n---', 'date: 2026-02-31'),
            ('# Notes\n\n---\ntitle: Later\n---', 'title: Later'),
            ('```yaml\n---\ntitle: Fenced\n---\n```', 'Fenced'),
        ):
            with self.subTest(source=source):
                doc = self.render(source)
                self.assertEqual(doc.info, {})
                self.assertIn(visible, doc.html)

    def test_yaml_source_file_stays_literal(self):
        doc = render_document('---\ntitle: Literal source\n---\n', Path('example.yaml'))
        self.assertEqual(doc.info, {})
        self.assertIn('Literal source', doc.html)

    def test_untrusted_markup_cannot_execute(self):
        doc = self.render('<script>alert(1)</script><img src="x.png" onerror="alert(2)">\n'
                          '<iframe src="https://example.com"></iframe>\n'
                          '<a href="javascript:alert(3)">bad</a>\n'
                          '<div style="background:url(https://example.com)">text</div>')
        article = doc.html.split('<article', 1)[1].split('</article>', 1)[0]
        for forbidden in ('<script', 'onerror', '<iframe', 'javascript:', 'style='):
            self.assertNotIn(forbidden, article)
        self.assertIn("default-src 'none'", doc.html)

    def test_base_links_images_and_details(self):
        doc = self.render('![Plot](figures/a.png)\n\n[Next](next.md#section)\n\n'
                          '<details><summary>More</summary>text</details>')
        self.assertIn('<base href="file:///tmp/reader%20test/">', doc.html)
        self.assertIn('src="figures/a.png"', doc.html)
        self.assertIn('href="next.md#section"', doc.html)
        self.assertIn('<details>', doc.html)

    def test_dark_mode_and_unknown_language(self):
        doc = self.render('```not-a-language\n<script>bad</script>\n```', 'dark')
        self.assertIn('data-theme="dark"', doc.html)
        self.assertIn('&lt;script&gt;bad&lt;/script&gt;', doc.html)


if __name__ == '__main__':
    unittest.main()
