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
    QCheckBox, QDialogButtonBox, QTextBrowser, QWebEnginePage, delete, API, QPrinter)
from mdviewer.app import ViewerWindow
if API == 'pyqt5':
    from PyQt5.QtTest import QTest
else:
    from PySide6.QtTest import QTest

app = QApplication([])
app.setApplicationName("Md Viewer diagram test")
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
fixture.write_text((Path(__file__).resolve().parents[1] / 'examples' / 'DIAGRAMS.md').read_text() + '\n\n```mermaid\nthis is not a diagram\n```\n')
settings = QSettings(str(root / 'settings.ini'), QSettings.Format.IniFormat)
settings.setValue('mode','select')
settings.setValue('zoom',1.25)
settings.setValue('positions',json.dumps({str(fixture):{'x':0,'y':400}}))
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
    wait_for(lambda: js('!!window.reader'), 'diagram rendering', 45)
    wait_for(lambda: not window.document_view.viewport.timer.isActive() and not window.document_view.viewport.cover.isVisible(), 'diagram settling')
    wait_for(lambda: window.configured_url==window.rendered_url and js('scrollY')>398,'saved position after diagram rendering')
    assert js('document.body.classList.contains("select-mode")')
    assert window.web.zoomFactor()==1.25
    window.set_zoom(1)
    js('scrollTo(0,0)')
    assert js('document.querySelectorAll(".reader-diagram-rendered img").length') == 9, js('document.querySelectorAll(".reader-diagram-rendered img").length')
    assert js('document.querySelectorAll(".reader-diagram-error").length') == 1
    assert js('document.querySelectorAll(".katex").length') == 1
    assert js('Array.from(document.querySelectorAll(".reader-diagram-rendered img")).every(x=>x.complete && x.naturalWidth>0)')
    assert not js('document.documentElement.classList.contains("reader-diagrams-loading")')
    assert js('document.querySelector(".reader-diagram-error code").textContent').strip() == 'this is not a diagram'
    assert js('document.querySelectorAll(".reader-diagram-error .reader-copy-code").length')==1
    assert not js('!!document.querySelector(".reader-diagram-rendered svg, .reader-diagram-rendered a, .reader-diagram-rendered iframe")')
    assert js('document.querySelector("article pre code").textContent.includes("```mermaid")')
    window.grab().save('/tmp/viewer-v09-diagrams.png')
    print('PASS: nine local diagram types; static image output; malformed source and nested example code remain readable',flush=True)
    sources=js('JSON.stringify(Array.from(document.querySelectorAll(".reader-diagram-rendered img")).map(x=>x.src))')
    window.resize(1150,850)
    wait_for(lambda:not window.document_view.viewport.timer.isActive() and not window.document_view.viewport.cover.isVisible(),'resize')
    window.set_zoom(1.25)
    QTest.qWait(150)
    assert js('JSON.stringify(Array.from(document.querySelectorAll(".reader-diagram-rendered img")).map(x=>x.src))')==sources
    window.set_theme('dark')
    wait_for(lambda:js('!!window.reader && document.documentElement.dataset.theme==="dark" && document.querySelectorAll(".reader-diagram-rendered img").length===9'),'dark diagrams',45)
    assert js('JSON.stringify(Array.from(document.querySelectorAll(".reader-diagram-rendered img")).map(x=>x.src))')!=sources
    window.set_theme('light')
    wait_for(lambda:js('!!window.reader && document.documentElement.dataset.theme==="light" && document.querySelectorAll(".reader-diagram-rendered img").length===9'),'light diagrams',45)
    window.set_zoom(1)
    output=Path('/tmp/viewer-v09-diagrams.pdf')
    printer=window.new_printer();printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat);printer.setOutputFileName(str(output))
    window.start_print(printer)
    wait_for(lambda:window.printer is None and output.is_file(),'print diagrams',45)
    assert output.stat().st_size>10000
    print('PASS: resizing/zoom reuse diagrams; dark/light themes and printing',flush=True)
finally:
    window.close();wait_for(lambda:not window.isVisible(),'close')
    window.web.setPage(QWebEnginePage(window.web));delete(window.page);delete(window.profile)
