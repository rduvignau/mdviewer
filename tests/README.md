# Development and regression checks

The reference environment is Ubuntu 24.04 with Python 3.12 and system PyQt5
WebEngine. Install the system packages and test tools, then create the virtual
environment from the repository root.

```sh
sudo apt install python3-venv python3-pyqt5.qtwebengine desktop-file-utils libglib2.0-bin poppler-utils xvfb xauth
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --ignore-installed -r requirements-lock.txt
./run.sh
```

Use `./install-desktop.sh` to register a checkout in the application menu and
Dolphin’s **Open With** menu. Remove that registration with
`./install-desktop.sh --uninstall`.

### Experimental Qt 6 checkout

```sh
python3 -m venv .venv-qt6
.venv-qt6/bin/python -m pip install -r requirements-qt6.txt
MDVIEWER_QT_API=pyside6 .venv-qt6/bin/python -m mdviewer
```

Automatic selection prefers system PyQt5 WebEngine. See the [release checklist](../RELEASING.md)
for the current Qt 6 testing status.

## Run the checks

From the repository root, run `tools/check.sh` to execute the Python and headless
Qt regression suites. On a headless machine, run `xvfb-run -a ./tools/check.sh`.
Use a regular user account. Test settings are isolated from the normal app
settings.

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/qt_smoke.py
.venv/bin/python tests/qt_display.py
.venv/bin/python tests/qt_math.py
.venv/bin/python tests/qt_source.py
.venv/bin/python tests/qt_notebook.py
```

- **Smoke checks** exercise mouse selection and panning, clipboard copying,
  navigation, search, zoom, automatic reload, large documents, native scrollbars,
  buffered resizing, desktop registration, printing, and selectable-text PDF
  export. Poppler supplies the PDF verification tools.
- **Display checks** cover saved preferences, preview and cancel behavior,
  duplicate-heading anchors, wide tables, and the About and license dialogs.
- **Notebook checks** cover saved images and HTML tables, math, attachments,
  search, copying, themes, resize, reload, links, inert outputs, and PDF
  printing. Pass a notebook path to `tests/qt_notebook.py` to check a local file
  and its saved images.
- **Sidebar checks** cover divider drags, buffered layout updates, fit modes,
  either dock side, scrollbar transitions, and restored layout after restarting.
- **Diagram and alert checks** cover Mermaid output and fallback, alert colors
  and icons, theme changes, reading-position restoration, and printing.

GitHub Actions runs the regression suite on Ubuntu 24.04, builds the source
archive twice, and exercises installing and uninstalling the archive in an
isolated home. See the [release process](../RELEASING.md) to reproduce those steps.
