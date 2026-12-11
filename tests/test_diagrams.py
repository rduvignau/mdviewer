import json
from pathlib import Path
import unittest
from mdviewer.renderer import render_document


class DiagramTests(unittest.TestCase):
    def test_mermaid_block_is_escaped_and_loads_only_local_assets(self):
        doc=render_document('```mermaid\nflowchart LR\nA[<script>bad()</script>] --> B[$x$]\n```',Path('/tmp/diagrams.md'))
        article=doc.html.split('<article',1)[1].split('</article>')[0]
        self.assertIn('class="reader-diagram"',article)
        self.assertIn('&lt;script&gt;',article)
        self.assertNotIn('<script>',article)
        self.assertNotIn('class="math ',article)
        self.assertIn('reader-diagrams-loading',doc.html)
        self.assertIn('/mermaid/mermaid.min.js',doc.html)
        self.assertIn('src="file:',doc.html)

    def test_ordinary_code_stays_literal_and_does_not_load_engine(self):
        for source,name in [('```python\nprint("mermaid")\n```','test.md'),
                            ('````markdown\n```mermaid\nA-->B\n```\n````','test.md'),
                            ('text = "```mermaid\\nA-->B\\n```"','test.py')]:
            doc=render_document(source,Path('/tmp')/name)
            self.assertNotIn('/mermaid/mermaid.min.js',doc.html)

    def test_diagrams_inside_notebook_markdown(self):
        source=json.dumps({'nbformat':4,'cells':[{'cell_type':'markdown','source':'```mermaid\nflowchart LR\nA-->B\n```'}]})
        doc=render_document(source,Path('/tmp/diagram.ipynb'))
        self.assertIn('class="reader-diagram"',doc.html)
        self.assertIn('/mermaid/mermaid.min.js',doc.html)
