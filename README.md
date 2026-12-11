# Md Viewer · 0.9.5 beta

A reading-focused Qt desktop application for Markdown, notebooks, and source code on KDE/Linux, inspired by Okular's
Browse and Text Selection tools, with local GitHub-style Markdown rendering.

[Changelog](CHANGELOG.md) · [Release process](RELEASING.md)

## Install on Ubuntu or Kubuntu 24.04

From an unpacked release or checkout, install the system packages and run the installer.

```sh
sudo apt update
sudo apt install python3-venv python3-pyqt5.qtwebengine desktop-file-utils
./install.sh
```

The installer runs as your regular user. It copies the app and bundled examples
to `${XDG_DATA_HOME:-$HOME/.local/share}/mdviewer` and creates a virtual environment
from `requirements-lock.txt`. Installation needs access to a Python package
index or a local wheel directory configured through pip. The viewer runs offline.

Open **Md Viewer** from the application menu or choose **Open With → Md Viewer**
in Dolphin. The terminal launcher accepts an optional file path.

```sh
~/.local/bin/mdviewer
~/.local/bin/mdviewer /path/to/document.md
```

With no argument, the app opens its welcome document. Relative file arguments
resolve against your terminal's current directory. Close the viewer before running
`./install.sh` again to reinstall or upgrade. You can move or discard the source
directory after installing.

### Uninstall

Close the viewer and run:

```sh
~/.local/bin/mdviewer-uninstall
```

`./uninstall.sh` from the source directory also works, including on repeated runs.
Use the same home and XDG directories as during installation. Removal cleans up
the application, its virtual environment, and its desktop registration. Documents,
viewer preferences, and other applications' file associations are preserved.

### KDE and Qt support

| Environment | Support |
|---|---|
| Ubuntu 24.04, system Python 3.12 and Qt 5.15 WebEngine | Release installation target. |
| KDE Plasma 5 on Kubuntu 24.04 | Target for KDE styling and Dolphin integration. Install `plasma-integration` if the KDE Qt theme plugin is absent. |
| Other Linux distributions, including Plasma 6 | The installer requires Python 3.11 or newer and compatible system PyQt5 and Qt WebEngine packages. These environments are outside the verified release target. |
| PySide6 / Qt 6 | Experimental checkout runtime. Md Viewer has reproduced an offscreen startup crash on PySide6 6.12.1. |

