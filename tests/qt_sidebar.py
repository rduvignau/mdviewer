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
from mdviewer.qt import (QApplication, QCoreApplication, QEvent, QSettings, QTimer, Qt, QPoint, QSlider,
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
settings = QSettings(str(root / 'settings.ini'), QSettings.Format.IniFormat)
window = ViewerWindow(fixture, settings)
window.resize(1800, 900)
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


def settled():
    return not viewport.timer.isActive() and not viewport.cover.isVisible() and window.web.size()==viewport.size()


def drag_widths(widths):
    origin=window.web.mapTo(window,QPoint())
    size=window.web.size()
    zoom=window.zoom
    generation=window.generation
    for width in widths:
        window.resizeDocks([window.outline],[width],Qt.Orientation.Horizontal)
        QTest.qWait(30)
        assert window.web.mapTo(window,QPoint())==origin, 'Sidebar movement displaced the document before the delayed refresh'
        assert window.web.size()==size, 'Browser resized during drag'
        assert window.zoom==zoom, 'Fit zoom changed during drag'
    assert viewport.timer.isActive()
    wait_for(settled,'sidebar settled')
    assert window.web.pos()==QPoint(), 'Browser was not aligned after final refresh'
    assert window.generation==generation, 'Divider movement rerendered the document source'


def close_window():
    global window
    if window is None:
        return
    window.close()
    wait_for(lambda: not window.isVisible(), 'window close')
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
    delete(window)
    window = None
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def restart_window(settings_path=None):
    global window, viewport
    settings_path = settings_path or window.settings.fileName()
    close_window()
    reopened_settings = QSettings(settings_path, QSettings.Format.IniFormat)
    window = ViewerWindow(fixture, reopened_settings)
    viewport = window.document_view.viewport
    window.show()
    wait_for(lambda: js('!!window.reader') and settled(), 'reopened reader ready')


try:
    wait_for(lambda:js('!!window.reader'),'reader ready')
    viewport=window.document_view.viewport
    wait_for(settled,'initial settling')
    window.contents_action.trigger()
    wait_for(lambda:not window.layout_cover.isVisible() and settled(),'contents open')
    window.resizeDocks([window.outline],[240],Qt.Orientation.Horizontal)
    wait_for(settled,'sidebar ready')
    js('scrollTo(0,300)')
    drag_widths([280,330,390,450])
    assert abs(js('scrollY')-300)<2
    drag_widths([420,370,320,260])
    print('PASS: widening/narrowing Contents keeps the live document fixed until the delayed refresh; reading position retained',flush=True)

    # Resume dragging while the previous refresh is still covered. The same
    # frame must stay pinned until both layout passes finish.
    captures=[]
    def capture():
        captures.append((viewport.cover.frame.cacheKey(), viewport.layout_origin()+viewport.cover.frame_offset))
    viewport.resize_committed.connect(capture)
    origin=window.web.mapTo(window,QPoint())
    window.resizeDocks([window.outline],[400],Qt.Orientation.Horizontal)
    wait_for(lambda:viewport.cover.isVisible(),'resize cover')
    window.resizeDocks([window.outline],[520],Qt.Orientation.Horizontal)
    QTest.qWait(30)
    assert viewport.cover.isVisible()
    assert viewport.layout_origin()+viewport.cover.frame_offset==origin
    wait_for(settled,'resumed drag settled')
    assert len(captures)>=2 and len({key for key,point in captures})==1, captures
    assert all(point==origin for key,point in captures)
    viewport.resize_committed.disconnect(capture)
    print('PASS: dragging again during refresh preserves one anchored frame across follow-up passes',flush=True)

    for mode in ['fit-width','auto-fit']:
        window.set_zoom_mode(mode)
        QTest.qWait(100);wait_for(settled,'fit mode settling')
        drag_widths([480,430,380,330])
        expected=viewport.width()/1112
        if mode=='auto-fit':expected=min(1.,expected)
        wait_for(lambda:abs(window.zoom-expected)<.002,'final fit zoom')
    window.set_zoom(1)
    window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,window.outline)
    wait_for(settled,'right dock settling')
    drag_widths([370,420,470,510])
    drag_widths([460,410,360,300])
    print('PASS: Fit Width/Auto Fit settle once; divider resizing also works with Contents docked on the right',flush=True)

    window.resize(1150,window.height())
    wait_for(settled,'narrow main window')
    assert window.document_view.horizontal.isVisible()
    drag_widths([350,400,450,500])
    window.resizeDocks([window.outline],[240],Qt.Orientation.Horizontal)
    window.resize(1800,window.height())
    wait_for(lambda:settled() and not window.document_view.horizontal.isVisible(),'wide main window')
    window.grab().save('/tmp/viewer-v081-sidebar.png')
    print('PASS: native horizontal scrollbar transitions and ordinary window resizing remain stable',flush=True)

    window.resize(760, 560)
    window.resizeDocks([window.outline], [310], Qt.Orientation.Horizontal)
    wait_for(settled, 'final dock size before restart')
    saved_width = window.outline.width()
    restart_window()
    assert window.dockWidgetArea(window.outline) == Qt.DockWidgetArea.RightDockWidgetArea
    assert window.outline.isVisible() and window.contents_action.isChecked()
    assert window.outline.width() == saved_width

    window.contents_action.trigger()
    wait_for(lambda: not window.outline.isVisible() and settled(), 'contents hidden')
    restart_window()
    assert window.dockWidgetArea(window.outline) == Qt.DockWidgetArea.RightDockWidgetArea
    assert not window.outline.isVisible() and not window.contents_action.isChecked()
    window.contents_action.trigger()
    wait_for(lambda: window.outline.isVisible() and settled(), 'contents shown after restart')
    assert window.outline.width() == saved_width
    print('PASS: Contents restores its width and right dock position even when saved hidden', flush=True)

    window.outline.setFloating(True)
    window.outline.resize(320, 400)
    window.search_bar.show()
    floating_size = window.outline.size()
    restart_window()
    assert window.outline.isVisible() and window.outline.isFloating()
    assert window.outline.size() == floating_size
    assert window.search_bar.isHidden()
    print('PASS: floating Contents restores its size and the Find bar starts closed', flush=True)

    legacy_settings = QSettings(str(root / 'legacy.ini'), QSettings.Format.IniFormat)
    legacy_settings.setValue('outline', True)
    legacy_settings.sync()
    restart_window(legacy_settings.fileName())
    assert window.dockWidgetArea(window.outline) == Qt.DockWidgetArea.LeftDockWidgetArea
    assert window.outline.isVisible() and window.contents_action.isChecked()
    print('PASS: older settings restore their Contents visibility', flush=True)
finally:
    close_window()
