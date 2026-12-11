import base64
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from pygments.lexers import find_lexer_class_by_name
from pygments.util import ClassNotFound
from mdviewer.notebook import image_url
from mdviewer.renderer import render_document, can_view_path
from notebook_fixture import notebook, code, rich, PNG, SVG


def render(value):
    return render_document(json.dumps(value), Path('/tmp/sample.ipynb'))


def body(doc):
    return doc.html.split('<article',1)[1].split('</article>')[0]


class NotebookTests(unittest.TestCase):
    def test_cells_saved_outputs_and_one_mime_per_output(self):
        doc=render(notebook()); html=body(doc)
        self.assertIn('In [1]:',html);self.assertIn('Out[2]:',html)
        self.assertIn('<table',html);self.assertIn('class="nb"',html)
        self.assertIn('data:image/svg+xml;base64,',html)
        self.assertIn('data:image/png;base64,',html)
        self.assertNotIn('&lt;Figure',html)
        self.assertNotIn('<style',html)
        self.assertIn('class="math block"',html)
        self.assertEqual(len(doc.headings),3)
        self.assertEqual(doc.info['Saved outputs'],'5')
        self.assertTrue(can_view_path(Path('UPPER.IPYNB')))

    def test_notebook_uses_builtin_lexer_when_ipython_plugin_is_unavailable(self):
        def find_builtin_lexer(alias):
            if alias == 'ipython3':
                raise ClassNotFound(alias)
            return find_lexer_class_by_name(alias)

        value = notebook()
        value['cells'] = [code('print("Hello")')]
        with patch('mdviewer.notebook.find_lexer_class_by_name', side_effect=find_builtin_lexer):
            for name in ('python', ''):
                with self.subTest(language_name=name):
                    value['metadata'] = {'language_info': {'pygments_lexer': 'ipython3', 'name': name}}
                    doc = render(value)
                    self.assertIn('<code class="language-python"><span class="nb">print</span>',
                                  body(doc))
                    self.assertEqual(doc.info['Code language'], 'python')

    def test_duplicate_headings_and_footnotes_across_cells(self):
        n=notebook();n['cells']=[{'cell_type':'markdown','source':'# Same\n\nFootnote[^1].\n\n[^1]: Note.'} for _ in range(2)]
        doc=render(n); html=body(doc)
        self.assertEqual([h.anchor for h in doc.headings],['same','same-1'])
        import re
        ids=re.findall(r' id="([^"]+)"',html)
        self.assertEqual(len(ids),len(set(ids)),ids)

    def test_emoji_shortcodes_in_markdown_cells_only(self):
        value = notebook()
        value['cells'] = [{'cell_type': 'markdown', 'source': ':bulb:'},
                          code('print(":bulb:")', outputs=[])]
        html = body(render(value))
        self.assertIn('<p>💡</p>', html)
        self.assertIn(':bulb:', html)

    def test_attachments_markdown_and_html_and_lists_of_strings(self):
        n=notebook();n['cells']=[{'cell_type':'markdown','source':['![Embedded](attachment:figure.png)\n\n','<img src="attachment:figure.png">'], 'attachments':{'figure.png':{'image/png':PNG}}}]
        html=body(render(n));self.assertEqual(html.count('src="data:image/png;base64,'),2)

    def test_scripts_markup_and_notebook_code_stay_inert(self):
        n=notebook();n['cells']=[code('raise RuntimeError("never executed")',[
            rich({'text/html':'<script>window.compromised=true</script><iframe src="https://example.com"></iframe><img src=x onerror="alert(1)"><p>Visible</p>'}),
            rich({'text/html':'<script>onlyJS()</script>','text/plain':'Static fallback'}),
            rich({'application/vnd.jupyter.widget-view+json':{'model_id':'x'}})])]
        html=body(render(n))
        for bad in ['<script','<iframe','onerror','window.compromised','onlyJS()']:
            self.assertNotIn(bad,html)
        self.assertIn('Visible',html);self.assertIn('Static fallback',html)
        self.assertIn('No saved static preview',html)
        self.assertIn('never executed',html)

    def test_errors_json_raw_and_ansi_cleanup(self):
        n=notebook();n['cells']=[code('1/0',[{'output_type':'error','ename':'ZeroDivisionError','evalue':'division by zero','traceback':['\x1b[31mError\x1b[0m','line 1']},rich({'application/json':{'answer':42}})]),{'cell_type':'raw','source':'<script>literal</script>'}]
        html=body(render(n));self.assertIn('nb-error',html);self.assertNotIn('\x1b',html)
        self.assertIn('line 1',html);self.assertIn('42',html);self.assertIn('&lt;script&gt;literal',html)

    def test_bad_image_uses_text_fallback_and_svg_is_an_image(self):
        n=notebook();n['cells']=[code('',[rich({'image/png':'not base64','text/plain':'Figure fallback'})])]
        self.assertIn('Figure fallback',body(render(n)))
        self.assertIsNone(image_url({'image/svg+xml':'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>'}))
        url=image_url({'image/svg+xml':SVG});self.assertTrue(url.startswith('data:image/svg+xml;base64,'))
        self.assertIn(b'<svg',base64.b64decode(url.split(',',1)[1]))

    def test_malformed_notebook_fails_clearly(self):
        for value in [None,[],{}, {'nbformat':3,'cells':[]}, {'nbformat':4,'cells':[None]}, {'nbformat':4,'cells':[code('',outputs=[]),{'cell_type':'code','source':[None]}]}]:
            with self.assertRaises(ValueError):render(value)
        with self.assertRaisesRegex(ValueError,'valid JSON'):
            render_document('{broken',Path('/tmp/broken.ipynb'))
