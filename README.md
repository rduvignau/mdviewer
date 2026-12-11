# Md Viewer · 1.0.1

An offline document reader for KDE with GitHub-style rendering and reading tools inspired by Okular.

## Capabilities

Read Markdown with tables, alerts, emoji, Mermaid diagrams, and LaTeX math. Open
saved Jupyter notebooks with their plots and outputs, browse highlighted source
code, and filter CSV or TSV tables. Use the Contents pane, search, and zoom while
reading, or export the current preview to a searchable, selectable-text PDF.

[![Md Viewer showing the Welcome document, its table of shortcuts, and the Contents pane](docs/screenshots/markdown.png)](docs/screenshots/markdown.png)

| GitHub-style alerts | Mermaid diagrams |
| --- | --- |
| [![GitHub-style alerts in dark mode](docs/screenshots/alerts.png)](docs/screenshots/alerts.png) | [![A Mermaid flowchart and sequence diagram](docs/screenshots/diagrams.png)](docs/screenshots/diagrams.png) |
| **Mathematics** | **Jupyter notebook** |
| [![Inline and display equations rendered with KaTeX](docs/screenshots/math.png)](docs/screenshots/math.png) | [![Jupyter code, a saved results table, and a plot](docs/screenshots/notebook.png)](docs/screenshots/notebook.png) |

## Install

The supported setup is Ubuntu or Kubuntu 24.04 with system Qt 5.15 WebEngine.
The `plasma-integration` package supplies native Qt styling on Plasma 5.
The PySide6/Qt 6 runtime is experimental.

From an unpacked release or checkout, run these commands as a regular user.

```sh
sudo apt update
sudo apt install python3-venv python3-pyqt5.qtwebengine desktop-file-utils
./install.sh
```

Open **Md Viewer** from the application menu or **Open With → Md Viewer** in
Dolphin. The terminal launcher accepts an optional file path.

```sh
~/.local/bin/mdviewer /path/to/document.md
```

The installer creates a per-user environment with pinned Python dependencies and
registers the desktop entry. Installation uses a Python package index or a local
wheel directory. The installed viewer opens files offline and can run after the
source directory is moved or removed. Close the viewer and rerun `./install.sh`
from a newer release to upgrade.

### Uninstall

Close the viewer, then run `~/.local/bin/mdviewer-uninstall`. You can also run
`./uninstall.sh` from the source directory. Use the same home and XDG directories
as for installation. Documents, viewer preferences, and other apps’ file
associations are preserved.

## Reading tools

- **Ctrl+O** opens a file, and **F5** reloads it. The viewer also reloads on save.
- **F6** shows Contents, **Ctrl+F** opens search, and **F11** toggles full screen.
- **Ctrl+1** switches to Browse, and **Ctrl+2** switches to Text Selection.
- **File → Export as PDF…** creates a selectable-text PDF. **Ctrl+P** opens the
  system print dialog.

Open the [bundled examples](examples/) from the **Help** menu for a walkthrough
of Markdown, alerts, diagrams, math, and notebooks.

[Changelog](CHANGELOG.md) · [Development and tests](tests/README.md) · [Release process](RELEASING.md)

## Credits

Romaric Duvignau guided the design and testing. OpenAI Codex wrote the application
code. The reading experience draws on Okular, and the document styling draws on
GitHub.

[MIT license](LICENSE) · [Third-party credits and licenses](CREDITS.md)
