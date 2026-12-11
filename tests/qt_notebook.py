"""Exercise notebooks through the real Qt window without running their code."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')
import json
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from notebook_fixture import notebook, code, rich, PNG
from mdviewer.qt import QApplication,QSettings,QWebEnginePage,QPrinter,Qt,QPoint,API,delete
from mdviewer.app import ViewerWindow
if API == 'pyqt5':
    from PyQt5.QtTest import QTest
else:
    from PySide6.QtTest import QTest

app=QApplication([])
root=Path(tempfile.mkdtemp(prefix='viewer-notebook-'))
fixture=root/'saved.ipynb'
sentinel=root/'executed.txt'
value=notebook()
value['cells'].append({'cell_type':'markdown','metadata':{},'source':'![Attachment](attachment:figure.png)','attachments':{'figure.png':{'image/png':PNG}}})
value['cells'].append(code(f'from pathlib import Path\nPath({str(sentinel)!r}).write_text("executed")',[
    rich({'text/html':'<script>window.compromised=true</script>','text/plain':'Saved static fallback'}),
    {'output_type':'error','ename':'ValueError','evalue':'saved error','traceback':['\x1b[31mValueError: saved error\x1b[0m']},
    rich({'application/vnd.jupyter.widget-view+json':{'model_id':'missing'}})],6))
fixture.write_text(json.dumps(value))
settings=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
window=ViewerWindow(fixture,settings)
window.resize(1440,1000)
window.show()


def wait_for(predicate,description,timeout=20):
    start=time.monotonic()
    while time.monotonic()-start<timeout:
        QTest.qWait(25)
        if predicate(): return
    raise AssertionError('Timed out: '+description)


def js(source):
    result=[]
    window.page.runJavaScript(source,lambda v:result.append(v))
    wait_for(lambda:bool(result),'JavaScript response')
    return result[0]


def settled():
    vp=window.document_view.viewport
    return not vp.timer.isActive() and not vp.cover.isVisible() and window.web.size()==vp.size()


def open_document(path):
    previous=window.web.url().toString()
    window.open_document(path)
    wait_for(lambda: window.web.url().toString()!=previous and js('!!window.reader'),'new document')
    wait_for(settled,'new document settling')


try:
    wait_for(lambda:js('!!window.reader'),'notebook load')
    wait_for(settled,'notebook settling')
    wait_for(lambda:js('Array.from(document.querySelectorAll("article img")).every(x=>x.complete && x.naturalWidth>0)'),'offline saved plots and attachments')
    assert js('document.querySelectorAll(".nb-cell").length')==len(value['cells'])
    assert js('document.querySelectorAll("article img").length')==3
    assert js('document.querySelectorAll(".katex").length')==3
    assert js('document.querySelector(".nb-output-html table").textContent.includes("Observation")')
    assert not sentinel.exists() and not js('!!window.compromised')
    assert 'Saved static fallback' in js('document.querySelector("article").innerText')
    assert js('document.querySelectorAll(".nb-error").length')==1
    assert js('document.querySelectorAll(".nb-output-unavailable").length')==1
    assert window.file_information()['Saved outputs']=='8'
    assert window.tree.topLevelItemCount()==1
    assert not js('!!document.querySelector(".nb-cell details, .nb-cell script, .nb-cell iframe")')
    coords=json.loads(js('JSON.stringify((()=>{const r=document.querySelector(".nb-input .reader-copy-code").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    QTest.mouseClick(window.web.focusProxy(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(coords['x']),round(coords['y'])))
    wait_for(lambda:app.clipboard().text()=='print("Hello from a saved notebook")','exact code copy')
    window.show_find();window.search_input.setText('Hello from a saved notebook')
    wait_for(lambda:window.search_count.text().strip().endswith('/ 2'),'search code and output')
    window.hide_find()
    window.grab().save('/tmp/viewer-v08-notebook.png')
    print('PASS: Markdown/math/code, saved HTML tables and SVG/PNG plots, attachments, search, copy, errors and fallback; no execution',flush=True)
    vp=window.document_view.viewport
    original=window.web.size()
    window.resize(1150,900);QTest.qWait(50)
    assert window.web.size()==original
    wait_for(settled,'buffered notebook resize')
    assert js('document.querySelectorAll("article img").length')==3
    window.set_zoom_mode('fit-width')
    wait_for(lambda:not window.document_view.horizontal.isVisible(),'notebook fit width')
    window.set_theme('dark')
    wait_for(lambda:js('document.documentElement && document.documentElement.dataset.theme')=='dark' and js('!!document.querySelector(".nb-notebook")'),'dark notebook')
    assert js('getComputedStyle(document.querySelector(".nb-output-text")).backgroundColor')=='rgba(0, 0, 0, 0)'
    window.set_theme('light')
    wait_for(lambda:js('document.documentElement && document.documentElement.dataset.theme')=='light' and js('!!document.querySelector(".nb-notebook")'),'light notebook')
    updated=json.loads(fixture.read_text());updated['cells'][0]['source']+='\n\nReload marker.'
    fixture.write_text(json.dumps(updated))
    wait_for(lambda:js('document.body && document.body.innerText.includes("Reload marker.")'),'notebook auto refresh')
    link=root/'links.md';link.write_text('[Notebook](saved.ipynb)')
    open_document(link)
    coords=json.loads(js('JSON.stringify((()=>{const r=document.querySelector("article p a").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    QTest.mouseClick(window.web.focusProxy(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,QPoint(round(coords['x']),round(coords['y'])))
    wait_for(lambda:window.current_path==fixture and js('!!document.querySelector(".nb-notebook")'),'relative notebook link')
    wait_for(settled,'linked notebook settling')
    print('PASS: buffered resize, Fit Width, dark/light notebook, automatic refresh and relative notebook links',flush=True)
    if len(sys.argv)>1:
        real=Path(sys.argv[1]).resolve();open_document(real)
        wait_for(lambda:js('Array.from(document.querySelectorAll("article img")).every(x=>x.complete && x.naturalWidth>0)'),'real notebook images')
        expected=json.loads(real.read_text())
        assert js('document.querySelectorAll(".nb-cell").length')==len(expected['cells'])
        saved_images=sum(1 for cell in expected['cells'] for out in cell.get('outputs',[])
                         if any(m in out.get('data',{}) for m in ['image/png','image/svg+xml','image/jpeg','image/gif','image/webp']))
        assert js('document.querySelectorAll(".nb-output-image img").length')==saved_images
        window.resize(1440,1000);window.set_zoom(1)
        wait_for(settled,'real notebook settling')
        js('scrollTo(0,0)');QTest.qWait(100)
        window.grab().save('/tmp/viewer-v08-real-notebook.png')
        print(f'PASS: actual notebook, all {len(expected["cells"])} cells and {saved_images} saved plots',flush=True)
    output=Path('/tmp/viewer-v08-notebook.pdf')
    printer=window.new_printer();printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat);printer.setOutputFileName(str(output))
    window.start_print(printer)
    wait_for(lambda:window.printer is None and output.is_file(),'notebook PDF printing',45)
    assert output.stat().st_size>10000
    assert not sentinel.exists()
    print('PASS: notebook printing; PDF:',output,flush=True)
finally:
    window.close();wait_for(lambda:not window.isVisible(),'close')
    window.web.setPage(QWebEnginePage(window.web));delete(window.page);delete(window.profile)
