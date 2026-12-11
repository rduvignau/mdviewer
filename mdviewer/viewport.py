"""Native scrollbars with bounded input traffic and stable resize buffering."""
import json
import math

from .qt import (QObject, Signal, Slot, Qt, QTimer, QSize, QColor, QPalette,
                 QWidget, QGridLayout, QScrollBar, QSignalBlocker, QWebChannel,
                 QPainter, QPixmap, QEvent, QPoint)

CANVAS_COLOR = "#61768c"


class ViewportBridge(QObject):
    reader_ready = Signal(str)
    metrics_changed = Signal(object)
    frame_ready = Signal(int)
    scroll_requested = Signal(float, float, int)

    @Slot(str)
    def ready(self, url):
        self.reader_ready.emit(url)

    @Slot(str)
    def metrics(self, encoded):
        try:
            value = json.loads(encoded)
            if isinstance(value, dict):
                self.metrics_changed.emit(value)
        except (ValueError, TypeError):
            pass

    @Slot(str, result=bool)
    def copy_code(self, text):
        from .qt import QApplication
        QApplication.clipboard().setText(text)
        return True

    @Slot(int)
    def painted(self, serial):
        self.frame_ready.emit(serial)


class ResizeCover(QWidget):
    """An opaque, unscaled copy of the previous frame, pinned at its origin."""
    def __init__(self, parent):
        super().__init__(parent)
        self.frame = QPixmap()
        self.frame_offset = QPoint()
        self.color = QColor(CANVAS_COLOR)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.color)
        if not self.frame.isNull():
            painter.drawPixmap(self.frame_offset, self.frame)


class BufferedViewport(QWidget):
    resize_committed = Signal()
    settled = Signal()
    before_commit = Signal()

    def __init__(self, web, parent=None):
        super().__init__(parent)
        self.web = web
        web.setParent(self)
        self.cover = ResizeCover(self)
        self.cached_frame = QPixmap()
        self.serial = 0
        self.committed_serial = 0
        self.content_origin = None
        self.last_layout_origin = None
        self.frame_origin = None
        self.setMinimumSize(120, 100)
        self.setAutoFillBackground(True)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.commit_resize)
        self.release_timer = QTimer(self)
        self.release_timer.setSingleShot(True)
        self.release_timer.timeout.connect(self.finish_resize)
        self.set_background(CANVAS_COLOR)

    def sizeHint(self):
        return QSize(1000, 700)

    def set_background(self, color):
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(color))
        self.setPalette(palette)
        self.cover.color = QColor(color)
        self.web.page().setBackgroundColor(QColor(color))

    def layout_origin(self):
        # Window coordinates keep the content attached to the window when the
        # window itself moves, but independent of a moving dock divider.
        return self.mapTo(self.window(), QPoint())

    def pin_content(self):
        origin = self.layout_origin()
        if self.content_origin is not None:
            self.web.move(self.content_origin - origin)
        if self.frame_origin is not None:
            self.cover.frame_offset = self.frame_origin - origin
        self.last_layout_origin = QPoint(origin)

    def queue_resize(self):
        self.serial += 1
        self.pin_content()
        self.cover.setGeometry(self.rect())
        self.cover.update()
        self.release_timer.stop()
        self.timer.start()

    def layout_moved(self):
        # A parent can move without delivering a move event to this child.
        if self.layout_origin() != self.last_layout_origin:
            self.queue_resize()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.queue_resize()

    def commit_resize(self):
        self.committed_serial = self.serial
        origin = self.layout_origin()
        # Retain an existing cover across follow-up layout passes (for example,
        # a horizontal scrollbar appearing). Do not capture an unfinished frame.
        if not self.cover.isVisible() or self.cover.frame.isNull():
            self.cached_frame = self.web.grab()
            self.cover.frame = self.cached_frame
            self.frame_origin = origin + self.web.pos()
        self.cover.frame_offset = self.frame_origin - origin
        self.cover.setGeometry(self.rect())
        self.cover.show()
        self.cover.raise_()
        self.before_commit.emit()
        self.content_origin = QPoint(origin)
        self.last_layout_origin = QPoint(origin)
        self.web.setGeometry(self.rect())
        self.resize_committed.emit()
        self.request_frame()
        self.release_timer.start(750)  # Failed/empty-page fallback only.

    def request_frame(self):
        serial = self.committed_serial
        self.web.page().runJavaScript(f"window.reader && window.reader.viewportResized({serial})")

    def frame_ready(self, serial):
        # An acknowledgement from an earlier resize must not uncover a newer one.
        if serial == self.serial == self.committed_serial and not self.timer.isActive():
            self.release_timer.start(35)

    def finish_resize(self):
        if not self.timer.isActive() and self.serial == self.committed_serial:
            self.cover.hide()
            self.cover.frame = QPixmap()
            self.frame_origin = None
            self.cover.frame_offset = QPoint()
            self.settled.emit()

    def document_loaded(self):
        self.cached_frame = QPixmap()
        self.request_frame()


