# Mathematics in Md Viewer

Equations render locally, including offline. This document is available from **Help → Math examples**.

## Inline equations

The identity $e^{i\pi}+1=0$ sits within a sentence. Fractions such as
$\frac{a+b}{c}$ and $\sqrt{x^2+y^2}$ keep their mathematical layout.

GitHub's alternative inline form also works: $`\mathbb{E}[X] = \sum_x x\,p(x)`$.
LaTeX-style brackets work too: \(\alpha + \beta = \gamma\).

## Display equations

$$
\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}
$$

```math
\begin{aligned}
\nabla \cdot \mathbf{E} &= \frac{\rho}{\varepsilon_0} \\
\nabla \cdot \mathbf{B} &= 0
\end{aligned}
```

\[
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix},
\qquad \det(A) = -2
\]

## Tables and code

| Quantity | Expression |
| --- | --- |
| Sample mean | $\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i$ |
| Variance | $\sigma^2 = \mathbb{E}[(X-\mu)^2]$ |

Inline code `$x^2$` stays literal, as do ordinary code blocks:

```python
formula = r"$\frac{a}{b}$"
```

Escape dollar signs for literal text: \$5 and \$10.

## Copying and compatibility

Use **Text Selection** to select an equation and copy it: the clipboard receives
LaTeX with dollar delimiters. Display equations that are wider than the paper
scroll horizontally within their own area. Equations also appear in printed output.

KaTeX supports common LaTeX mathematics rather than full LaTeX documents or every
package. Unsupported or malformed expressions stay visible as source; hover over
them for the error. This deliberately incomplete expression demonstrates it:

$$
\frac{1}{
$$
