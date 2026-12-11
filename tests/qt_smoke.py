"""Exercise the actual Qt/Chromium reader; no test-only application hooks."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
import json
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mdviewer.qt import (QSettings, Qt, QPoint, QCoreApplication, QEvent,
                         QApplication, QFileDialog, QLabel, QLineEdit, QWebEnginePage, delete, API, QPrinter,
                         QMouseEvent, QPointF, QWheelEvent, QStatusBar, QTimer)
if API == "pyqt5":
    from PyQt5.QtTest import QTest
else:
    from PySide6.QtTest import QTest
from mdviewer.app import ViewerWindow

app = QApplication([])
root = Path(tempfile.mkdtemp(prefix="viewer-qa-"))
settings = QSettings(str(root / "settings.ini"), QSettings.Format.IniFormat)
first = root / 'first document.md'
second = root / 'second.md'
first.write_text('---\ntitle: "<b>Reader metadata</b>"\nauthor: Ada Lovelace\ntags: [kde, notes]\n---\n'
                 '# Reading test :bulb:\n\n[Second](second.md#target)\n\n[Jump](#bottom)\n\n'
                 + '\n\n'.join(f'Paragraph {i}: Select this passage and copy it.' for i in range(90))
                 + '\n\n## Bottom\n\nEnd of first document. :warning: `:warning:`\n')
second.write_text('# Second document\n\n## Target\n\nA linked passage.\n\n[CSV preview](records.csv)')
window = ViewerWindow(first, settings)
window.show()


def wait_for(predicate, description, timeout=15):
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        QTest.qWait(30)
        if predicate():
            return
    raise AssertionError('Timed out: ' + description)


def js(source):
    result = []
    window.page.runJavaScript(source, lambda value: result.append(value))
    wait_for(lambda: bool(result), 'JavaScript callback', 5)
    return result[0]


def mouse_move(target, point):
    # Qt 5's offscreen QTest.mouseMove does not retain the pressed-button state.
    event = QMouseEvent(QEvent.Type.MouseMove, QPointF(point), Qt.MouseButton.NoButton,
                        Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QCoreApplication.sendEvent(target, event)
    QTest.qWait(100)


def ready():
    return js('!!window.reader')


def open_and_wait(path):
    old = window.web.url().toString()
    window.open_document(path)
    wait_for(lambda: window.web.url().toString() != old and ready(), 'document load')


try:
    wait_for(ready, 'initial reader load')
    wait_for(lambda: not window.document_view.viewport.cover.isVisible() and window.web.size() == window.document_view.viewport.size(), 'initial resize settling')
    print('Runtime:', API, 'Style:', app.style().objectName(), flush=True)
    assert 'Reading test' in js('document.body.innerText')
    assert js('document.querySelector("article h1").textContent') == 'Reading test 💡'
    assert window.tree.topLevelItem(0).text(0) == 'Reading test 💡'
    assert js('document.querySelector("article code").textContent') == ':warning:'
    assert 'End of first document. ⚠️ :warning:' in js('document.body.innerText')
    assert 'Reader metadata' not in js('document.querySelector("article").textContent')
    assert window.tree.topLevelItemCount() == 1
    assert js('getComputedStyle(document.querySelector("article")).backgroundColor') == 'rgb(255, 255, 255)'
    print('PASS: document load and GitHub light theme', flush=True)

    # Send real Qt mouse events through Chromium, not synthetic DOM dragging.
    target = window.web.focusProxy()
    QTest.mouseMove(target, QPoint(450, 470))
    QTest.mousePress(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(450, 470))
    mouse_move(target, QPoint(450, 240))
    QTest.mouseRelease(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(450, 240))
    wait_for(lambda: js('scrollY') > 100, 'hand pan')
    assert js('window.getSelection().toString()') == ''
    print('PASS: hand drag scrolls without selecting', flush=True)

    window.set_mode('select')
    js('scrollTo(0,0)')
    QTest.qWait(100)
    coords = js('JSON.stringify((() => {const r=document.querySelectorAll("p")[2].getBoundingClientRect();return {x:r.x+3,y:r.y+12};})())')
    coords = json.loads(coords)
    start = QPoint(round(coords['x']), round(coords['y']))
    end = QPoint(start.x() + 230, start.y())
    QTest.mousePress(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    mouse_move(target, end)
    QTest.mouseRelease(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    wait_for(lambda: bool(js('getSelection().toString()')), 'text selection')
    window.copy_action.trigger()
    wait_for(lambda: bool(app.clipboard().text()), 'clipboard copy')
    assert 'Paragraph' in app.clipboard().text()
    print('PASS: real mouse selection and clipboard copy', flush=True)

    # Space temporarily switches the text cursor to a hand.
    QTest.keyPress(target, Qt.Key.Key_Space)
    wait_for(lambda: js('document.body.classList.contains("hand-mode")'), 'temporary hand mode')
    QTest.keyRelease(target, Qt.Key.Key_Space)
    wait_for(lambda: js('document.body.classList.contains("select-mode")'), 'restored selection mode')
    window.show_find()
    window.search_input.setText('Paragraph')
    wait_for(lambda: '90' in window.search_count.text(), 'search results')
    window.hide_find()
    window.set_zoom(1.25)
    assert window.web.zoomFactor() == 1.25
    window.set_zoom(1)
    # Case-sensitive search and Okular-style close button placement.
    window.show_find()
    window.search_input.setText('paragraph')
    wait_for(lambda: window.search_count.text().strip().endswith('/ 90'), 'case-insensitive search')
    window.case_button.setChecked(True)
    wait_for(lambda: window.search_count.text().strip().endswith('/ 0'), 'case-sensitive zero matches')
    window.search_input.setText('Paragraph')
    wait_for(lambda: window.search_count.text().strip().endswith('/ 90'), 'case-sensitive exact matches')
    window.case_button.setChecked(False)
    assert window.search_bar.widgetForAction(window.search_bar.actions()[0]) is window.close_search_button
    window.hide_find()
    window.zoom_in_action.trigger()
    assert window.zoom_box.currentText() == '125%'
    assert window.zoom_box.itemText(window.zoom_box.currentIndex()) == '125%'
    window.zoom_out_action.trigger()
    assert window.zoom_box.currentText() == '100%'
    wheel = QWheelEvent(QPointF(100, 100), QPointF(100, 100), QPoint(), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.ControlModifier,
                        Qt.ScrollPhase.NoScrollPhase, False)
    QCoreApplication.sendEvent(target, wheel)
    assert window.zoom_box.currentText() == '125%'
    assert abs(window.web.zoomFactor() - 1.25) < .001
    window.set_zoom(1)
    assert window.findChild(QStatusBar) is None
    info = window.file_information()
    assert info['Path'] == str(first) and str(first.stat().st_size) in info['Size'].replace(',', '')
    assert int(info['Words'].replace(',', '')) > 90
    dialogs_seen = []
    labels_seen = {}
    def close_information():
        dialog = app.activeModalWidget()
        if dialog:
            dialogs_seen.append(dialog.windowTitle())
            labels_seen.update((label.text(), label.textFormat()) for label in dialog.findChildren(QLabel))
            dialog.reject()
    QTimer.singleShot(100, close_information)
    window.information_action.trigger()
    assert dialogs_seen == ['Document Information']
    for metadata_value in ('<b>Reader metadata</b>', 'Ada Lovelace', 'kde, notes'):
        assert labels_seen[metadata_value] == Qt.TextFormat.PlainText
    print('PASS: case-sensitive search, zoom buttons/Ctrl+wheel, YAML metadata in information dialog, no status row', flush=True)

    window.set_mode('hand')
    assert js('getComputedStyle(document.querySelector("a")).cursor') == 'pointer'
    js('scrollTo(0,0)')
    QTest.qWait(100)
    coords = json.loads(js('JSON.stringify((() => {const r=document.querySelector("article p a").getBoundingClientRect();return {x:r.x+8,y:r.y+8};})())'))
    link_point = QPoint(round(coords['x']), round(coords['y']))
    QTest.mousePress(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, link_point)
    mouse_move(target, link_point - QPoint(0, 100))
    QTest.mouseRelease(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, link_point - QPoint(0, 100))
    QTest.qWait(100)
    assert window.current_path == first, 'Dragging a link must not follow it'
    js('scrollTo(0,0)')
    QTest.qWait(100)
    old = window.web.url().toString()
    QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, link_point)
    wait_for(lambda: window.current_path == second and ready() and window.web.url().toString() != old, 'relative Markdown link')
    assert 'Second document' in js('document.body.innerText')
    assert 'Title' not in window.file_information()
    window.navigate(-1)
    wait_for(lambda: window.current_path == first and ready() and 'Reading test' in js('document.body.innerText'), 'history back')
    js('window.reader.goTo("bottom")')
    assert js('scrollY') > 1000
    print('PASS: relative links, heading anchors, and history', flush=True)

    js('scrollTo(0,420)')
    QTest.qWait(50)
    old = window.web.url().toString()
    # Atomic replacement mimics common editor save behaviour.
    replacement = root / 'replacement.tmp'
    replacement.write_text(first.read_text() + '\n\nUPDATED CONTENT\n')
    replacement.replace(first)
    wait_for(lambda: window.web.url().toString() != old and ready() and 'UPDATED CONTENT' in js('document.body.innerText'), 'file watcher atomic-save reload')
    wait_for(lambda: abs(js('scrollY') - 420) < 3, 'restored scroll')
    print('PASS: automatic reload on atomic save preserves position', flush=True)

    old = window.web.url().toString()
    history = window.history.copy(), window.history_index
    window.watcher.removePaths(window.watcher.files() + window.watcher.directories())
    first.write_text(first.read_text() + '\n\nMANUAL REFRESH CONTENT\n')
    assert 'MANUAL REFRESH CONTENT' not in js('document.body.innerText')
    window.activateWindow()
    window.web.setFocus()
    wait_for(lambda: window.web.focusProxy().hasFocus(), 'focus returns to the reader')
    QTest.keyClick(window.web.focusProxy(), Qt.Key.Key_F5)
    wait_for(lambda: window.web.url().toString() != old and ready()
             and 'MANUAL REFRESH CONTENT' in js('document.body.innerText'), 'F5 reload from disk')
    wait_for(lambda: abs(js('scrollY') - 420) < 3, 'restored scroll after F5')
    assert (window.history, window.history_index) == history
    print('PASS: F5 rereads the file and preserves scroll position and history', flush=True)

    old = window.web.url().toString()
    window.set_theme('dark')
    wait_for(lambda: window.web.url().toString() != old and ready() and js('document.documentElement.dataset.theme') == 'dark', 'dark theme')
    assert js('getComputedStyle(document.querySelector("article")).backgroundColor') == 'rgb(13, 17, 23)'
    window.grab().save('/tmp/viewer-beta-dark.png')
    window.set_theme('light')
    wait_for(lambda: ready() and js('document.documentElement.dataset.theme') == 'light', 'light theme')
    print('PASS: light and dark document themes', flush=True)

    # Qt owns the scrollbars; all document scrolling stays in sync in both directions.
    bars = window.document_view
    wait_for(lambda: bool(bars._metrics), 'native scrollbar bridge')
    bars.vertical.setValue(310)
    wait_for(lambda: abs(js('scrollY') - 310) < 2, 'native scrollbar scrolling')
    js('scrollTo(0,510)')
    wait_for(lambda: abs(bars.vertical.value() - 510) < 2, 'browser-to-native scrollbar sync')
    assert window.open_action not in window.reading_toolbar.actions()
    actions = window.reading_toolbar.actions()
    assert actions.index(window.zoom_in_action) < actions.index(window.zoom_out_action)
    print('PASS: native scrollbars synchronise with document; compact toolbar layout', flush=True)

    # A burst of thumb movement must coalesce and never accept stale feedback.
    deliveries = []
    bars.bridge.scroll_requested.connect(lambda x, y, serial: deliveries.append((x, y, serial)))
    bars.vertical.setSliderDown(True)
    for i in range(200):
        bars.vertical.setValue(round(bars.vertical.maximum() * i / 199))
    final_target = bars.vertical.value()
    stale = dict(bars._metrics, y=0, scrollSerial=0)
    bars.update_metrics(stale)
    assert bars.vertical.value() == final_target, 'Stale browser feedback moved the thumb'
    assert not deliveries, 'The input burst should not enqueue hundreds of browser commands'
    started = time.monotonic()
    bars.vertical.setSliderDown(False)
    wait_for(lambda: abs(js('scrollY') - final_target) < 2, 'final fast-scroll position')
    assert len(deliveries) == 1, len(deliveries)
    assert bars.sent_serial == bars.scroll_serial
    print(f'PASS: 200 thumb updates coalesced to one delivery; final position in {(time.monotonic()-started)*1000:.0f} ms', flush=True)
    js('scrollTo(0,0)')
    wait_for(lambda: bars.vertical.value() == 0, 'scrollbar after scrub')

    # Rapid resizes keep the last rendered frame and commit once after a 200 ms pause.
    commits = []
    viewport = bars.viewport
    wait_for(lambda: not viewport.cover.isVisible(), 'viewport settling before resize')
    viewport.resize_committed.connect(lambda: commits.append(True))
    original_size = window.web.size()
    original_serial = viewport.serial
    cached_pixel = window.web.grab().toImage().pixelColor(100, 20)
    generation = window.generation
    page_width = js('document.querySelector("article").getBoundingClientRect().width')
    for width in (1140, 1180, 1260):
        window.resize(width, window.height())
        QTest.qWait(30)
    assert viewport.timer.isActive(), 'Viewport must wait for resizing to stop'
    viewport.frame_ready(original_serial)
    assert viewport.timer.isActive(), 'A stale resize acknowledgement bypassed the delay'
    assert viewport.grab().toImage().pixelColor(100, 20) == cached_pixel
    assert viewport.grab().toImage().pixelColor(viewport.width()-2, 20).name() == '#61768c'
    assert window.web.size() == original_size, 'Chromium must wait until resizing pauses'
    wait_for(lambda: not viewport.timer.isActive() and not viewport.cover.isVisible() and window.web.size() == viewport.size(), 'debounced resize completion')
    assert len(commits) == 1, commits
    assert window.generation == generation, 'Resizing must not rerender Markdown'
    assert js('document.querySelector("article").getBoundingClientRect().width') == page_width == 1100
    window.resize(850, window.height())
    wait_for(lambda: bars.horizontal.isVisible() and not viewport.cover.isVisible(), 'horizontal scroll on narrow window')
    assert js('document.querySelector("article").getBoundingClientRect().width') == 1100
    window.resize(1220, window.height())
    wait_for(lambda: not bars.horizontal.isVisible() and not viewport.cover.isVisible(), 'return to wide viewport')
    print('PASS: 200 ms buffered resize, fixed page width, and native horizontal scrolling', flush=True)

    # Exercise browser sanitisation and loading beyond setHtml's 2 MB limit.
    large = root / 'large.md'
    large.write_text('# Large document\n\n' + ('A long local document. ' * 105000)
                     + '\n\n<img src="missing.png" onerror="window.documentCompromised=true">'
                     + '\n\n<script>window.documentCompromised=true</script>\n\n## Last heading\nEnd marker.')
    open_and_wait(large)
    assert js('document.querySelector("article").innerText.endsWith("End marker.")')
    assert not js('!!window.documentCompromised')
    print('PASS: >2 MB document and blocked document scripts', flush=True)

    open_and_wait(Path(__file__).resolve().parents[1] / 'examples' / 'WELCOME.md')
    window.set_zoom(1)
    window.set_mode('hand')
    js('scrollTo(0,0)')
    window.outline.show()
    wait_for(lambda: not viewport.cover.isVisible(), 'preview viewport settling')
    window.grab().save('/tmp/viewer-v04-light.png')
    # Drive the same printing code as File → Print using a PDF output printer.
    # No dialog is accepted and no physical printer receives a job in this check.
    output = root / 'printed-welcome.pdf'
    printer = window.new_printer()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(output))
    window.start_print(printer)
    wait_for(lambda: window.printer is None and output.is_file(), 'PDF print job', 30)
    assert output.stat().st_size > 1000
    import subprocess
    pdf_info = subprocess.check_output(['pdfinfo', str(output)], text=True)
    assert 'A4' in pdf_info
    # Qt WebEngine's native print API rasterises pages, including PDF printers.
    image_info = subprocess.check_output(['pdfimages', '-list', str(output)], text=True)
    assert 'image' in image_info
    print('PASS: File → Print pipeline produces a complete PDF:', output, flush=True)

    exported = root / 'selectable-welcome.pdf'
    dialogs_seen = []

    def choose_pdf_destination():
        dialog = app.activeModalWidget()
        if isinstance(dialog, QFileDialog):
            dialogs_seen.append(dialog.windowTitle())
            dialog.setDirectory(str(exported.parent))
            dialog.findChild(QLineEdit, 'fileNameEdit').setText(exported.stem)
            dialog.accept()
        elif dialog:
            dialog.reject()

    QTimer.singleShot(100, choose_pdf_destination)
    window.export_pdf_action.trigger()
    assert dialogs_seen == ['Export as PDF']
    wait_for(lambda: not window.exporting_pdf and exported.is_file(), 'direct PDF export', 30)
    text = subprocess.check_output(['pdftotext', str(exported), '-'], text=True)
    assert 'A quieter place to read Markdown' in text
    assert 'GitHub-style Note, Tip, Important, Warning, and Caution' in text
    assert 'A4' in subprocess.check_output(['pdfinfo', str(exported)], text=True)
    assert window.print_action.isEnabled() and window.export_pdf_action.isEnabled()

    window.set_zoom(.12)
    zoomed_export = root / 'selectable-welcome-low-zoom.pdf'
    window.start_pdf_export(zoomed_export)
    wait_for(lambda: not window.exporting_pdf and zoomed_export.is_file(), 'export at 12% zoom', 30)
    assert subprocess.check_output(['pdftotext', str(zoomed_export), '-'], text=True) == text
    window.set_zoom(1)
    print('PASS: File → Export as PDF produces A4 pages with selectable text at 100% and 12% zoom', flush=True)

    csv_path = root / 'records.csv'
    csv_path.write_text('Project,Status\nViewer,Ready for review\nDesktop,In progress\n')
    open_and_wait(second)
    js('document.querySelector(\'article a[href="records.csv"]\').click()')
    wait_for(lambda: window.current_path == csv_path and ready()
             and js('!!document.querySelector(".reader-data-table")'), 'CSV preview from Markdown link')
    assert window.file_information()['Rows'] == '2'
    assert js('document.querySelector(".reader-data-count").textContent') == '2 of 2 rows'
    window.activateWindow()
    window.web.setFocus()
    js('document.getElementById("reader-data-query").focus()')
    wait_for(lambda: js('document.activeElement.id') == 'reader-data-query', 'filter input focus')
    QTest.keyClicks(window.web.focusProxy(), 'READY FOR')
    wait_for(lambda: js('document.querySelector(".reader-data-count").textContent') == '1 of 2 rows',
             'case-insensitive filter with a space')
    assert 'Ready for review' in js('document.querySelector(".reader-data-table").innerText')
    assert 'In progress' not in js('document.querySelector(".reader-data-table").innerText')
    QTest.keyClick(window.web.focusProxy(), Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClick(window.web.focusProxy(), Qt.Key.Key_Backspace)
    wait_for(lambda: js('document.querySelector(".reader-data-count").textContent') == '2 of 2 rows',
             'cleared filter')
    tsv_path = root / 'records.tsv'
    tsv_path.write_text('Project\tStatus\nViewer\tReady\n')
    open_and_wait(tsv_path)
    assert js('document.querySelector(".reader-data-table td:nth-child(2)").textContent') == 'Ready'
    print('PASS: CSV and TSV previews, Markdown links, and keyboard row filtering', flush=True)
    print('ALL QT CHECKS PASSED', flush=True)
finally:
    window.close()
    wait_for(lambda: not window.isVisible(), "window close")
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