class DocumentView(QWidget):
    zoom_requested = Signal(int)

    def __init__(self, web, parent=None):
        super().__init__(parent)
        self.web = web
        self.viewport = BufferedViewport(web, self)
        self.vertical = QScrollBar(Qt.Orientation.Vertical, self)
        self.horizontal = QScrollBar(Qt.Orientation.Horizontal, self)
        self.vertical.setAccessibleName("Document vertical scrollbar")
        self.horizontal.setAccessibleName("Document horizontal scrollbar")
        self.horizontal.hide()
        self.corner = QWidget(self)
        self.corner.hide()
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.viewport, 0, 0)
        layout.addWidget(self.vertical, 0, 1)
        layout.addWidget(self.horizontal, 1, 0)
        layout.addWidget(self.corner, 1, 1)
        layout.setRowStretch(0, 1)
        layout.setColumnStretch(0, 1)
        self.bridge = ViewportBridge(self)
        self.channel = QWebChannel(web.page())
        self.channel.registerObject("viewport", self.bridge)
        web.page().setWebChannel(self.channel)
        self.bridge.metrics_changed.connect(self.update_metrics)
        self.bridge.frame_ready.connect(self.viewport.frame_ready)
        self.vertical.valueChanged.connect(self.scroll_from_bars)
        self.horizontal.valueChanged.connect(self.scroll_from_bars)
        self.scroll_timer = QTimer(self)
        self.scroll_timer.setSingleShot(True)
        self.scroll_timer.setInterval(8)
        self.scroll_timer.timeout.connect(self.flush_scroll)
        self.vertical.sliderReleased.connect(self.flush_scroll)
        self.horizontal.sliderReleased.connect(self.flush_scroll)
        self.scroll_serial = 0
        self.sent_serial = 0
        self.pending_scroll = None
        self._metrics = {}
        # A Python filter on QApplication can crash while PySide wraps
        # WebEngine's internal objects. Restrict wheel handling to the view.
        web.installEventFilter(self)
        for child in web.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly):
            child.installEventFilter(self)
        web.loadStarted.connect(self.reset_document)
        web.loadFinished.connect(lambda ok: self.viewport.document_loaded() if ok else None)

    def moveEvent(self, event):
        super().moveEvent(event)
        if hasattr(self, "viewport"):
            self.viewport.layout_moved()

    def eventFilter(self, watched, event):
        if watched is self.web and event.type() == QEvent.Type.ChildPolished:
            # WebEngine can create its input widget after the view is initialized.
            child = event.child()
            if isinstance(child, QWidget):
                child.installEventFilter(self)
        elif event.type() == QEvent.Type.Wheel and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta:
                self.zoom_requested.emit(1 if delta > 0 else -1)
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def reset_document(self):
        self.scroll_timer.stop()
        self.pending_scroll = None
        self.scroll_serial = self.sent_serial = 0
        self._metrics = {}

    def set_background(self, color):
        self.viewport.set_background(color)

    def update_metrics(self, metrics):
        required = ("x", "y", "width", "height", "viewportWidth", "viewportHeight")
        if any(not isinstance(metrics.get(key), (int, float)) or not math.isfinite(metrics[key]) for key in required):
            return
        self._metrics = metrics
        x_max = max(0, math.ceil(metrics["width"] - metrics["viewportWidth"]))
        y_max = max(0, math.ceil(metrics["height"] - metrics["viewportHeight"]))
        blockers = [QSignalBlocker(self.horizontal), QSignalBlocker(self.vertical)]
        for bar, maximum, page in ((self.horizontal, x_max, metrics["viewportWidth"]),
                                   (self.vertical, y_max, metrics["viewportHeight"])):
            if bar.maximum() != maximum:
                bar.setRange(0, maximum)
            if bar.pageStep() != int(page):
                bar.setPageStep(max(1, int(page)))
            bar.setSingleStep(40)
        # Browser messages are asynchronous. While a newer thumb position is in
        # flight, older reports must never pull the native thumb backwards.
        acknowledged = metrics.get("scrollSerial", 0) >= self.scroll_serial
        if acknowledged:
            if not self.horizontal.isSliderDown():
                self.horizontal.setValue(round(metrics["x"]))
            if not self.vertical.isSliderDown():
                self.vertical.setValue(round(metrics["y"]))
        needed = x_max > 1
        if self.horizontal.isHidden() == needed:
            self.horizontal.setVisible(needed)
            self.corner.setVisible(needed)
        del blockers

    def scroll_from_bars(self, _value):
        self.scroll_serial += 1
        self.pending_scroll = (self.horizontal.value(), self.vertical.value(), self.scroll_serial)
        if not self.scroll_timer.isActive():
            self.scroll_timer.start()

    def flush_scroll(self):
        self.scroll_timer.stop()
        if self.pending_scroll is not None:
            x, y, serial = self.pending_scroll
            self.pending_scroll = None
            self.sent_serial = serial
            self.bridge.scroll_requested.emit(float(x), float(y), serial)
