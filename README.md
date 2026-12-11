# Md Viewer · 1.1

An offline document reader with GitHub-style rendering and reading tools inspired by Okular.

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

Tested on Kubuntu 24.04.4, Ubuntu 26.04.1, and macOS 26.6.2.

### Ubuntu and Kubuntu

The Linux installer uses system Qt 5 WebEngine.
The `plasma-integration` package supplies native Qt styling on Plasma 5.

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

#### Uninstall

Close the viewer, then run `~/.local/bin/mdviewer-uninstall`. You can also run
`./uninstall.sh` from the source directory. Use the same home and XDG directories
as for installation. Documents, viewer preferences, and other apps’ file
associations are preserved.

### macOS

The macOS setup uses the experimental PySide6/Qt 6 runtime. It was tested on
Apple Silicon with Python 3.14.8 and PySide6 6.12.1.

Open Terminal and go to your checkout. The commands below assume it lives at
`~/mdviewer` and that `python3` runs Python 3.14.

```sh
cd ~/mdviewer
python3 -m venv .venv-qt6
.venv-qt6/bin/python -m pip install -r requirements-qt6.txt 'PySide6==6.12.1'
```

The PySide6 pin installs the tested version and its matching Qt WebEngine
package. Open the bundled Welcome document from the checkout directory.

```sh
MDVIEWER_QT_API=pyside6 .venv-qt6/bin/python -m mdviewer examples/WELCOME.md
```

To open your own document, replace `examples/WELCOME.md` with its path in
quotes. Run the command from the checkout directory each time. Use this launcher
with `.venv-qt6` because `./run.sh` expects an environment named `.venv`.

Once the Welcome test works, simply ask your favorite agent to make it your
default app for Markdown files.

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
