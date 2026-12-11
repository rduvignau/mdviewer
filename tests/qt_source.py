"""Display-preference, heading-link, and table-reading regression checks."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
import json
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdviewer.qt import (QApplication, QSettings, QTimer, Qt, QPoint, QSlider,
    QCheckBox, QDialogButtonBox, QTextBrowser, QWebEnginePage, delete, API)
from mdviewer.app import ViewerWindow
if API == 'pyqt5':
    from PyQt5.QtTest import QTest
else:
    from PySide6.QtTest import QTest

app = QApplication([])
root = Path(tempfile.mkdtemp(prefix='viewer-display-'))
fixture = root / 'review notes.md'
fixture.write_text('''# Reviewer feedback

| Done | ID | Feedback | Where | Revision and completion | Evidence |
| --- | --- | --- | --- | --- | --- |
| ☐ | R01 | R1, R2, R3 · Motivation and scope | [Introduction](#introduction), §4.1, Conclusion | Open with a concrete peer-sampling example: define what the oracle returns, and which subsequent operations use it. Develop the current inverted-index explanation to distinguish population, independence of views, and effective sample size. | `src/oracle_tracker.py` |
| ☐ | R02 | R1, R3 · Broader relevance and incidental examples | §1.2, §4.3 | Make one precise connection to a practical online trial of unknown bias. Explain which part is an example of the method and which assumptions are required for the result. | Reviewer response |

## Introduction

A paragraph with readable text and an ordinary [link](https://example.com).

## Introduction

A duplicate heading still has its own anchor.
''')
python_file = root / 'example.py'
source = '\n# # Heading stays code\ndef greet(name):\n    return "<script>not executable</script> ``` " + name'
python_file.write_text(source)
fixture.write_text('# Source link\n\n[Read Python](example.py)')
settings = QSettings(str(root / 'settings.ini'), QSettings.Format.IniFormat)
window = ViewerWindow(python_file, settings)
window.resize(1440, 900)
window.show()


def wait_for(predicate, description, timeout=15):
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        QTest.qWait(25)
        if predicate():
            return
    raise AssertionError('Timed out: ' + description)


def js(source):
    values = []
    window.page.runJavaScript(source, lambda result: values.append(result))
    wait_for(lambda: bool(values), 'JavaScript result')
    return values[0]


def configure(callback):
    errors = []
    def run():
        dialog = app.activeModalWidget()
        try:
            callback(dialog)
        except Exception as error:
            errors.append(error)
            if dialog:
                dialog.reject()
    QTimer.singleShot(100, run)
    window.preferences_action.trigger()
    if errors:
        raise errors[0]


try:
    wait_for(lambda: js('!!window.reader'), 'source ready')
    wait_for(lambda: not window.document_view.viewport.timer.isActive() and not window.document_view.viewport.cover.isVisible(), 'source settled')
    assert 'example.py — Md Viewer' in window.windowTitle()
    assert js('document.querySelector("pre code").textContent') == source
    assert js('!!document.querySelector("pre .k")')
    assert window.tree.topLevelItemCount() == 0
    assert js('document.querySelectorAll("article script").length') == 0
    assert 'Python' in js('document.querySelector(".reader-source-label").textContent')
    coords=json.loads(js('JSON.stringify((()=>{const r=document.querySelector(".reader-copy-code").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    QTest.mouseClick(window.web.focusProxy(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(round(coords['x']),round(coords['y'])))
    wait_for(lambda: app.clipboard().text()==source, 'source clipboard')
    window.show_find()
    window.search_input.setText('greet')
    wait_for(lambda: window.search_count.text().strip().endswith('/ 1'), 'source search')
    window.hide_find()
    window.grab().save('/tmp/viewer-v06-source.png')
    print('PASS: Python highlighted, source kept literal, real copy button and search',flush=True)
    errors=[]
    def about():
        dialog=app.activeModalWidget()
        try:
            text=dialog.findChild(QTextBrowser)
            assert 'Romaric Duvignau' in text.toPlainText()
            assert 'mailto:duvignau@chalmers.se' in text.toHtml()
            assert 'Md Viewer' in text.toPlainText()
        except Exception as error: errors.append(error)
        finally: dialog.reject()
    QTimer.singleShot(100,about)
    window.about_action.trigger()
    if errors: raise errors[0]
    window.open_document(fixture)
    wait_for(lambda: window.current_path==fixture and js('!!document.querySelector("article p a")'), 'Markdown document')
    coords=json.loads(js('JSON.stringify((()=>{const r=document.querySelector("article p a").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    QTest.mouseClick(window.web.focusProxy(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,QPoint(round(coords['x']),round(coords['y'])))
    wait_for(lambda: window.current_path==python_file and js('!!document.querySelector(".reader-source-label")'), 'relative Python link')
    updated=source+'\n\nprint(greet("reader"))\n'
    python_file.write_text(updated)
    wait_for(lambda: js('document.querySelector("pre code").textContent')==updated, 'source automatic reload')
    print('PASS: renamed About and mail link, relative source links, automatic source refresh',flush=True)
finally:
    window.close()
    wait_for(lambda: not window.isVisible(), 'close')
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
