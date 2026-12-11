"""Use the desktop's Qt 5 on KDE 5, with an optional Qt 6 runtime elsewhere."""
import importlib.util
import os

requested = os.environ.get("MDVIEWER_QT_API", "auto").lower()
try:
    native_available = importlib.util.find_spec("PyQt5.QtWebEngineWidgets") is not None
except ModuleNotFoundError:
    native_available = False
API = "pyqt5" if requested == "pyqt5" or (requested == "auto" and native_available) else "pyside6"

if API == "pyqt5":
    from PyQt5 import QtCore, QtGui, QtWidgets, QtWebChannel, QtPrintSupport
    from PyQt5 import QtWebEngineCore
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage, QWebEngineProfile, QWebEngineSettings
    from PyQt5.QtCore import pyqtSignal as Signal, pyqtSlot as Slot
    from PyQt5.QtWidgets import QAction, QActionGroup
    from PyQt5 import sip
    delete = sip.delete
else:
    from PySide6 import QtCore, QtGui, QtWidgets, QtWebEngineCore, QtWebChannel, QtPrintSupport
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
    from PySide6.QtCore import Signal, Slot
    from PySide6.QtGui import QAction, QActionGroup
    from shiboken6 import delete

if API == "pyqt5" and "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", ""):
    os.environ.setdefault("QT_QPA_PLATFORMTHEME", "kde")

QT_VERSION = QtCore.qVersion()
for module, names in (
    (QtCore, "QObject QRunnable QThreadPool Qt QUrl QSettings QByteArray QFileSystemWatcher QTimer QTemporaryDir QSize QPoint QPointF QMarginsF QCoreApplication QEvent QSignalBlocker QFileDevice QSaveFile"),
    (QtGui, "QDesktopServices QIcon QKeySequence QColor QPainter QPixmap QPalette QMouseEvent QWheelEvent QPageLayout QPageSize"),
    (QtWidgets, "QApplication QMainWindow QToolBar QFileDialog QMessageBox QDockWidget QTreeWidget QTreeWidgetItem QWidget QHBoxLayout QLineEdit QLabel QToolButton QComboBox QStyle QMenu QSizePolicy QGridLayout QScrollBar QDialog QStyleFactory QFormLayout QDialogButtonBox QStatusBar QSlider QSpinBox QCheckBox QVBoxLayout QTextBrowser"),
    (QtWebEngineCore, "QWebEngineUrlRequestInterceptor"),
    (QtWebChannel, "QWebChannel"),
    (QtPrintSupport, "QPrinter QPrintDialog"),
):
    globals().update({name: getattr(module, name) for name in names.split()})
