"""Qt desktop shell for the local Markdown reader."""
import argparse
import json
from datetime import datetime
from pathlib import Path
import sys

from .qt import (
    QObject, QRunnable, QThreadPool, Signal, Slot, Qt, QUrl, QSettings, QByteArray,
    QFileSystemWatcher, QTimer, QTemporaryDir, QSize, QFileDevice, QSaveFile,
    QAction, QActionGroup, QDesktopServices, QIcon, QKeySequence, QColor,
    QPixmap, QApplication, QMainWindow, QToolBar,
    QFileDialog, QMessageBox, QDockWidget, QTreeWidget, QTreeWidgetItem, QWidget,
    QLineEdit, QLabel, QToolButton, QComboBox, QMenu, QSizePolicy,
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
    QWebEngineUrlRequestInterceptor, QWebEngineView, QPrinter, QPrintDialog,
    QDialog, QMarginsF, QPageLayout, QPageSize, API, QT_VERSION, delete,
    QFormLayout, QDialogButtonBox, QSignalBlocker, QSlider, QSpinBox,
    QCheckBox, QVBoxLayout, QHBoxLayout, QTextBrowser, QEvent,
)
from .viewport import DocumentView, ResizeCover, CANVAS_COLOR

from . import __version__
ZOOM_PRESETS = (.12, .25, .33, .50, .66, .75, 1., 1.25, 1.5, 2., 4.)

from .renderer import (ASSETS, can_view_path, render_document,
                       DEFAULT_PAGE_WIDTH, MIN_PAGE_WIDTH, MAX_PAGE_WIDTH)


