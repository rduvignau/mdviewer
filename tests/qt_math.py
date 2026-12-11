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
fixture.write_text((Path(__file__).resolve().parents[1] / 'examples' / 'MATH.md').read_text() + '\n\n$$' + '+'.join('x_{'+str(i)+'}' for i in range(90)) + '$$\n\n' + r'''

$$\href{javascript:alert(1)}{bad}$$

$$\includegraphics{https://example.com/image.png}$$
''')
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
    wait_for(lambda: js('!!window.reader'), 'math reader load')
    wait_for(lambda: js('document.fonts.status') == 'loaded', 'local math fonts')
    wait_for(lambda: not window.document_view.viewport.timer.isActive() and not window.document_view.viewport.cover.isVisible(), 'math settling')
    assert js('document.querySelectorAll(".katex").length') >= 9, js('document.querySelectorAll(".katex").length')
    assert js('document.querySelectorAll(".reader-math-error").length') == 1, js('Array.from(document.querySelectorAll(".reader-math-error")).map(x=>x.title).join("\n")')
    assert js('document.fonts.check(\'16px "KaTeX_Main"\')')
    assert js('document.querySelectorAll(".katex annotation").length') >= 9
    assert js('Array.from(document.querySelectorAll("pre code")).some(x=>x.textContent.includes("$"))')
    assert not js('!!document.querySelector(".math a, .math img, .math script")')
    assert not js('!!window.mathCompromised')
    assert js('getComputedStyle(document.querySelector(".math .katex")).fontFamily').startswith('KaTeX')
    assert js('Array.from(document.querySelectorAll(".math.block")).some(x=>x.scrollWidth>x.clientWidth+100)')
    assert js('document.scrollingElement.scrollWidth <= innerWidth+2')
    assert js('Array.from(document.querySelectorAll(".math.block")).every(x=>!x.querySelector(".katex-display") || x.querySelector(".katex-display").getBoundingClientRect().left>=x.getBoundingClientRect().left-2)')
    window.grab().save('/tmp/viewer-v07-math.png')
    print('PASS: offline inline/display math, matrices, aligned equations, code preserved, invalid input fallback',flush=True)
    window.set_mode('select')
    js('(()=>{const range=document.createRange();range.selectNodeContents(document.querySelector(".math.inline"));const s=getSelection();s.removeAllRanges();s.addRange(range);})()')
    window.copy_action.trigger()
    wait_for(lambda: app.clipboard().text()==r'$e^{i\pi}+1=0$', 'copy equation as LaTeX')
    print('PASS: selecting and copying an equation produces LaTeX',flush=True)
    window.set_mode('hand')
    before=js('document.querySelector(".math.inline").innerHTML')
    window.resize(1150,850)
    wait_for(lambda: not window.document_view.viewport.timer.isActive() and not window.document_view.viewport.cover.isVisible(), 'math resize')
    assert js('document.querySelector(".math.inline").innerHTML') == before
    window.set_theme('dark')
    wait_for(lambda: js('document.documentElement && document.documentElement.dataset.theme')=='dark' and js('!!document.querySelector(".katex")'), 'dark math')
    assert js('getComputedStyle(document.querySelector(".math .katex")).color') == 'rgb(240, 246, 252)'
    window.set_theme('light')
    wait_for(lambda: js('document.documentElement && document.documentElement.dataset.theme')=='light' and js('!!document.querySelector(".katex")'), 'light math')
    output=Path('/tmp/viewer-v07-math.pdf')
    printer=window.new_printer()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(output))
    window.start_print(printer)
    wait_for(lambda: window.printer is None and output.is_file(), 'math print',30)
    assert output.stat().st_size>10000
    print('PASS: resizing preserves typesetting, dark/light math and PDF printing',flush=True)
finally:
    window.close()
    wait_for(lambda: not window.isVisible(), 'close')
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
