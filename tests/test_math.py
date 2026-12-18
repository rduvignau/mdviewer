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

    def test_square_brackets_in_prose(self):
        html = article(r'''We set \[ r(n)=\min_{\rm lex}\{x\in\{0,1\}^n:K^{B_n}(x)\ge n\}. \] It exists.

\[x^2\] and \[y^2\]

Plain [brackets], a [link](https://example.com), and `\[z^2\]`.
''')
        self.assertIn(r'<span class="math inline">r(n)=\min_{\rm lex}\{x\in\{0,1\}^n:K^{B_n}(x)\ge n\}.</span> It exists.', html)
        self.assertIn('<span class="math inline">x^2</span> and <span class="math inline">y^2</span>', html)
        self.assertIn(r'<code>\[z^2\]</code>', html)
        self.assertIn('Plain [brackets], a <a href="https://example.com">link</a>', html)

    def test_square_bracket_block_without_blank_lines(self):
        html = article(r'''For \(n\ge1\) set
\[
 r(n)=\min_{\rm lex}\{x\in\{0,1\}^n:K^{B_n}(x)\ge n\}.
\]
It exists by counting.
''')
        self.assertIn(' set</p>\n<div class="math block">', html)
        self.assertIn('</div>\n<p>It exists by counting.</p>', html)
