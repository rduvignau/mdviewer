"""Exercise alert colours/icons, text selection, and printing in the actual Qt browser."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdviewer.qt import QApplication, QSettings, QWebEnginePage, QPrinter, delete, API
from mdviewer.app import ViewerWindow
if API == 'pyqt5':
    from PyQt5.QtTest import QTest
else:
    from PySide6.QtTest import QTest

app = QApplication([])
app.setApplicationName('Md Viewer alert test')
root = Path(tempfile.mkdtemp(prefix='viewer-alerts-'))
settings = QSettings(str(root/'settings.ini'), QSettings.Format.IniFormat)
settings.setValue('theme', 'light')
settings.setValue('mode', 'select')
window = ViewerWindow(Path(__file__).resolve().parents[1] / 'examples' / 'ALERTS.md', settings)
window.resize(1250, 1000)
window.show()


def wait_for(predicate, description, timeout=20):
    started=time.monotonic()
    while time.monotonic()-started < timeout:
        QTest.qWait(25)
        if predicate(): return
    raise AssertionError('Timed out: '+description)


def js(source):
    values=[]
    window.page.runJavaScript(source, lambda result: values.append(result))
    wait_for(lambda:bool(values), 'JavaScript result')
    return values[0]


def alerts_ready(theme, previous_url=''):
    return (window.configured_url != previous_url
            and window.configured_url == window.rendered_url
            and js(f'!!window.reader && document.documentElement.dataset.theme==="{theme}"'
                   ' && document.querySelectorAll(".markdown-alert").length===6'))


try:
    wait_for(lambda: alerts_ready('light'), 'alerts loaded')
    expected = {'light':['rgb(9, 105, 218)', 'rgb(26, 127, 55)', 'rgb(130, 80, 223)', 'rgb(154, 103, 0)', 'rgb(209, 36, 47)'],
                'dark':['rgb(68, 147, 248)', 'rgb(63, 185, 80)', 'rgb(171, 125, 248)', 'rgb(210, 153, 34)', 'rgb(248, 81, 73)']}
    for theme in ['light', 'dark']:
        previous_url = window.configured_url
        window.set_theme(theme)
        wait_for(lambda: alerts_ready(theme, previous_url), theme+' theme reload')
        colors=js('Array.from(document.querySelectorAll(".markdown-alert-title")).slice(0,5).map(e=>getComputedStyle(e).color)')
        assert colors==expected[theme], (theme, colors)
        assert js('Array.from(document.querySelectorAll(".markdown-alert-title")).every(e=>getComputedStyle(e,"::before").webkitMaskImage.includes("data:image/svg+xml"))')
        assert js('Array.from(document.querySelectorAll(".markdown-alert")).every(e=>getComputedStyle(e).borderLeftWidth==="4px")')
        assert js('document.querySelectorAll(".katex").length')==1
        assert js('document.querySelector("article pre code").textContent.startsWith("> [!NOTE]")')
        assert js('document.documentElement.scrollWidth <= innerWidth')
        window.grab().save('/tmp/viewer-v091-alerts-'+theme+'.png')
    js('(()=>{let r=document.createRange();r.selectNodeContents(document.querySelector(".markdown-alert"));let s=getSelection();s.removeAllRanges();s.addRange(r)})()')
    assert 'Note' in js('getSelection().toString()')
    assert 'Useful context' in js('getSelection().toString()')
    print('PASS: all alert types, explicit light/dark colours, icons, readable selection, math, literal code, no overflow', flush=True)
    output=root/'alerts.pdf'
    printer=window.new_printer()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(output))
    window.start_print(printer)
    wait_for(lambda:window.printer is None and output.is_file(), 'printing', 45)
    assert output.stat().st_size>10000
    print('PASS: native printing from dark document theme:',output, flush=True)
finally:
    window.close()
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