[Ubuntu's Qt WebEngine package](https://packages.ubuntu.com/noble/python3-pyqt5.qtwebengine)
supplies the bindings used by the installer.

The install and uninstall lifecycle was tested in a fresh Ubuntu 24.04 amd64
container under Xvfb with Qt 5.15.13 and the Plasma 5 Breeze integration.

## Patch 0.9.5

Open `.csv` or `.tsv` files as GitHub-style tables. CSV uses commas and TSV
uses tabs. The first record supplies the column headers. Quoted cells can include
delimiters, doubled quotes, and line breaks.

**Filter rows** matches text in any cell, ignoring case. Clear the field to see
all rows again. **File → Information…** lists the total rows and columns. Print
uses the rows currently visible in the preview.

The installed app offers CSV and TSV previews in Dolphin's **Open With** menu.

## Patch 0.9.4

GitHub emoji shortcodes such as `:warning:`, `:bulb:`, and `:+1:` render as
⚠️, 💡, and 👍 in Markdown files and notebook Markdown cells. The Unicode alias
list is bundled for offline use. Unknown and GitHub image-only shortcodes stay
visible as text. Use a backslash before the opening colon to show a shortcode
literally.

## Patch 0.9.3

Press **F5** to reload the current file from disk and keep your reading position.
**Ctrl+R** and **File → Reload** do the same.

## Patch 0.9.2

Markdown files can start with YAML front matter. **File → Information…**
(**Alt+Enter**) displays the title, author, and tags. Author and tags accept a
single string or a YAML list. The header is excluded from the reading page and
word count. Malformed or unclosed headers are rendered as ordinary Markdown.

```markdown
---
title: Field notes
author: Ada Lovelace
tags:
  - research
  - kde
---

# Observations
```

For a checkout using an older virtual environment,
`.venv/bin/python -m pip install -r requirements-lock.txt` installs the YAML parser.

## Patch 0.9.1

- GitHub-style alerts: `[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`,
  and `[!CAUTION]` on the first line of a top-level blockquote.
- Coloured borders, descriptive titles, and static icons in light/dark themes
  and printed output. Markdown formatting inside the body is preserved.
- Works offline in Markdown files and notebook Markdown cells, with no new
  dependencies. **Help → Alert examples** opens `ALERTS.md`.
- Ordinary quotes, unknown markers, escaped markers, and code stay literal.

## What changed in 0.9

- Fenced **`mermaid`** blocks now render as diagrams locally and offline, in
  Markdown documents and notebook Markdown cells.
- Common flowcharts, sequence/class/state diagrams, relationship diagrams,
  timelines, pie charts, Gantt charts, and mind maps are covered by the bundled
  Mermaid 12.4.1 engine. **Help → Diagram examples** opens [DIAGRAMS.md](DIAGRAMS.md).
- Diagrams follow light/dark document themes, scale with zoom, and print with
  the document. They render once on loading; resizing reuses the finished image.
- The document appears after diagram layout is ready, then restores its saved
  reading position, heading target, zoom, and reading tool.
- Invalid or unsupported diagrams remain readable source, with an error tooltip
  and the usual code-copy button. Normal code blocks remain unchanged.

Diagrams are static images: links, callbacks, and diagram-specific interactions
are inactive. Everything needed is bundled; no runtime Node.js installation or
internet access is required. The bundle includes compatibility polyfills for the
system Qt 5 browser. Source, pinned dependencies, and a rebuild script live in
`tools/mermaid`; third-party licenses are preserved alongside the bundle.

## Patch 0.8.1

Dragging the Contents divider now keeps the previous document frame fixed in the
window until the delayed resize completes. Widening a left-docked Contents panel
no longer moves that frame sideways before recentering. A new drag during a
pending refresh retains the original frame rather than capturing a partially
updated view. Fit Width, Auto Fit, right-docked Contents, and native scrollbar
transitions retain the same resize buffering.

## What changed in 0.8

- **Static, offline Jupyter notebook previews**. Open `.ipynb` files using Open,
  drag and drop, relative document links, or KDE's Open With menu.
- Markdown cells use the existing GitHub-style rendering, local equations,
  heading outline, and document preferences. Code cells use the notebook's
  declared language with syntax highlighting, execution counts, and copy buttons.
- Saved outputs include stdout/stderr, error tracebacks, HTML tables and basic
  HTML, PNG/JPEG/GIF/WebP images, SVG figures, Markdown, LaTeX, JSON, and plain text.
  One representation is selected per output rather than repeating its text fallback.
- Embedded cell attachments and relative local images work offline. All cells
  and saved outputs stay visible, including cells marked collapsed by Jupyter.
- The usual hand/selection tools, search, fit/zoom, printing, and automatic file
  refresh also work with notebooks. File → Information includes cell/output counts.
- **Help → Notebook examples** opens [NOTEBOOK.ipynb](NOTEBOOK.ipynb), a small
  bundled demonstration with prepared outputs.

The preview displays results saved in the notebook; opening it never runs its
code or starts a kernel. JavaScript widgets are represented by their saved static
image/text when available, otherwise a short unavailable-preview message. Remote
resources are not fetched. Notebook-provided scripts and styles are removed, so
custom HTML styling may differ. Notebook format 4 is supported, including older
minor versions; format 3 notebooks should first be saved in a current Jupyter tool.
No new dependencies or Jupyter installation are required.

## Earlier changes in 0.7

- **Local math rendering** with bundled KaTeX 0.16.22 and fonts; no network,
  TeX installation, or additional Python packages are needed.
- Inline math uses `$x^2$`, GitHub's alternative ``$`x^2`$``, or `\(x^2\)`.
- Display math uses `$$...$$`, `\[...\]`, or a fenced block labelled `math`.
  Fractions, integrals, sums, matrices, aligned environments, and common LaTeX
  commands are supported. Math works inside headings, lists, and table cells.
- Equations inherit light/dark document colours, print with the document, and
  are typeset once when loading. Resizing and scrolling reuse the rendered math.
  Wide display equations get their own horizontal scrolling area.
- Selecting and copying equations produces LaTeX, using KaTeX's copy-tex extension.
- Code spans, ordinary code blocks, and source files remain literal. Escape
  currency dollar signs as `\$` to remove ambiguity. Unmatched delimiters remain
  text. Unsupported commands or malformed equations remain visible as source;
  their tooltip explains the rendering error.
- **Help → Math examples** opens the bundled [MATH.md](MATH.md) demonstration.

This supports LaTeX mathematics, rather than a full LaTeX document or arbitrary
LaTeX packages. Commands that load resources or inject HTML are disabled. The
bundled third-party licenses are listed in [CREDITS.md](CREDITS.md).

## Earlier changes in 0.6

- The app is now **Md Viewer**: Md can mean Markdown or “My document”. The icon,
  saved preferences, reading positions, and existing Markdown association remain.
- Open Python, C/C++, JavaScript, JSON, shell scripts, and other source files
  directly. Pygments chooses a syntax highlighter from the filename/extension;
  the file appears as one literal code block. It is never executed. Unrecognised
  text files display as plain code; existing Markdown and `.txt` behavior stays.
- The same reading tools, search, zoom, code-copy button, printing, and automatic
  file refresh apply to source files. Long code lines scroll inside their block.
- About credits **Romaric Duvignau** by name and includes an email link to
  **duvignau@chalmers.se**.
- Desktop registration offers Md Viewer for source files in Open With without
  replacing their current default application.

## Syntax highlighting

In Markdown, a fenced block’s language label selects the Pygments lexer:
`python`, `cpp`, `javascript`, and so on. Without a recognised label, code is plain
text. For a source file opened directly, the filename supplies the language
instead. Everything is highlighted locally; light and dark themes use matching
colour palettes. The viewer supports UTF-8 text files (including a UTF-8 BOM).

## Earlier changes in 0.5

- The default document width is **1100 CSS px**. An existing custom width is
  preserved; the previous 980 px default is upgraded automatically.
- Heading links now default to **off**. When enabled, hovering the heading or
  its left-hand link area reveals the icon. Heading text can be selected without
  changing the active Browse tool; clicking the icon jumps to that heading.
- The zoom list follows Okular: **Fit Width**, **Auto Fit**, then 12%, 25%, 33%,
  50%, 66%, 75%, 100%, 125%, 150%, 200%, and 400%. Auto Fit shrinks to fit the
  width and stops at 100%; Fit Width can enlarge. Both follow window/sidebar size.
- Opening or closing Contents keeps the previous reading surface visible until
  the sidebar and centered document are ready together.
- Code blocks have a copy button, with clipboard confirmation. Disable **Show
  copy buttons on code blocks** in Preferences for a cleaner surface.
- **Scroll wide tables inside the page** is enabled by default. Disable it to
  expand the paper around wide tables and move them with the document scrollbar.

## Earlier changes in 0.4

- **Settings → Configure Md Viewer…** (Ctrl+,) has a page-width slider and
  numeric control, from **640 to 2400 CSS px**. It previews changes without
  reloading the document or changing the font size. The current default is **1100 px**. Apply saves the current choices; Cancel restores the last
  applied choices; Restore Defaults resets the controls.
- Optional heading-link icons appear beside a title on hover or keyboard focus,
  like GitHub. Click one to jump to that section. Right-click it to copy a link
  to the source Markdown file and heading, rather than a temporary HTML file.
  The preference **Show heading links on hover** can disable the icons.
- Tables reserve column widths based on their content: short IDs and checkbox
  columns stay compact, while text-heavy columns receive more space. Ordinary
  words do not break into single letters. Very wide tables scroll horizontally
  inside the page instead of squeezing all their columns into the page width.
  Exceptionally long URLs/identifiers can still wrap.
- Help → About credits the application code as written entirely by **OpenAI
  Codex**, guided by Romaric Duvignau’s requirements, screenshots, testing, and feedback.
  It also acknowledges the strong influence of **Okular** and **GitHub rendering**.
- Original application source code is now **MIT licensed**; see [LICENSE](LICENSE).
  Third-party components retain their own licenses; see [CREDITS.md](CREDITS.md).

The native KDE controls, responsive scrolling, buffered resize behaviour, search,
printing, and Open With registration from v0.3 are retained.

## Reading surface

The document has a configurable fixed width, initially **1100 CSS px at 100% zoom**.
Try **1280 px** for wider documents and tables. Narrower windows
scroll horizontally rather than rewrap the page. Zoom scales the whole page.
Square paper edges, a small top gap, 44 px internal page margins, and the
**`#61768c`** blue-grey canvas follow the supplied Okular screenshot.

Menus, fonts, icons, and scrollbars use the system Qt/KDE theme. Document
formatting retains GitHub styling. The page width is an application choice.

The viewer still uses Qt WebEngine, rather than Okular's PDF tile renderer.
The scrolling changes remove queued work and stale-position feedback; the feel
on large documents and your graphics hardware still needs real-world evaluation.

## Run from a checkout

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements-lock.txt
./run.sh
```

Use the system Qt packages from the installation instructions above. For
development with the experimental Qt 6 runtime, use a separate virtual environment.

```sh
python3 -m venv .venv-qt6
.venv-qt6/bin/python -m pip install -r requirements-qt6.txt
MDVIEWER_QT_API=pyside6 .venv-qt6/bin/python -m mdviewer
```

`MDVIEWER_QT_API=pyqt5` explicitly selects the system runtime. Automatic selection
prefers system PyQt5 WebEngine when present.

## Controls

| Action | Shortcut |
|---|---|
| Browse: drag to pan | Ctrl+1 |
| Text Selection: drag to select | Ctrl+2 |
| Temporary hand while selecting | Hold Space |
| Copy / select all | Ctrl+C / Ctrl+A |
| Open / reload | Ctrl+O / F5 or Ctrl+R |
| Print | Ctrl+P |
| Export selectable-text PDF | File → Export as PDF… |
| File information | Alt+Enter |
| Display preferences | Ctrl+, |
| Search / next / previous | Ctrl+F / F3 / Shift+F3 |
| Zoom / reset | Ctrl++ / Ctrl+− / Ctrl+0 |
| Contents sidebar | F6 |
| Full screen | F11 |
| Close search / exit full screen | Esc |
| Previous / next document | Alt+Left / Alt+Right |

Use View → Document theme for light, dark, or system document colours. Right-click
for reading tools and copying. Text Selection does not edit the Markdown file.

## Register a checkout with KDE

```sh
./install-desktop.sh
./install-desktop.sh --uninstall
```

Use these commands to add or remove a checkout's application menu entry and
Open With registration. A full installation registers itself automatically.

## Rendering and behaviour

- Markdown conversion runs in a worker thread; Qt WebEngine displays local HTML.
- markdown-it-py supplies GFM tables, strikethrough, links, task lists, and footnotes.
- Bundled `github-markdown-css` **v5.8.1**, MIT licensed. Its original license is
  preserved in `mdviewer/assets/github-markdown.LICENSE`.
- Pygments syntax highlighting, local images, collapsible details, heading outline.
- Relative Markdown links open internally; external web links open the browser.
- File watching handles ordinary edits and atomic replacement saves.
- Settings store the window layout, including the Contents pane's width, dock
  position, and visibility. They also store zoom, tool, theme, recent files,
  up to 100 reading positions, page width, and heading-link preference.
- Rendered pages live in an automatically removed temporary folder. Source files
  are only read. There is no local web server and no online rendering service.
- Document HTML is sanitised. Only bundled application, math, and Qt WebChannel scripts execute.
  Network subresources are blocked. Remote images, document scripts, embedded
  frames, and remote CSS are not supported.
- Pages load from temporary files to avoid Qt's `setHtml()` 2 MB size limit.

## Beta limits

This approximates GitHub styling rather than its complete rendering pipeline.
GitHub-specific alerts, editing, tabs, and cross-document search
are outside this beta. Uncommon heading punctuation/emoji anchors may differ.

Positions use scroll coordinates. A major rewrite or an image that loads late can
shift the exact restored passage. Input files are expected to be UTF-8.

**File → Export as PDF…** saves the current preview on A4 pages with selectable,
searchable text. **File → Print…** opens the system print dialog and sends
rasterised pages to the selected printer at 300 dpi.

## Checks

Run the same Python and headless Qt checks as GitHub Actions with `tools/check.sh`.
`poppler-utils` supplies the PDF checks. The release workflow also builds the
committed source twice and tests installing and uninstalling the archive.

```sh
.venv/bin/python -m unittest discover -s tests -v
QT_QPA_PLATFORM=offscreen QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu \
  .venv/bin/python tests/qt_smoke.py
QT_QPA_PLATFORM=offscreen QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu \
  .venv/bin/python tests/qt_display.py
.venv/bin/python tests/qt_math.py
.venv/bin/python tests/qt_source.py
.venv/bin/python tests/qt_notebook.py
```

The checks cover rendering, sanitisation, real Qt mouse selection/panning,
clipboard copying, links, search, zoom, themes, automatic reload, large documents,
native scrollbar synchronisation, fast input coalescing, stale-message rejection,
resize stability, fixed page width, case-sensitive search, zoom controls, information,
desktop registration, native printing, and selectable-text PDF export. `poppler-utils` supplies the PDF verification tools. Test settings
are isolated from normal use.

The additional display checks exercise the width slider's preview/Apply/Cancel
behaviour, retained settings after reload, duplicate-heading anchors and hover
icons, realistic reviewer-table readability, and the About/license dialogs.
Table column preferences are inferred from the header and up to 64 data rows;
unusual hand-written HTML with merged header cells keeps the browser's normal
layout. Printing removes screen-only column minimums and heading-link icons.

Notebook checks exercise saved SVG/PNG plots, attachments, HTML tables, math,
errors, text fallbacks, code copying, search, fit/resize behaviour, themes, file
refresh, links, inert code/scripts, and PDF printing. An optional path argument to
`tests/qt_notebook.py` also checks an existing notebook and its saved images.

`tests/qt_sidebar.py` checks divider drags in both directions, reading position,
resuming a drag during refresh, fit modes, either dock side, and native scrollbar
transitions.

`tests/qt_diagrams.py` verifies nine diagram types, natural sizing, source fallback,
math coexistence, delayed reading-position/tool restoration, theme changes,
resize/zoom stability, and printing in the actual Qt browser.