class LocalOnlyRequests(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        if info.requestUrl().scheme() not in {"file", "data", "qrc", "about"}:
            info.block(True)


class ReaderPage(QWebEnginePage):
    file_clicked = Signal(object, str)

    def acceptNavigationRequest(self, url, kind, is_main_frame):
        if kind == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if can_view_path(path):
                    self.file_clicked.emit(path, url.fragment())
                elif path.is_file():
                    QDesktopServices.openUrl(url)
            elif url.scheme() in {"http", "https", "mailto"}:
                QDesktopServices.openUrl(url)
            return False
        return True


class RenderSignals(QObject):
    done = Signal(int, object)


class RenderTask(QRunnable):
    def __init__(self, generation, path, theme, page_width, heading_links, copy_code, table_scroll):
        super().__init__()
        self.generation, self.path, self.theme = generation, path, theme
        self.page_width, self.heading_links = page_width, heading_links
        self.copy_code, self.table_scroll = copy_code, table_scroll
        self.signals = RenderSignals()

    def run(self):
        try:
            source = self.path.read_text(encoding="utf-8-sig")
            doc = render_document(source, self.path, self.theme,
                                  page_width=self.page_width, heading_links=self.heading_links,
                                  copy_code=self.copy_code, table_scroll=self.table_scroll)
            result = {"document": doc}
        except Exception as error:
            result = {"error": str(error)}
        self.signals.done.emit(self.generation, result)


class ViewerWindow(QMainWindow):
    def __init__(self, initial_path=None, settings=None):
        super().__init__()
        # Keep the original settings identity when changing the displayed app name.
        self.settings = settings if settings is not None else QSettings("LocalMarkdownViewer", "Markdown Viewer")
        self.current_path = None
        self.generation = 0
        self.pending = None
        self.rendered_url = ""
        self.configured_url = ""
        self.history = []
        self.history_index = -1
        self.temp = QTemporaryDir()
        self.mode = self.settings.value("mode", "hand")
        if self.mode not in {"hand", "select"}:
            self.mode = "hand"
        self.theme = self.settings.value("theme", "system")
        if self.theme not in {"system", "light", "dark"}:
            self.theme = "system"
        self.zoom = float(self.settings.value("zoom", 1.0))
        self.zoom = max(.12, min(4., self.zoom))
        self.zoom_mode = self.settings.value("zoomMode", "custom")
        if self.zoom_mode not in {"custom", "fit-width", "auto-fit"}:
            self.zoom_mode = "custom"
        try:
            self.positions = json.loads(self.settings.value("positions", "{}"))
        except (ValueError, TypeError):
            self.positions = {}
        self.recent_paths = self.settings.value("recent", [], type=list)
        self.last_signature = None
        try:
            self.page_width = max(MIN_PAGE_WIDTH, min(MAX_PAGE_WIDTH,
                self.settings.value("pageWidth", DEFAULT_PAGE_WIDTH, type=int)))
        except (ValueError, TypeError):
            self.page_width = DEFAULT_PAGE_WIDTH
        # Move the old factory defaults to v0.5 once, preserving custom widths.
        if self.settings.value("displayDefaultsVersion", 0, type=int) < 5:
            if self.page_width == 980:
                self.page_width = DEFAULT_PAGE_WIDTH
            self.settings.setValue("pageWidth", self.page_width)
            self.settings.setValue("headingLinks", False)
            self.settings.setValue("displayDefaultsVersion", 5)
        self.heading_links = self.settings.value("headingLinks", False, type=bool)
        self.copy_code = self.settings.value("copyCode", True, type=bool)
        self.table_scroll = self.settings.value("tableScroll", True, type=bool)
        self.effective_page_width = self.page_width
        self.heading_anchors = set()
        self.setWindowTitle(f"Md Viewer {__version__}")
        self.setWindowIcon(QIcon(str(ASSETS / "app.svg")))
        self.resize(1220, 850)
        self.setAcceptDrops(True)

        self.profile = QWebEngineProfile(self)
        self.interceptor = LocalOnlyRequests(self.profile)
        self.profile.setUrlRequestInterceptor(self.interceptor)
        self.page = ReaderPage(self.profile, self)
        self.page.file_clicked.connect(lambda path, anchor: self.open_document(path, anchor=anchor))
        self.web = QWebEngineView(self)
        self.web.setPage(self.page)
        self.web.setAcceptDrops(False)
        self.web.setZoomFactor(max(.25, self.zoom))
        self.web.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.web.customContextMenuRequested.connect(self.context_menu)
        self.web.loadFinished.connect(self.loaded)
        self.page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        self.page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        self.page.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, False)
        self.page.settings().setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        self.page.settings().setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, False)
        self.document_view = DocumentView(self.web, self)
        self.setCentralWidget(self.document_view)
        self.printer = None
        self.exporting_pdf = False
        self.layout_cover = ResizeCover(self)
        self.document_view.viewport.settled.connect(self.finish_layout_change)
        self.document_view.viewport.before_commit.connect(lambda: self.refresh_fit(force=True))
        self.document_view.bridge.metrics_changed.connect(self.fit_metrics)
        self.document_view.bridge.reader_ready.connect(self.reader_ready)
        self.make_actions()
        self.make_toolbar()
        self.make_outline()
        self.make_search()
        self.make_menus()
        self.word_count = 0
        self.document_info = {}
        self.document_view.zoom_requested.connect(self.step_zoom)
        self.watcher = QFileSystemWatcher(self)
        self.reload_timer = QTimer(self)
        self.reload_timer.setSingleShot(True)
        self.reload_timer.setInterval(250)
        self.reload_timer.timeout.connect(self.check_reload)
        self.watcher.fileChanged.connect(lambda _: self.reload_timer.start())
        self.watcher.directoryChanged.connect(lambda _: self.reload_timer.start())
        self.position_timer = QTimer(self)
        self.position_timer.setInterval(1500)
        self.position_timer.timeout.connect(self.remember_position)
        self.position_timer.start()
        hints = QApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(self.system_theme_changed)
        else:
            QApplication.instance().paletteChanged.connect(self.system_theme_changed)
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
        layout = self.settings.value("windowState")
        if isinstance(layout, QByteArray) and self.restoreState(layout):
            self.search_bar.hide()
        else:
            self.outline.setVisible(self.settings.value("outline", False, type=bool))
        self.update_history_actions()
        if initial_path:
            self.open_document(initial_path)
        else:
            self.open_document(Path(__file__).parent.parent / "WELCOME.md", add_recent=False)

    def icon(self, name, path):
        icon = QIcon.fromTheme(name)
        if not icon.isNull():
            return icon
        color = self.palette().windowText().color().name()
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'
        pixmap = QPixmap(24, 24)
        pixmap.loadFromData(svg.encode(), "SVG")
        return QIcon(pixmap)

    def action(self, text, slot, shortcut=None, icon=None, checkable=False):
        action = QAction(text, self)
        if shortcut:
            if isinstance(shortcut, list):
                action.setShortcuts([QKeySequence(s) for s in shortcut])
            else:
                action.setShortcut(QKeySequence(shortcut))
        if icon:
            action.setIcon(icon)
        action.setCheckable(checkable)
        action.triggered.connect(slot)
        keys = action.shortcut().toString()
        action.setToolTip(text.replace("&", "") + (f" ({keys})" if keys else ""))
        self.addAction(action)
        return action

    def make_actions(self):
        self.open_action = self.action("Open…", self.choose_file, "Ctrl+O", self.icon("document-open", '<path d="M3 7h7l2 2h9l-3 11H3z"/><path d="M3 12V4h7l2 3h7v2"/>'))
        self.back_action = self.action("Back", lambda: self.navigate(-1), "Alt+Left", self.icon("go-previous", '<path d="m14 5-7 7 7 7"/>'))
        self.forward_action = self.action("Forward", lambda: self.navigate(1), "Alt+Right", self.icon("go-next", '<path d="m10 5 7 7-7 7"/>'))
        self.reload_action = self.action("Reload", self.reload_document, ["F5", "Ctrl+R"], self.icon("view-refresh", '<path d="M20 7v5h-5"/><path d="M20 12a8 8 0 1 0-2 5"/>'))
        self.mode_group = QActionGroup(self)
        self.hand_action = self.action("Browse", lambda: self.set_mode("hand"), "Ctrl+1", self.icon("transform-browse", '<path d="M8 12V5a1.5 1.5 0 0 1 3 0v6-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v6-3a1.5 1.5 0 0 1 3 0v6c0 4-2 7-6 7h-1c-3 0-4-2-6-4l-3-4a1.6 1.6 0 0 1 2-2l3 2"/>'), True)
        self.select_action = self.action("Text Selection", lambda: self.set_mode("select"), "Ctrl+2", self.icon("edit-select-text", '<path d="M8 3h8M12 3v18M8 21h8M4 8V5h4M16 5h4v3M4 16v3h4M16 19h4v-3"/>'), True)
        self.mode_group.addAction(self.hand_action)
        self.mode_group.addAction(self.select_action)
        (self.hand_action if self.mode == "hand" else self.select_action).setChecked(True)
        self.find_action = self.action("Find…", self.show_find, "Ctrl+F", self.icon("edit-find", '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>'))
        self.find_next_action = self.action("Find next", lambda: self.find(), ["F3", "Ctrl+G"])
        self.find_prev_action = self.action("Find previous", lambda: self.find(True), ["Shift+F3", "Ctrl+Shift+G"])
        self.copy_action = self.action("Copy", lambda: self.page.triggerAction(QWebEnginePage.WebAction.Copy), "Ctrl+C")
        self.select_all_action = self.action("Select all", self.select_all, "Ctrl+A")
        self.zoom_in_action = self.action("Zoom in", lambda: self.step_zoom(1), ["Ctrl++", "Ctrl+="], self.icon("zoom-in", '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M6 10h8M10 6v8"/>'))
        self.zoom_out_action = self.action("Zoom out", lambda: self.step_zoom(-1), "Ctrl+-", self.icon("zoom-out", '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M6 10h8"/>'))
        self.information_action = self.action("Information…", self.show_information, "Alt+Return",
            self.icon("document-properties", '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>'))
        self.print_action = self.action("Print…", self.print_document, "Ctrl+P", self.icon("document-print", '<path d="M6 9V3h12v6M6 18H3V9h18v9h-3M6 14h12v7H6z"/>'))
        self.export_pdf_action = self.action("Export as PDF…", self.export_pdf)
        self.export_pdf_action.setEnabled(False)
        self.fit_width_action = self.action("Fit Width", lambda: self.set_zoom_mode("fit-width"))
        self.auto_fit_action = self.action("Auto Fit", lambda: self.set_zoom_mode("auto-fit"))
        self.zoom_reset_action = self.action("Actual size", lambda: self.set_zoom(1), "Ctrl+0")
        self.fullscreen_action = self.action("Full screen", self.toggle_fullscreen, "F11", checkable=True)
        self.escape_action = self.action("Escape", self.escape, "Esc")
        self.quit_action = self.action("Quit", self.close, "Ctrl+Q")
        self.folder_action = self.action("Open containing folder", self.open_folder)
        self.contents_action = self.action("Show contents", self.toggle_contents, "F6",
            self.icon("sidebar-show", '<path d="M3 3h18v18H3zM8 3v18m-3-9h1"/>'), True)

    def make_toolbar(self):
        toolbar = QToolBar("Reading tools", self)
        self.reading_toolbar = toolbar
        toolbar.setObjectName("readingTools")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(22, 22))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.addToolBar(toolbar)
        toolbar.addAction(self.contents_action)
        toolbar.addSeparator()
        toolbar.addAction(self.zoom_in_action)
        toolbar.addAction(self.zoom_out_action)
        self.zoom_box = QComboBox()
        self.zoom_box.setEditable(True)
        self.zoom_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.zoom_box.addItems(["Fit Width", "Auto Fit"] + [f"{n * 100:.0f}%" for n in ZOOM_PRESETS])
        self.zoom_box.setFixedWidth(112)
        self.zoom_box.setToolTip("Document zoom (12–400%)")
        self.zoom_box.setAccessibleName("Document zoom")
        self.sync_zoom_box()
        self.zoom_box.activated.connect(lambda _: self.zoom_from_box())
        self.zoom_box.lineEdit().returnPressed.connect(self.zoom_from_box)
        toolbar.addWidget(self.zoom_box)
        toolbar.addSeparator()
        toolbar.addAction(self.back_action)
        toolbar.addAction(self.forward_action)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(spacer)
        for action in (self.hand_action, self.select_action):
            toolbar.addAction(action)
            toolbar.widgetForAction(action).setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.addSeparator()
        toolbar.addAction(self.find_action)

    def reading_rect(self):
        rect = self.document_view.geometry()
        if self.outline.isVisible() and not self.outline.isFloating():
            rect = rect.united(self.outline.geometry())
        return rect

    def begin_layout_change(self):
        if self.isVisible() and not self.layout_cover.isVisible():
            rect = self.reading_rect()
            self.layout_cover.frame = self.grab(rect)
            self.layout_cover.setGeometry(rect)
            self.layout_cover.show()
            self.layout_cover.raise_()

    def finish_layout_change(self):
        if not self.document_view.viewport.timer.isActive():
            self.layout_cover.hide()

    def toggle_contents(self):
        self.begin_layout_change()
        self.outline.setVisible(self.contents_action.isChecked())
        # Also settle a no-op toggle without exposing an intermediate document.
        QTimer.singleShot(0, self.ensure_layout_commit)

    def ensure_layout_commit(self):
        viewport = self.document_view.viewport
        if not viewport.timer.isActive():
            viewport.timer.start()

    def eventFilter(self, watched, event):
        if hasattr(self, "outline") and watched is self.outline and event.type() == QEvent.Type.Close:
            self.begin_layout_change()
            QTimer.singleShot(0, self.ensure_layout_commit)
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "layout_cover") and self.layout_cover.isVisible():
            self.layout_cover.setGeometry(self.reading_rect())

    def make_outline(self):
        self.outline = QDockWidget("Contents", self)
        self.outline.setObjectName("contentsDock")
        self.outline.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumWidth(200)
        self.tree.itemClicked.connect(lambda item, _: self.go_to(item.data(0, Qt.ItemDataRole.UserRole)))
        self.outline.setWidget(self.tree)
        self.outline.installEventFilter(self)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.outline)
        self.outline.visibilityChanged.connect(self.contents_action.setChecked)

    def make_search(self):
        self.search_bar = QToolBar("Find in document", self)
        self.search_bar.setObjectName("findToolbar")
        self.search_bar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, self.search_bar)
        self.close_search_button = QToolButton()
        self.close_search_button.setIcon(self.icon("dialog-close", '<path d="m6 6 12 12M6 18 18 6"/>'))
        self.close_search_button.setToolTip("Close search (Esc)")
        self.close_search_button.setAccessibleName("Close search")
        self.close_search_button.clicked.connect(self.hide_find)
        self.search_bar.addWidget(self.close_search_button)
        self.search_bar.addWidget(QLabel("  Find:  "))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search this document…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMaximumWidth(420)
        self.search_input.setAccessibleName("Find in document")
        self.search_input.textChanged.connect(lambda _: self.find())
        self.search_input.returnPressed.connect(self.find_next_action.trigger)
        self.search_bar.addWidget(self.search_input)
        self.case_button = QToolButton()
        self.case_button.setText("Aa")
        self.case_button.setCheckable(True)
        self.case_button.setChecked(self.settings.value("caseSensitive", False, type=bool))
        self.case_button.setToolTip("Match case")
        self.case_button.setAccessibleName("Case sensitive search")
        self.case_button.toggled.connect(self.case_changed)
        self.search_bar.addWidget(self.case_button)
        self.search_bar.addAction(self.find_prev_action)
        self.search_bar.addAction(self.find_next_action)
        self.search_count = QLabel()
        self.search_count.setMinimumWidth(100)
        self.search_bar.addWidget(self.search_count)
        self.search_bar.hide()
        self.page.findTextFinished.connect(self.find_finished)

    def case_changed(self, checked):
        self.settings.setValue("caseSensitive", checked)
        # Qt 5's Chromium can reuse the previous match set for an unchanged query.
        # Clear that set before applying a different case-sensitivity option.
        self.page.findText("", QWebEnginePage.FindFlag(0), lambda _result: self.find())

    def make_menus(self):
        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction(self.open_action)
        self.recent_menu = file_menu.addMenu("Open recent")
        self.update_recent_menu()
        file_menu.addAction(self.reload_action)
        file_menu.addAction(self.folder_action)
        file_menu.addAction(self.information_action)
        file_menu.addSeparator()
        file_menu.addAction(self.print_action)
        file_menu.addAction(self.export_pdf_action)
        file_menu.addSeparator()
        file_menu.addAction(self.quit_action)
        edit = self.menuBar().addMenu("&Edit")
        for action in (self.copy_action, self.select_all_action, self.find_action, self.find_next_action, self.find_prev_action):
            edit.addAction(action)
        view = self.menuBar().addMenu("&View")
        view.addAction(self.hand_action)
        view.addAction(self.select_action)
        view.addSeparator()
        view.addAction(self.contents_action)
        view.addAction(self.fullscreen_action)
        view.addSeparator()
        for action in (self.zoom_in_action, self.zoom_out_action, self.zoom_reset_action):
            view.addAction(action)
        view.addAction(self.fit_width_action)
        view.addAction(self.auto_fit_action)
        themes = view.addMenu("Document theme")
        self.theme_group = QActionGroup(self)
        for value, label in (("system", "Follow system"), ("light", "Light"), ("dark", "Dark")):
            action = QAction(label, self, checkable=True)
            action.setChecked(self.theme == value)
            action.triggered.connect(lambda checked=False, t=value: self.set_theme(t))
            themes.addAction(action)
            self.theme_group.addAction(action)
        settings_menu = self.menuBar().addMenu("&Settings")
        self.preferences_action = self.action("Configure Md Viewer…", self.show_preferences, "Ctrl+,",
            self.icon("configure", '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>'))
        settings_menu.addAction(self.preferences_action)
        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction("Welcome and shortcuts", lambda: self.open_document(Path(__file__).parent.parent / "WELCOME.md", add_recent=False))
        help_menu.addAction("Math examples", lambda: self.open_document(Path(__file__).parent.parent / "MATH.md", add_recent=False))
        help_menu.addAction("Notebook examples", lambda: self.open_document(Path(__file__).parent.parent / "NOTEBOOK.ipynb", add_recent=False))
        help_menu.addAction("Diagram examples", lambda: self.open_document(Path(__file__).parent.parent / "DIAGRAMS.md", add_recent=False))
        help_menu.addAction("Alert examples", lambda: self.open_document(Path(__file__).parent.parent / "ALERTS.md", add_recent=False))
        self.about_action = self.action("About Md Viewer", self.show_about)
        help_menu.addAction(self.about_action)

    def apply_reader_options(self, page_width, heading_links, *, copy_code=None, table_scroll=None, persist=True):
        self.page_width = max(MIN_PAGE_WIDTH, min(MAX_PAGE_WIDTH, int(page_width)))
        self.heading_links = bool(heading_links)
        if copy_code is not None:
            self.copy_code = bool(copy_code)
        if table_scroll is not None:
            self.table_scroll = bool(table_scroll)
        if persist:
            self.settings.setValue("pageWidth", self.page_width)
            self.settings.setValue("headingLinks", self.heading_links)
            self.settings.setValue("copyCode", self.copy_code)
            self.settings.setValue("tableScroll", self.table_scroll)
        options = {"pageWidth": self.page_width, "headingLinks": self.heading_links,
                   "copyCode": self.copy_code, "tableScroll": self.table_scroll}
        self.page.runJavaScript(f"window.reader && window.reader.configure({json.dumps(options)})")

    def show_preferences(self):
        dialog = QDialog(self)
        dialog.setObjectName("readerPreferences")
        dialog.setWindowTitle("Configure Md Viewer")
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setObjectName("pageWidthSlider")
        slider.setRange(MIN_PAGE_WIDTH, MAX_PAGE_WIDTH)
        slider.setSingleStep(20)
        slider.setPageStep(100)
        slider.setMinimumWidth(300)
        slider.setAccessibleName("Page width")
        width = QSpinBox()
        width.setObjectName("pageWidthValue")
        width.setRange(MIN_PAGE_WIDTH, MAX_PAGE_WIDTH)
        width.setSingleStep(20)
        width.setSuffix(" px")
        width.setValue(self.page_width)
        slider.setValue(self.page_width)
        slider.valueChanged.connect(width.setValue)
        width.valueChanged.connect(slider.setValue)
        row_layout.addWidget(slider, 1)
        row_layout.addWidget(width)
        form.addRow("Page width:", row)
        layout.addLayout(form)
        note = QLabel("Width at 100% zoom. Widening the page changes wrapping, not text size.")
        note.setWordWrap(True)
        layout.addWidget(note)
        links = QCheckBox("Show heading links on hover")
        links.setObjectName("headingLinksToggle")
        links.setChecked(self.heading_links)
        layout.addWidget(links)
        copy = QCheckBox("Show copy buttons on code blocks")
        copy.setObjectName("copyCodeToggle")
        copy.setChecked(self.copy_code)
        layout.addWidget(copy)
        tables = QCheckBox("Scroll wide tables inside the page")
        tables.setObjectName("tableScrollToggle")
        tables.setToolTip("When off, widen the document and use its horizontal scrollbar.")
        tables.setChecked(self.table_scroll)
        layout.addWidget(tables)
        baseline = {"value": (self.page_width, self.heading_links, self.copy_code, self.table_scroll)}
        preview = QTimer(dialog)
        preview.setSingleShot(True)
        preview.setInterval(80)
        preview.timeout.connect(lambda: self.apply_reader_options(width.value(), links.isChecked(), copy_code=copy.isChecked(), table_scroll=tables.isChecked(), persist=False))
        width.valueChanged.connect(lambda _: preview.start())
        links.toggled.connect(lambda _: preview.start())
        copy.toggled.connect(lambda _: preview.start())
        tables.toggled.connect(lambda _: preview.start())
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel |
                                  QDialogButtonBox.StandardButton.Apply | QDialogButtonBox.StandardButton.RestoreDefaults)
        def save():
            preview.stop()
            self.apply_reader_options(width.value(), links.isChecked(), copy_code=copy.isChecked(), table_scroll=tables.isChecked())
            baseline["value"] = (self.page_width, self.heading_links, self.copy_code, self.table_scroll)
        def defaults():
            width.setValue(DEFAULT_PAGE_WIDTH)
            links.setChecked(False)
            copy.setChecked(True)
            tables.setChecked(True)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(save)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(defaults)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        preview.stop()
        if accepted:
            save()
        else:
            saved_width, saved_links, saved_copy, saved_tables = baseline["value"]
            self.apply_reader_options(saved_width, saved_links, copy_code=saved_copy, table_scroll=saved_tables, persist=False)

    def show_text_dialog(self, title, filename):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = QVBoxLayout(dialog)
        text = QTextBrowser()
        text.setPlainText((Path(__file__).parent.parent / filename).read_text(encoding="utf-8"))
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(640, 520)
        dialog.exec()

    def show_about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("About Md Viewer")
        layout = QVBoxLayout(dialog)
        text = QTextBrowser()
        text.setOpenExternalLinks(True)
        text.setHtml(f"""<h2>Md Viewer {__version__}</h2>
<p>Application code written entirely by <b>OpenAI Codex</b>, guided by <b>Romaric Duvignau</b>’s
requirements, screenshots, testing, and iterative feedback.</p>
<p><a href="mailto:duvignau@chalmers.se">✉ duvignau@chalmers.se</a></p>
<p>Md stands for Markdown or “My document”.</p>
<p>Heavily inspired by <b>Okular's reading experience</b> and <b>GitHub's Markdown rendering</b>.</p>
<p>Original application source code: <b>MIT License</b>.<br>
Third-party libraries and assets retain their respective licenses.</p>
<p>Local math rendering by <b>KaTeX</b> (MIT licensed).</p>
<p>Built with Qt {QT_VERSION} ({API}).</p>""")
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        license_button = buttons.addButton("License", QDialogButtonBox.ButtonRole.ActionRole)
        license_button.clicked.connect(lambda: self.show_text_dialog("MIT License", "LICENSE"))
        credits_button = buttons.addButton("Credits", QDialogButtonBox.ButtonRole.ActionRole)
        credits_button.clicked.connect(lambda: self.show_text_dialog("Credits and components", "CREDITS.md"))
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(580, 450)
        dialog.exec()

    def effective_theme(self):
        if self.theme != "system":
            return self.theme
        return "dark" if self.palette().window().color().lightness() < 128 else "light"

    def set_theme(self, theme):
        self.theme = theme
        self.settings.setValue("theme", theme)
        self.reload_document()

    def system_theme_changed(self, _):
        if self.theme == "system":
            self.reload_document()

    def document_page_layout(self, orientation=QPageLayout.Orientation.Portrait):
        return QPageLayout(QPageSize(QPageSize.PageSizeId.A4), orientation,
                           QMarginsF(16, 16, 16, 16), QPageLayout.Unit.Millimeter)

    def update_output_actions(self):
        busy = self.printer is not None or self.exporting_pdf
        self.print_action.setEnabled(not busy)
        ready = bool(self.rendered_url) and self.rendered_url == self.configured_url
        self.export_pdf_action.setEnabled(ready and not busy)

    def new_printer(self):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        # Qt WebEngine rasterises native print jobs; 300 dpi keeps text sharp
        # without the large memory cost of some drivers' 1200 dpi default.
        printer.setResolution(300)
        printer.setPageLayout(self.document_page_layout(printer.pageLayout().orientation()))
        if self.current_path:
            printer.setDocName(self.current_path.stem)
        return printer

    def print_document(self):
        if not self.print_action.isEnabled() or not self.current_path:
            return
        printer = self.new_printer()
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("Print document")
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.start_print(printer)

    def start_print(self, printer):
        if not self.print_action.isEnabled():
            return
        self.printer = printer
        self.update_output_actions()
        self.web.setToolTip("Preparing print job…")
        if API == "pyqt5":
            self.page.print(printer, self.print_finished)
        else:
            self.web.printFinished.connect(self.print_finished)
            self.web.print(printer)

    def print_finished(self, success):
        if API != "pyqt5":
            self.web.printFinished.disconnect(self.print_finished)
        self.printer = None
        self.update_output_actions()
        self.update_tool_hints()
        if not success:
            QMessageBox.warning(self, "Printing failed", "The print job could not be completed.")

    def export_pdf(self):
        if not self.export_pdf_action.isEnabled():
            return
        url = self.configured_url
        dialog = QFileDialog(self, "Export as PDF")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("PDF files (*.pdf)")
        dialog.setDefaultSuffix("pdf")
        dialog.selectFile(str(self.current_path.with_suffix(".pdf")))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if self.configured_url != url or not self.export_pdf_action.isEnabled():
            QMessageBox.warning(self, "PDF export failed", "The document changed while choosing a destination.")
            return
        self.start_pdf_export(Path(dialog.selectedFiles()[0]))

    def start_pdf_export(self, destination):
        if not self.export_pdf_action.isEnabled():
            return
        try:
            target = destination.resolve()
        except (OSError, RuntimeError) as error:
            QMessageBox.warning(self, "PDF export failed", str(error))
            return
        if target == self.current_path:
            QMessageBox.warning(self, "PDF export failed", "Choose a destination other than the source file.")
            return
        url = self.configured_url
        self.exporting_pdf = True
        self.update_output_actions()
        self.web.setToolTip("Exporting PDF…")
        self.page.printToPdf(lambda data: self.pdf_export_finished(data, destination, url),
                             self.document_page_layout())

    def pdf_export_finished(self, data, destination, url):
        self.exporting_pdf = False
        self.update_output_actions()
        self.update_tool_hints()
        if url != self.rendered_url:
            error = "The document changed during export."
        elif not data:
            error = "The viewer could not create the PDF."
        else:
            output = QSaveFile(str(destination))
            if output.open(QFileDevice.OpenModeFlag.WriteOnly) and output.write(data) == len(data) and output.commit():
                return
            error = output.errorString()
        QMessageBox.warning(self, "PDF export failed", error)

    def choose_file(self):
        start = str(self.current_path.parent) if self.current_path else str(Path.home())
        filename, _ = QFileDialog.getOpenFileName(self, "Open document", start,
            "Documents and source files (*);;Markdown documents (*.md *.markdown *.mdown *.mkd);;"
            "Data tables (*.csv *.tsv);;Jupyter notebooks (*.ipynb);;Python files (*.py *.pyw)")
        if filename:
            self.open_document(Path(filename))

    def remember_position(self, callback=None):
        path = self.current_path
        def remembered(encoded):
            try:
                position = json.loads(encoded) if encoded else None
            except (TypeError, ValueError):
                position = None
            if path and isinstance(position, dict):
                self.positions[str(path)] = position
            if callback:
                callback()
        # Serialise explicitly: Qt/Python versions differ in JS object conversion.
        self.page.runJavaScript("window.reader ? JSON.stringify(window.reader.position()) : ''", remembered)

    def open_document(self, path, *, anchor="", preserve=False, push_history=True, add_recent=True):
        path = Path(path).expanduser().resolve()
        if not path.is_file():
            QMessageBox.warning(self, "Cannot open document", f"The file is unavailable:\n{path}")
            return
        self.generation += 1
        generation = self.generation
        def start():
            if generation != self.generation:
                return
            position = self.positions.get(str(path), {"x": 0, "y": 0})
            self.pending = {"path": path, "anchor": anchor, "position": position,
                            "push": push_history, "recent": add_recent, "preserve": preserve}
            self.web.setToolTip(f"Opening {path.name}…")
            task = RenderTask(generation, path, self.effective_theme(), self.page_width, self.heading_links, self.copy_code, self.table_scroll)
            task.signals.done.connect(self.rendered)
            QThreadPool.globalInstance().start(task)
        self.remember_position(start)

    @Slot(int, object)
    def rendered(self, generation, result):
        if generation != self.generation:
            return
        if "error" in result:
            self.web.setToolTip("Could not load document")
            QMessageBox.warning(self, "Cannot read document", result["error"])
            return
        pending = self.pending
        document = result["document"]
        path = pending["path"]
        # Load from disk rather than setHtml(), which has a 2 MB URL-size limit.
        output = Path(self.temp.path()) / f"document-{generation}.html"
        try:
            output.write_text(document.html, encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Cannot display document", str(error))
            return
        self.current_path = path
        self.setWindowTitle(f"{path.name} — Md Viewer {__version__}")
        self.setWindowFilePath(str(path))
        self.word_count = document.words
        self.document_info = document.info
        self.heading_anchors = {heading.anchor for heading in document.headings}
        if pending["push"]:
            self.history = self.history[:self.history_index + 1]
            if not self.history or self.history[-1] != path:
                self.history.append(path)
            self.history_index = len(self.history) - 1
        self.update_history_actions()
        if pending["recent"]:
            self.recent_paths = [str(path)] + [p for p in self.recent_paths if p != str(path)]
            self.recent_paths = self.recent_paths[:12]
            self.settings.setValue("recent", self.recent_paths)
            self.update_recent_menu()
        self.fill_outline(document.headings)
        self.update_watcher()
        self.document_view.set_background(CANVAS_COLOR)
        url = QUrl.fromLocalFile(str(output))
        self.rendered_url = url.toString()
        self.update_output_actions()
        self.web.load(url)

    def loaded(self, success):
        if not success or not self.pending:
            if not success:
                self.web.setToolTip("Document could not be displayed")
            return
        self.page.runJavaScript("window.reader ? location.href : ''", self.reader_ready)

    def reader_ready(self, url):
        # Async diagram layout must finish before restoring the saved position,
        # fit mode, tool, or anchor. Ignore messages from a superseded document.
        if not self.pending or not url or QUrl(url) != QUrl(self.rendered_url) or self.configured_url == self.rendered_url:
            return
        self.configured_url = self.rendered_url
        self.update_output_actions()
        self.apply_reader_options(self.page_width, self.heading_links, persist=False)
        self.apply_zoom(self.zoom)
        self.page.runJavaScript(f"window.reader && window.reader.setMode({json.dumps(self.mode)})")
        anchor = self.pending["anchor"]
        position = self.pending["position"]
        if anchor:
            self.go_to(anchor)
        else:
            self.page.runJavaScript(f"window.reader && window.reader.restore({json.dumps(position)})")
        self.update_tool_hints()
        if self.search_bar.isVisible() and self.search_input.text():
            self.find()
        # Old pages are disposable; retain only the one Chromium has just loaded.
        current = Path(self.web.url().toLocalFile())
        for old in Path(self.temp.path()).glob("document-*.html"):
            if old != current:
                old.unlink(missing_ok=True)

    def fill_outline(self, headings):
        self.tree.clear()
        stack = []
        for heading in headings:
            while stack and stack[-1][0] >= heading.level:
                stack.pop()
            parent = stack[-1][1] if stack else self.tree
            item = QTreeWidgetItem(parent, [heading.title])
            item.setData(0, Qt.ItemDataRole.UserRole, heading.anchor)
            item.setToolTip(0, heading.title)
            stack.append((heading.level, item))
        self.tree.expandAll()

    def go_to(self, anchor):
        self.page.runJavaScript(f"window.reader && window.reader.goTo({json.dumps(anchor)})")

    def update_watcher(self):
        old = self.watcher.files() + self.watcher.directories()
        if old:
            self.watcher.removePaths(old)
        if self.current_path:
            self.watcher.addPaths([str(self.current_path), str(self.current_path.parent)])
            self.last_signature = self.file_signature()

    def file_signature(self):
        try:
            stat = self.current_path.stat()
            return stat.st_mtime_ns, stat.st_size, stat.st_ino
        except OSError:
            return None

    def check_reload(self):
        if not self.current_path:
            return
        signature = self.file_signature()
        if signature is None:
            self.web.setToolTip("File moved or removed · Showing the last loaded version")
        elif signature != self.last_signature:
            self.reload_document()

    def reload_document(self):
        if self.current_path and self.current_path.is_file():
            self.open_document(self.current_path, preserve=True, push_history=False, add_recent=False)

    def navigate(self, direction):
        index = self.history_index + direction
        if 0 <= index < len(self.history):
            target = self.history[index]
            if target.is_file():
                self.history_index = index
                self.open_document(target, push_history=False)

    def update_history_actions(self):
        self.back_action.setEnabled(self.history_index > 0)
        self.forward_action.setEnabled(self.history_index + 1 < len(self.history))

    def update_recent_menu(self):
        self.recent_menu.clear()
        for value in self.recent_paths:
            action = self.recent_menu.addAction(value.replace("&", "&&"))
            action.triggered.connect(lambda checked=False, p=value: self.open_document(Path(p)))
        self.recent_menu.setEnabled(bool(self.recent_paths))

    def set_mode(self, mode):
        self.mode = mode
        self.hand_action.setChecked(mode == "hand")
        self.select_action.setChecked(mode == "select")
        self.settings.setValue("mode", mode)
        self.page.runJavaScript(f"window.reader && window.reader.setMode({json.dumps(mode)})")
        self.update_tool_hints()

    def update_tool_hints(self):
        self.hand_action.setToolTip("Browse: drag to move the document (Ctrl+1)")
        self.select_action.setToolTip("Select text to copy (Ctrl+2). Hold Space to temporarily pan.")
        self.web.setToolTip("")

    def select_all(self):
        self.set_mode("select")
        self.page.runJavaScript("window.reader && window.reader.selectAll()")

    def context_menu(self, point):
        menu = QMenu(self)
        if self.page.selectedText():
            menu.addAction(self.copy_action)
            menu.addSeparator()
        context = self.page.contextMenuData() if API == "pyqt5" else self.web.lastContextMenuRequest()
        link = context.linkUrl() if context is not None else QUrl()
        if self.current_path and link.fragment() in self.heading_anchors:
            url = QUrl.fromLocalFile(str(self.current_path))
            url.setFragment(link.fragment())
            action = menu.addAction("Copy link to this heading")
            action.triggered.connect(lambda: QApplication.clipboard().setText(bytes(url.toEncoded()).decode("ascii")))
            menu.addSeparator()
        menu.addAction(self.hand_action)
        menu.addAction(self.select_action)
        menu.addSeparator()
        menu.addAction(self.select_all_action)
        menu.addAction(self.find_action)
        menu.exec(self.web.mapToGlobal(point))

    def set_zoom(self, zoom):
        self.zoom_mode = "custom"
        self.settings.setValue("zoomMode", self.zoom_mode)
        self.apply_zoom(zoom)

    def apply_zoom(self, zoom):
        self.zoom = max(.12, min(4., float(zoom)))
        browser_zoom = max(.25, self.zoom)
        if abs(self.web.zoomFactor() - browser_zoom) > .0001:
            self.web.setZoomFactor(browser_zoom)
        scale = self.zoom / browser_zoom
        self.page.runJavaScript(f"window.reader && window.reader.setScale({scale})")
        self.sync_zoom_box()
        self.settings.setValue("zoom", self.zoom)

    def step_zoom(self, direction):
        if direction > 0:
            value = next((value for value in ZOOM_PRESETS if value > self.zoom + .001), 4.)
        else:
            value = next((value for value in reversed(ZOOM_PRESETS) if value < self.zoom - .001), .12)
        self.set_zoom(value)

    def set_zoom_mode(self, mode):
        self.zoom_mode = mode
        self.settings.setValue("zoomMode", mode)
        self.refresh_fit(force=True)

    def fit_metrics(self, metrics):
        paper = metrics.get("paperWidth")
        if isinstance(paper, (int, float)) and paper > 0:
            self.effective_page_width = paper
        self.refresh_fit()

    def refresh_fit(self, *, force=False):
        if self.zoom_mode == "custom" or not hasattr(self, "zoom_box"):
            return
        viewport = self.document_view.viewport
        if viewport.timer.isActive() and not force:
            return
        value = viewport.width() / (self.effective_page_width + 12)
        if self.zoom_mode == "auto-fit":
            value = min(1., value)
        self.apply_zoom(value)

    def sync_zoom_box(self):
        label = {"fit-width": "Fit Width", "auto-fit": "Auto Fit"}.get(self.zoom_mode)
        if label is None:
            percent = self.zoom * 100
            label = f"{percent:.0f}%" if abs(percent-round(percent)) < .05 else f"{percent:.1f}%"
        blocker = QSignalBlocker(self.zoom_box)
        index = self.zoom_box.findText(label)
        if index < 0:
            index = next((i for i in range(2, self.zoom_box.count())
                          if float(self.zoom_box.itemText(i).rstrip("%")) > self.zoom * 100),
                         self.zoom_box.count())
            self.zoom_box.insertItem(index, label)
        self.zoom_box.setCurrentIndex(index)
        self.zoom_box.setEditText(label)
        self.zoom_box.setToolTip(f"Document zoom: {self.zoom*100:.1f}%")
        del blocker

    def zoom_from_box(self):
        text = self.zoom_box.currentText().strip()
        if text.lower() == "fit width":
            self.set_zoom_mode("fit-width")
        elif text.lower() == "auto fit":
            self.set_zoom_mode("auto-fit")
        else:
            try:
                self.set_zoom(float(text.rstrip("%")) / 100)
            except ValueError:
                self.sync_zoom_box()
        self.web.setFocus()

    def show_find(self):
        self.search_bar.show()
        selected = self.page.selectedText()
        if selected and "\n" not in selected and len(selected) < 200:
            self.search_input.setText(selected)
        self.search_input.setFocus()
        self.search_input.selectAll()

    def hide_find(self):
        self.search_bar.hide()
        self.page.findText("")
        self.web.setFocus()

    def find(self, backwards=False):
        flags = QWebEnginePage.FindFlag.FindBackward if backwards else QWebEnginePage.FindFlag(0)
        if self.case_button.isChecked():
            flags |= QWebEnginePage.FindFlag.FindCaseSensitively
        self.page.findText(self.search_input.text(), flags)

    def find_finished(self, result):
        self.search_count.setText(f"  {result.activeMatch()} / {result.numberOfMatches()}" if self.search_input.text() else "")

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
        self.fullscreen_action.setChecked(self.isFullScreen())

    def escape(self):
        if self.search_bar.isVisible():
            self.hide_find()
        elif self.isFullScreen():
            self.toggle_fullscreen()

    def file_information(self):
        if not self.current_path:
            return {}
        values = {"File": self.current_path.name, "Path": str(self.current_path),
                  "Words": f"{self.word_count:,}", "Encoding": "UTF-8"}
        try:
            stat = self.current_path.stat()
            size = f"{stat.st_size:,} bytes"
            if stat.st_size >= 1024:
                size = f"{stat.st_size / 1024:,.1f} KiB ({size})"
            values["Size"] = size
            values["Modified"] = datetime.fromtimestamp(stat.st_mtime).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
        except OSError:
            values["Size"] = "File is no longer available"
        values.update(self.document_info)
        return values

    def show_information(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Document Information")
        layout = QFormLayout(dialog)
        for name, value in self.file_information().items():
            if name == "Path":
                field = QLineEdit(value)
                field.setReadOnly(True)
                field.setMinimumWidth(440)
                field.setCursorPosition(0)
            else:
                field = QLabel(value)
                field.setTextFormat(Qt.TextFormat.PlainText)
                field.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addRow(name + ":", field)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        dialog.exec()

    def open_folder(self):
        if self.current_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.current_path.parent)))

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.isLocalFile() and Path(url.toLocalFile()).is_file():
                self.open_document(Path(url.toLocalFile()))
                event.acceptProposedAction()
                return

    def closeEvent(self, event):
        if self.exporting_pdf:
            event.ignore()
            self.web.setToolTip("Please wait for PDF export to finish")
            return
        if self.printer is not None:
            event.ignore()
            self.web.setToolTip("Please wait for the print job to finish")
            return
        if not getattr(self, "_closing", False):
            event.ignore()
            self._closing = True
            self.remember_position(self.close)
            return
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())
        self.settings.setValue("outline", not self.outline.isHidden())
        self.settings.setValue("positions", json.dumps(dict(list(self.positions.items())[-100:])))
        self.settings.sync()
        event.accept()


def main():
    parser = argparse.ArgumentParser(description="Md Viewer — local Markdown, table, notebook, and source-code reader for KDE")
    parser.add_argument("file", nargs="?", type=Path, help="Markdown, CSV, TSV, Jupyter notebook, source code, or text file to open")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Md Viewer")
    app.setOrganizationName("LocalMarkdownViewer")
    app.setDesktopFileName("local-markdown-viewer")
    app.setApplicationVersion(__version__)
    window = ViewerWindow(args.file)
    window.show()
    result = app.exec()
    # Explicitly destroy the page before its off-the-record browser profile.
    window.web.setPage(QWebEnginePage(window.web))
    delete(window.page)
    delete(window.profile)
    return result
