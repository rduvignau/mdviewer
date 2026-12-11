import unittest
from pathlib import Path
from mdviewer.renderer import render_document


def article(source, name='test.md'):
    return render_document(source, Path('/tmp') / name).html.split('<article', 1)[1].split('</article>')[0]


class MathTests(unittest.TestCase):
    def test_math_forms_and_heading(self):
        text = r'''# The value $x^2$

Inline $a_b + c$ and $`x * y`$ and \(\frac{a}{b}\).

$$
\int_0^1 x\,dx
$$

\[
\begin{pmatrix}1 & 2 \\ 3 & 4\end{pmatrix}
\]

```math
\sqrt{2}
```
'''
        html = article(text)
        self.assertEqual(html.count('class="math inline"'), 4)
        self.assertEqual(html.count('class="math block"'), 3)
        self.assertIn('x * y</span>', html)
        self.assertNotIn('<em>', html)
        doc = render_document('# The value $x^2$', Path('/tmp/math.md'))
        self.assertEqual(doc.headings[0].title, 'The value x^2')

    def test_code_and_currency_untouched(self):
        for source in ['`$x$`', '```python\ntext = "$x$"\n```',
                       '    $x$\n', r'\$5 and \$10', '$5 and $10', '$ open']:
            self.assertNotIn('class="math ', article(source), source)
        self.assertNotIn('class="math ', article('value = "$x$"', 'sample.py'))

    def test_math_source_still_sanitized(self):
        html = article('$<img src=x onerror=alert(1)>$\n\n```math\n</div><script>alert(2)</script>\n```')
        self.assertNotIn('<script>', html)
        self.assertNotIn('<img ', html)
        self.assertIn('&lt;script&gt;', html)

    def test_nested_and_unclosed_brackets(self):
        self.assertIn('x^2</div>', article('> \\[\n> x^2\n> \\]\n').replace('\n', ''))
        self.assertNotIn('class="math ', article(r'No closing \(x'))
        self.assertNotIn('class="math ', article('\\[\nno closing'))
