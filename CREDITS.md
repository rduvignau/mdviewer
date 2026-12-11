# Credits and licensing

The Md Viewer application code was written entirely by **OpenAI Codex**,
guided by Romaric Duvignau’s requirements, screenshots, testing, and iterative feedback.

Contact: [✉ duvignau@chalmers.se](mailto:duvignau@chalmers.se).

The application is heavily inspired by **Okular** for its document-reading
experience and KDE integration, and by **GitHub's Markdown rendering** for its
document formatting and heading links. It is an independent application.

The application's original source code is available under the **MIT License**;
see `LICENSE`. Third-party libraries and assets retain their respective licenses.

## Components

- **Qt / PyQt5**, or the optional **PySide6** runtime: desktop interface and
  embedded browser. These components retain their own Qt/Riverbank licenses.
- **markdown-it-py**, **mdit-py-plugins**, and **linkify-it-py**: local Markdown
  parsing and extensions, MIT licensed.
- **github-markdown-css v5.8.1**, by Sindre Sorhus and contributors: GitHub-style
  formatting, MIT licensed. Its original license is included at
  `mdviewer/assets/github-markdown.LICENSE`.
- **Pygments**: syntax highlighting, BSD licensed.
- **Bleach**: HTML sanitisation, Apache-2.0 licensed.
- **[gemoji v4.1.0](https://github.com/github/gemoji/tree/v4.1.0)**, GitHub:
  the Unicode alias mapping in `mdviewer/assets/emoji-shortcodes.json` is derived
  from `db/emoji.json`. The MIT license is in `mdviewer/assets/gemoji.LICENSE`.
- The installed desktop icon theme supplies native toolbar icons under its
  original license. The application's own icon and fallback icons are included
  under the application's MIT License.

- **KaTeX 0.16.22**, Khan Academy and contributors: local math typesetting,
  fonts, and copy-tex extension. MIT license, preserved in
  `mdviewer/assets/katex/LICENSE`. The engine and fonts are bundled with the app;
  provenance is recorded in `mdviewer/assets/katex/VERSION`.


Notebook previews implement the public **Jupyter nbformat 4** file format:
https://nbformat.readthedocs.io/en/latest/format_description.html .
They reuse the local Markdown, Pygments, and KaTeX components above and do not
include or require a Jupyter kernel. The bundled notebook example has prepared
static outputs for demonstration.


- **Mermaid 12.4.1**, Mermaid contributors: offline diagram rendering, MIT licensed.
  The browser bundle is built with **esbuild** and **core-js** compatibility
  polyfills. Mermaid's license, third-party notices, and licenses for bundled
  dependencies are preserved in `mdviewer/assets/mermaid/`. Rebuild inputs and
  locked dependency versions are in `tools/mermaid/`.
