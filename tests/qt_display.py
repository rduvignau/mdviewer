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
    wait_for(lambda: not window.document_view.viewport.cover.isVisible() and
             window.web.size() == window.document_view.viewport.size(), 'viewport ready')
    assert js('document.querySelector("article").getBoundingClientRect().width') == 1100
    widths = json.loads(js('JSON.stringify(Array.from(document.querySelectorAll("th")).map(x=>x.getBoundingClientRect().width))'))
    assert widths[0] >= 40 and widths[1] >= 40
    assert widths[2] >= 140 and widths[3] >= 140 and widths[4] >= 220, widths
    assert js('document.querySelector("table").scrollWidth > document.querySelector("table").clientWidth')
    assert js('getComputedStyle(document.querySelector("th")).overflowWrap') == 'normal'
    assert js('(() => {const r=document.createRange(); r.selectNodeContents(document.querySelector("th")); return r.getClientRects().length;})()') == 1
    assert js('(() => {const r=document.createRange(); r.selectNodeContents(document.querySelectorAll("tbody td")[1]); return r.getClientRects().length;})()') == 1
    print('PASS: readable reviewer table, intact Done/R01, horizontal overflow; widths:', widths, flush=True)

    assert window.heading_links is False
    window.apply_reader_options(1100, True, persist=False)
    anchors = json.loads(js('JSON.stringify(Array.from(document.querySelectorAll(".reader-heading-anchor")).map(a=>a.getAttribute("href")))'))
    assert anchors == ['#reviewer-feedback', '#introduction', '#introduction-1']
    heading = json.loads(js('JSON.stringify((()=>{const r=document.querySelector("h1").getBoundingClientRect();return {x:r.x+70,y:r.y+12};})())'))
    target = window.web.focusProxy()
    QTest.mouseMove(target, QPoint(round(heading['x']), round(heading['y'])))
    wait_for(lambda: js('getComputedStyle(document.querySelector(".reader-heading-anchor")).opacity') == '1', 'heading hover icon')
    assert js('getComputedStyle(document.querySelector(".reader-heading-anchor")).cursor') == 'pointer'
    print('PASS: heading hover links and unique duplicate-heading fragments', flush=True)

    # The copied URL must refer to the real Markdown file, not its temporary HTML.
    icon = json.loads(js('JSON.stringify((()=>{const r=document.querySelector(".reader-heading-anchor").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})())'))
    errors = []
    def copy_heading_link():
        menu = app.activePopupWidget()
        try:
            assert menu is not None, 'Heading context menu did not open'
            action = next(a for a in menu.actions() if a.text() == 'Copy link to this heading')
            action.trigger()
        except Exception as error:
            errors.append(error)
        finally:
            if menu:
                menu.close()
    QTimer.singleShot(150, copy_heading_link)
    QTest.mouseClick(target, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier,
                     QPoint(round(icon['x']), round(icon['y'])))
    QTest.qWait(200)
    if errors:
        raise errors[0]
    assert app.clipboard().text() == fixture.as_uri() + '#reviewer-feedback', app.clipboard().text()
    print('PASS: heading context menu copies the source file-and-section URL', flush=True)

    generation = window.generation
    def cancel_preview(dialog):
        slider = dialog.findChild(QSlider, 'pageWidthSlider')
        links = dialog.findChild(QCheckBox, 'headingLinksToggle')
        slider.setValue(1420)
        links.setChecked(False)
        wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1420, 'width preview')
        assert js('getComputedStyle(document.querySelector(".reader-heading-anchor")).display') == 'none'
        assert window.web.zoomFactor() == 1
        assert window.generation == generation
        dialog.reject()
    configure(cancel_preview)
    wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1100, 'cancelled width')
    assert window.heading_links is True
    assert settings.value('pageWidth', 1100, type=int) == 1100
    print('PASS: live width/heading preview without reload; Cancel restores settings', flush=True)

    def apply_then_cancel(dialog):
        slider = dialog.findChild(QSlider, 'pageWidthSlider')
        links = dialog.findChild(QCheckBox, 'headingLinksToggle')
        slider.setValue(1280)
        links.setChecked(False)
        buttons = dialog.findChild(QDialogButtonBox)
        buttons.button(QDialogButtonBox.StandardButton.Apply).click()
        assert settings.value('pageWidth', type=int) == 1280
        slider.setValue(1600)
        links.setChecked(True)
        wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1600, 'second width preview')
        dialog.reject()
    configure(apply_then_cancel)
    wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1280, 'last applied width')
    assert window.heading_links is False and settings.value('headingLinks', type=bool) is False
    old_url = window.web.url().toString()
    window.reload_document()
    wait_for(lambda: window.web.url().toString() != old_url and js('!!window.reader'), 'document reload')
    assert js('document.querySelector("article").getBoundingClientRect().width') == 1280
    assert js('getComputedStyle(document.querySelector(".reader-heading-anchor")).display') == 'none'
    print('PASS: Apply persists; Cancel retains last Apply; saved options survive reload', flush=True)

    def restore_defaults(dialog):
        buttons = dialog.findChild(QDialogButtonBox)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).click()
        dialog.accept()
    configure(restore_defaults)
    assert window.page_width == 1100 and window.heading_links is False

    errors = []
    def check_about():
        dialog = app.activeModalWidget()
        try:
            text = dialog.findChild(QTextBrowser).toPlainText()
            for phrase in ['OpenAI Codex', 'Okular', 'GitHub', 'MIT License']:
                assert phrase in text
            button = next(b for b in dialog.findChild(QDialogButtonBox).buttons() if b.text() == 'License')
            def check_license():
                license_dialog = app.activeModalWidget()
                try:
                    assert 'Permission is hereby granted' in license_dialog.findChild(QTextBrowser).toPlainText()
                except Exception as error:
                    errors.append(error)
                finally:
                    license_dialog.reject()
            QTimer.singleShot(100, check_license)
            button.click()
        except Exception as error:
            errors.append(error)
        finally:
            dialog.reject()
    QTimer.singleShot(100, check_about)
    window.about_action.trigger()
    if errors:
        raise errors[0]
    print('PASS: Restore Defaults, About credits, and complete MIT license dialog', flush=True)

    window.apply_reader_options(1280, True, persist=False)
    wait_for(lambda: js('document.querySelector("article").getBoundingClientRect().width') == 1280, 'preview width')
    wait_for(lambda: not window.document_view.viewport.cover.isVisible(), 'preview settling')
    QTest.qWait(200)
    window.grab().save('/tmp/viewer-v04-review-table.png')
    print('ALL DISPLAY CHECKS PASSED', flush=True)
finally:
    window.close()
    wait_for(lambda: not window.isVisible(), 'close')
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
