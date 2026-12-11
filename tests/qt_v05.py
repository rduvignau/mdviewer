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
fixture.write_text(fixture.read_text() + '\n```python\nprint(\"hello\")\n```\n' + '\n\n'.join('Reading paragraph '+str(i) for i in range(100)))
settings = QSettings(str(root / 'settings.ini'), QSettings.Format.IniFormat)
window = ViewerWindow(fixture, settings)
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
    wait_for(lambda: js('!!window.reader'), 'reader ready')
    viewport = window.document_view.viewport
    wait_for(lambda: not viewport.timer.isActive() and not viewport.cover.isVisible(), 'initial settling')
    assert window.page_width == 1100 and not window.heading_links
    assert js('getComputedStyle(document.querySelector(".reader-heading-anchor")).display') == 'none'
    assert [window.zoom_box.itemText(i) for i in range(window.zoom_box.count())] == ['Fit Width','Auto Fit','12%','25%','33%','50%','66%','75%','100%','125%','150%','200%','400%']
    js('document.querySelector(".reader-copy-code").click()')
    wait_for(lambda: app.clipboard().text() == 'print("hello")\n', 'code clipboard')
    window.apply_reader_options(1100, False, copy_code=False, persist=False)
    wait_for(lambda: js('getComputedStyle(document.querySelector(".reader-copy-code")).display') == 'none', 'copy toggle')
    window.apply_reader_options(1100, False, copy_code=True, table_scroll=False, persist=False)
    wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') > 1100, 'expanded paper')
    assert js('getComputedStyle(document.querySelector("table")).display') == 'table'
    window.apply_reader_options(1100, True, table_scroll=True, persist=False)
    wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1100, 'local table scrolling')
    assert js('document.querySelector("table").scrollWidth > document.querySelector("table").clientWidth')
    assert js('getComputedStyle(document.querySelector("h1")).cursor') == 'text'
    icon = json.loads(js('JSON.stringify((()=>{const r=document.querySelector(".reader-heading-anchor").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    QTest.mouseMove(window.web.focusProxy(), QPoint(round(icon['x']),round(icon['y'])))
    wait_for(lambda: js('getComputedStyle(document.querySelector(".reader-heading-anchor")).opacity') == '1', 'gutter hover')
    QTest.mouseClick(window.web.focusProxy(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(round(icon['x']),round(icon['y'])))
    wait_for(lambda: js('scrollY') > 0, 'heading click')
    assert window.hand_action.isChecked()
    print('PASS: code clipboard and toggles, local/whole-document tables, optional heading behavior',flush=True)
    window.set_zoom(.12)
    QTest.qWait(300)
    assert abs(float(js("document.body.style.zoom")) * window.web.zoomFactor()-.12)<.001
    assert window.zoom_box.currentText() == '12%'
    assert js("document.scrollingElement.scrollWidth <= innerWidth+2"), js("document.scrollingElement.scrollWidth")
    window.set_zoom_mode('auto-fit')
    wait_for(lambda: abs(window.zoom-1)<.001, 'auto fit cap')
    window.set_zoom_mode('fit-width')
    wait_for(lambda: abs(window.zoom-viewport.width()/1112)<.002, 'fit width')
    window.resize(900, 850)
    wait_for(lambda: not viewport.timer.isActive() and not viewport.cover.isVisible() and abs(window.zoom-viewport.width()/1112)<.002, 'fit width resize')
    assert not window.document_view.horizontal.isVisible()
    old_size=window.web.size()
    window.contents_action.trigger()
    assert window.layout_cover.isVisible()
    QTest.qWait(70)
    assert window.layout_cover.isVisible() and window.web.size()==old_size
    wait_for(lambda: not window.layout_cover.isVisible(), 'contents settled')
    assert window.outline.isVisible()
    assert window.web.size()==viewport.size()
    assert abs(window.zoom-viewport.width()/1112)<.002
    window.outline.close()
    assert window.layout_cover.isVisible()
    wait_for(lambda: not window.layout_cover.isVisible(), 'contents close settled')
    assert not window.outline.isVisible()
    window.resize(1440,900)
    window.set_zoom(1)
    wait_for(lambda: not viewport.timer.isActive() and not viewport.cover.isVisible(), 'screenshot settle')
    window.grab().save('/tmp/viewer-v05.png')
    print('PASS: 12% zoom, Auto Fit, responsive Fit Width, covered sidebar open/close',flush=True)
finally:
    window.close()
    wait_for(lambda: not window.isVisible(), "close")
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
