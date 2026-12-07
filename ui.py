import time
import os
import sys
import threading
import math
import random

from PyQt6.QtWidgets import (
    QWidget, QMainWindow, QListWidget, QListWidgetItem, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QLabel, QDialog, QTextEdit, QMenu, QSystemTrayIcon,
    QFileDialog, QMessageBox, QAbstractItemView, QInputDialog,
    QFrame, QApplication, QListView, QToolTip, QSizePolicy, QGraphicsDropShadowEffect,
    QProgressDialog, QGraphicsOpacityEffect, QCheckBox, QScrollArea, QStyle,
    QStyledItemDelegate, QStyleOptionViewItem, QGridLayout
)
from PyQt6.QtCore import (
    Qt, QTimer, QSize, pyqtSignal, QEvent, QBuffer, QIODevice, QMimeData,
    QPoint, QPointF, QRect, QRectF, QPropertyAnimation, QEasingCurve, QByteArray, QAbstractAnimation,
    QSettings, QVariantAnimation, QSequentialAnimationGroup, QParallelAnimationGroup, QPauseAnimation
)
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtGui import (
    QAction, QDrag, QIcon, QKeySequence, QImage, QPixmap, QBitmap, QRegion, QColor, QPainter, QFontDatabase,
    QPainterPath, QPen, QBrush, QCursor, QRadialGradient, QConicalGradient, QLinearGradient,
)
from PyQt6.QtSvg import QSvgRenderer
from sync import SyncManager, GitHubBackend, SyncError, load_token, save_token
import updater
from updater import UpdateManager
from version import __version__

import inputsim
import caret_strike
import ditto_export
import autostart
import ditto_import
import effects
import gdrive
import group_icons

ICON_PATH = os.path.join(
    getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))),
    "icon.png",
)
SEARCH_DEBOUNCE_MS = 180
# حجم ابتدائي قريب من مساحة النافذة الظاهرة في الصورة.
WINDOW_WIDTH_RATIO = 0.81
WINDOW_HEIGHT_RATIO = 0.95
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 480
COMPACT_HEADER_WIDTH = 1150
WHEEL_STEP_PIXELS = 120
CARD_MIN_WIDTH = 280
CARD_HEIGHT = 150


def load_app_icon():
    if not os.path.isfile(ICON_PATH):
        raise FileNotFoundError(f"Application icon not found: {ICON_PATH}")
    icon = QIcon(ICON_PATH)
    if icon.isNull():
        raise RuntimeError(f"Unable to load application icon: {ICON_PATH}")
    return icon


ICONS = {
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "pencil": '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/><path d="m15 5 4 4"/>',
    "trash": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><path d="M10 11v6"/><path d="M14 11v6"/>',
    "folder": '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "export": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M17 8l-5-5-5 5"/><path d="M12 3v12"/>',
    "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
    "star": '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
    "star_filled": '<path fill="#FBBF24" d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
    "bolt": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
}


def svg_pixmap(name, color, size=18, stroke=2):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
        f"{ICONS[name]}</svg>"
    )
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def make_icon(name, color, size=18):
    return QIcon(svg_pixmap(name, color, size))


class IconButton(QPushButton):
    def __init__(self, name, color, hover_color, size=18, parent=None):
        super().__init__(parent)
        self._normal = make_icon(name, color, size)
        self._hover = make_icon(name, hover_color, size)
        self.setIcon(self._normal)
        self.setIconSize(QSize(size, size))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def enterEvent(self, event):
        self.setIcon(self._hover)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.setIcon(self._normal)
        super().leaveEvent(event)


def load_app_fonts():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    fonts_dir = os.path.join(base, "fonts")
    if os.path.isdir(fonts_dir):
        for name in sorted(os.listdir(fonts_dir)):
            if name.lower().endswith((".ttf", ".otf")):
                QFontDatabase.addApplicationFont(os.path.join(fonts_dir, name))


def load_brand_pixmap(size):
    image = QImage(ICON_PATH)
    if image.isNull():
        return QPixmap()
    mask = QBitmap.fromImage(image.createAlphaMask())
    bounds = QRegion(mask).boundingRect()
    if not bounds.isEmpty():
        image = image.copy(bounds)
    return QPixmap.fromImage(image).scaled(
        size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )


ARABIC_DIGITS_TRANSLATION = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_digits(text):
    return text.translate(ARABIC_DIGITS_TRANSLATION)


class ErrorStatusLabel(QLabel):
    def __init__(self, text=""):
        super().__init__(text)
        self._error_message = None

    def set_error(self, message):
        self._error_message = message
        super().setText("Error")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("اضغط لنسخ رسالة الخطأ")
        self.setStyleSheet("color: #ff7777; font-size: 13px;")

    def setText(self, text):
        self._error_message = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setToolTip("")
        self.setStyleSheet("")
        super().setText(text)

    def mousePressEvent(self, event):
        if self._error_message and event.button() == Qt.MouseButton.LeftButton:
            QApplication.clipboard().setText(self._error_message)
            QToolTip.showText(
                event.globalPosition().toPoint(),
                "تم نسخ رسالة الخطأ",
                self,
            )
            event.accept()
            return
        super().mousePressEvent(event)


def show_error_dialog(parent, title, message):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QVBoxLayout(dialog)

    error_label = ErrorStatusLabel()
    error_label.set_error(message)
    layout.addWidget(error_label)

    close_button = QPushButton("إغلاق")
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(close_button)
    dialog.exec()


STYLE = """
QWidget { background: transparent; color: #EEF1FA; font-family: 'Cairo', 'Noto Sans Arabic', 'Segoe UI', Arial, sans-serif; font-size: 14px; }
QMainWindow { background: #050913; }
QDialog, QMessageBox, QInputDialog, QProgressDialog { background: #0C0F14; }
QMenu { background: #12161D; border: 1px solid #252B35; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 7px 18px; border-radius: 7px; }
QMenu::item:selected { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); color: #FFFFFF; }
QToolTip { background: #12161D; color: #EEF1FA; border: 1px solid #252B35; border-radius: 6px; padding: 4px 8px; }
QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); border: none; border-radius: 12px; color: #FFFFFF; font-weight: bold; padding: 8px 16px; }
QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #3B6BFF, stop:1 #3B82F6); }
QPushButton:pressed { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0036CC, stop:1 #1D4ED8); }
QPushButton:disabled { background: #1F242C; color: #64748B; }
QPushButton#secondary { background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.12); color: #D6DCEA; }
QPushButton#secondary:hover { background: rgba(0, 70, 255, 0.18); border-color: #0046FF; color: #FFFFFF; }
QPushButton#addMessage { border-radius: 14px; font-size: 14px; min-height: 26px; padding: 8px 22px; }
QPushButton#addGroupButton { background: transparent; border: 1px dashed rgba(59, 107, 255, 0.45); border-radius: 12px; color: #8FA9FF; min-height: 26px; }
QPushButton#addGroupButton:hover { background: rgba(0, 70, 255, 0.12); border-color: #3B6BFF; }
QLineEdit, QTextEdit { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 10px; padding: 8px 10px; selection-background-color: #0046FF; }
QLineEdit:focus, QTextEdit:focus { border: 1px solid #0046FF; }
QListWidget { background: transparent; border: none; outline: none; }
QListWidget::item:focus { outline: none; border: none; }
QListWidget#msgList::item { padding: 5px; margin: 0px; border: none; background: transparent; }
QListWidget#msgList::item:selected, QListWidget#msgList::item:hover { background: transparent; }
QListWidget#groupList::item { padding: 11px 42px 11px 14px; border-radius: 14px; margin: 2px 0; color: #B7BED3; font-weight: bold; }
QListWidget#groupList::item:selected { background: transparent; color: #FFFFFF; }
QListWidget#groupList::item:hover:!selected { background: rgba(255, 255, 255, 0.05); color: #FFFFFF; }
QFrame#sidebar { background: rgba(10, 12, 17, 0.62); border-left: 1px solid rgba(255, 255, 255, 0.07); }
QFrame#sidebarHeader { background: transparent; border-bottom: 1px solid rgba(255, 255, 255, 0.06); }
QFrame#sidebarFooter { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 14px; }
QLabel#localStatus { color: #EEF1FA; font-size: 14px; font-weight: bold; }
QLabel#localStatusDetail { color: #8A93AD; font-size: 11px; }
QLabel#localStatusDetail[state="ok"] { color: #34D399; }
QLabel#localStatusDetail[state="syncing"] { color: #FBBF24; }
QLabel#localStatusDetail[state="error"] { color: #F87171; }
QLabel#messageTitle { color: #FFFFFF; font-size: 15px; font-weight: bold; }
QLabel#messageContent { color: #AEB6CC; font-size: 13px; }
QLabel#kbtag { background: rgba(0, 70, 255, 0.16); border: 1px solid rgba(0, 70, 255, 0.35); border-radius: 7px; color: #8FA9FF; padding: 2px 8px; font-size: 11px; font-weight: bold; }
QLabel#sectionheading { color: #8A93AD; font-size: 12px; font-weight: bold; padding: 4px 2px; }
QLabel#settingsHeading { color: #8FA9FF; font-size: 13px; font-weight: bold; padding-top: 6px; }
QFrame#settingsCard { background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 14px; }
QLabel#appTitle { font-size: 19px; font-weight: 800; }
QLabel#pageTitle { color: #FFFFFF; font-size: 26px; font-weight: bold; }
QLabel#pageSubtitle { color: #8A93AD; font-size: 13px; }
QLabel#messageCount { background: rgba(255, 255, 255, 0.07); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 9px; color: #C9D1E4; padding: 2px 10px; font-size: 12px; }
QLabel#emptyIcon { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 18px; color: #64748B; font-size: 30px; }
QLabel#emptyTitle { color: #EEF1FA; font-size: 18px; font-weight: bold; }
QLabel#emptyDescription { color: #8A93AD; font-size: 12px; }
QScrollBar:vertical { background: transparent; width: 10px; border: none; margin: 0px; padding: 0px; border-radius: 5px; }
QScrollBar::handle:vertical { background: rgba(255, 255, 255, 0.12); min-height: 44px; border: none; border-radius: 5px; }
QScrollBar::handle:vertical:hover { background: #0046FF; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; border: none; height: 0px; }
QFrame#searchBox QLineEdit { background: transparent; border: none; padding: 8px 4px; font-size: 14px; }
QPushButton#cardAction, QPushButton#deleteAction, QPushButton#starButton { background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 9px; padding: 0px; color: #C9D1E4; font-size: 15px; font-weight: normal; }
QPushButton#cardAction:hover, QPushButton#starButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); border-color: transparent; color: #FFFFFF; }
QPushButton#deleteAction:hover { background: #EF4444; border-color: transparent; }
QPushButton#starButton:checked { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); border-color: transparent; }
QCheckBox { spacing: 8px; }
QPushButton#iconChoice { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 11px; padding: 0px; }
QPushButton#iconChoice:hover { background: rgba(0, 70, 255, 0.25); border-color: #0046FF; }
QPushButton#iconChoice:checked { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); border-color: transparent; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 6px; border: 1px solid rgba(255, 255, 255, 0.25); background: rgba(255, 255, 255, 0.05); }
QCheckBox::indicator:checked { border-color: transparent; background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); }
QPushButton#segment { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); color: #B7BED3; border-radius: 10px; padding: 8px 10px; }
QPushButton#segment:hover { border-color: #0046FF; color: #FFFFFF; }
QPushButton#segment:checked { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0046FF, stop:1 #2563EB); border-color: transparent; color: #FFFFFF; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
"""


class MessageListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.message_reorder_handler = None
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.verticalScrollBar().setSingleStep(48)
        self._wheel_animation = QPropertyAnimation(self.verticalScrollBar(), b"value", self)
        self._wheel_animation.setDuration(220)
        self._wheel_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def stop_wheel_animation(self):
        self._wheel_animation.stop()

    def wheelEvent(self, event):
        bar = self.verticalScrollBar()
        pixel = event.pixelDelta().y()
        angle = event.angleDelta().y()
        if bar.maximum() <= bar.minimum() or (pixel == 0 and angle == 0):
            super().wheelEvent(event)
            return
        if pixel:
            self._wheel_animation.stop()
            bar.setValue(bar.value() - pixel)
        else:
            running = self._wheel_animation.state() == QAbstractAnimation.State.Running
            base = self._wheel_animation.endValue() if running else bar.value()
            target = int(base - angle / 120 * WHEEL_STEP_PIXELS)
            target = max(bar.minimum(), min(bar.maximum(), target))
            self._wheel_animation.stop()
            self._wheel_animation.setStartValue(bar.value())
            self._wheel_animation.setEndValue(target)
            self._wheel_animation.start()
        event.accept()

    def mimeData(self, items):
        mime = super().mimeData(items)
        if items:
            message_id = items[0].data(Qt.ItemDataRole.UserRole)
            mime.setData("application/x-ebo-message-id", str(message_id).encode())
        return mime

    def dropEvent(self, event):
        if event.source() is self:
            super().dropEvent(event)
        elif (
            event.mimeData().hasFormat("application/x-ebo-message-id")
            and self.message_reorder_handler
        ):
            message_id = int(
                bytes(event.mimeData().data("application/x-ebo-message-id")).decode()
            )
            target_item = self.itemAt(event.position().toPoint())
            target_id = (
                target_item.data(Qt.ItemDataRole.UserRole) if target_item else None
            )
            self.message_reorder_handler(message_id, target_id)
            event.acceptProposedAction()
        else:
            event.ignore()


GROUP_ICON_ROLE = Qt.ItemDataRole.UserRole + 2


class GroupItemDelegate(QStyledItemDelegate):
    """بيرسم أيقونة المجموعة على اليمين جنب الاسم: رمادي، وأبيض للمجموعة المختارة."""

    ICON_SIZE = 17

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        key = index.data(GROUP_ICON_ROLE)
        if not key:
            return
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        color = "#FFFFFF" if selected else ("#C9D1E4" if hovered else "#7C8496")
        icon = group_icons.pixmap(key, color, self.ICON_SIZE)
        size = self.ICON_SIZE
        x = option.rect.right() - 14 - size
        y = option.rect.center().y() - size // 2 + 1
        painter.drawPixmap(x, y, icon)


class GroupListWidget(QListWidget):
    """قايمة المجموعات: شريط منوّر بيتزحلق لحد المجموعة المختارة."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.message_drop_handler = None
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.animations_enabled = True
        self.setItemDelegate(GroupItemDelegate(self))
        self._indicator = QRectF()
        self._indicator_anim = QVariantAnimation(self)
        self._indicator_anim.setDuration(450)
        self._indicator_anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._indicator_anim.valueChanged.connect(self._set_indicator)
        self.currentItemChanged.connect(lambda *_: self.move_indicator(True))
        self.verticalScrollBar().valueChanged.connect(lambda *_: self.move_indicator(False))

    def _set_indicator(self, rect):
        self._indicator = QRectF(rect)
        self.viewport().update()

    def move_indicator(self, animate=True):
        item = self.currentItem()
        if item is None:
            self._indicator_anim.stop()
            self._set_indicator(QRectF())
            return
        target = QRectF(self.visualItemRect(item)).adjusted(1, 2, -1, -2)
        if not animate or not self.animations_enabled or self._indicator.isNull():
            self._indicator_anim.stop()
            self._set_indicator(target)
            return
        self._indicator_anim.stop()
        self._indicator_anim.setStartValue(QRectF(self._indicator))
        self._indicator_anim.setEndValue(target)
        self._indicator_anim.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, lambda: self.move_indicator(False))

    def paintEvent(self, event):
        if not self._indicator.isNull():
            painter = QPainter(self.viewport())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = self._indicator
            for spread, alpha in ((7, 18), (4, 30), (2, 45)):
                glow = QPainterPath()
                glow.addRoundedRect(rect.adjusted(-spread, -spread, spread, spread), 14 + spread, 14 + spread)
                painter.fillPath(glow, effects.qcolor(effects.ACCENT, alpha))
            path = QPainterPath()
            path.addRoundedRect(rect, 14, 14)
            gradient = QLinearGradient(rect.topLeft(), rect.topRight())
            gradient.setColorAt(0, effects.qcolor(effects.ACCENT_2, 105))
            gradient.setColorAt(1, effects.qcolor(effects.ACCENT, 125))
            painter.fillPath(path, QBrush(gradient))
            painter.setPen(QPen(effects.qcolor("#FFFFFF", 40), 1))
            painter.drawPath(path)
            painter.end()
        super().paintEvent(event)

    def dropEvent(self, event):
        mime = event.mimeData()
        if mime.hasFormat("application/x-ebo-message-id"):
            target_item = self.itemAt(event.position().toPoint())
            if target_item and self.message_drop_handler:
                group_id = target_item.data(Qt.ItemDataRole.UserRole)
                message_id = int(bytes(mime.data("application/x-ebo-message-id")).decode())
                self.message_drop_handler(message_id, group_id)
            event.acceptProposedAction()
            return
        if event.source() is self:
            super().dropEvent(event)
        else:
            event.ignore()


class SearchBox(QFrame):
    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.setObjectName("searchBox")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(8)
        icon = QLabel()
        icon.setObjectName("searchIcon")
        icon.setPixmap(svg_pixmap("search", "#8FA9FF", 18))
        icon.setFixedWidth(20)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        self.input.setFrame(False)
        layout.addWidget(icon)
        layout.addWidget(self.input, 1)

    def text(self):
        return self.input.text()

    def clear(self):
        self.input.clear()

    def cursorPosition(self):
        return self.input.cursorPosition()

    def blockSignals(self, block):
        return self.input.blockSignals(block)

    def setText(self, text):
        self.input.setText(text)

    def setCursorPosition(self, position):
        self.input.setCursorPosition(position)

    @property
    def textChanged(self):
        return self.input.textChanged

    def paintEvent(self, event):
        # حدود متدرّجة بتتحرك (بتتحدّث مع كل فريم من الخلفية المتحركة)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 14, 14)
        painter.fillPath(path, effects.qcolor("#0E1218", 235))
        focused = self.input.hasFocus()
        painter.setPen(effects.gradient_border_pen(rect, effects.phase(6), 2.2 if focused else 1.6))
        painter.drawPath(path)
        painter.end()


class _StrikeOverlay(QWidget):
    """طبقة فوق محتوى الكارت علشان أنيميشن الإرسال يغطي الكلام."""

    def __init__(self, card):
        super().__init__(card)
        self.card = card
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, event):
        card = self.card
        if not 0 < card._flash < 1:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, card.RADIUS, card.RADIUS)
        card._paint_strike(painter, rect, path, card._flash)
        painter.end()


class MessageCard(QFrame):
    """كارت الرسالة: الضغط عليه بيلصقها، وفيه تعديل وحذف وتمييز.

    بيرسم نفسه: خلفية زجاجية، ولما الماوس يقف عليه حدود متدرّجة بتلف ولمعة
    بتمشي ورا الماوس وجلو أزرق تحته.
    """
    copy_requested = pyqtSignal(int)
    edit_requested = pyqtSignal(int)
    delete_requested = pyqtSignal(int)
    star_toggled = pyqtSignal(int, bool)
    clicked = pyqtSignal(int)
    double_clicked = pyqtSignal(int)
    drag_started = pyqtSignal(int, QPoint)
    drag_moved = pyqtSignal(int, QPoint)
    drag_finished = pyqtSignal(int, QPoint)

    RADIUS = 18

    def __init__(self, message, group_name, parent=None, draggable=False, color="#0046FF"):
        super().__init__(parent)
        self.message_id = message["id"]
        self.draggable = draggable
        self.dragging = False
        self.animations_enabled = True
        self._drag_start_position = None
        self._dragging = False
        self._hover = 0.0
        self._flash = 0.0
        self._ripple_center = QPointF()
        self.starred = bool(message.get("starred"))
        # الماوس على الكارت = إطار كهربا بيرتعش. الرسالة المميزة = شريط أزرق ولمعة بتعدي.
        self._bolt_jitter = None
        self._bolt_tick = 0
        self._star_timer = QTimer(self)
        self._star_timer.setInterval(1000 // effects.FPS)
        self._star_timer.timeout.connect(self._star_tick)
        self.setObjectName("msgCard")
        self.setFixedSize(CARD_MIN_WIDTH + 52, CARD_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(260)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._set_hover)
        self._flash_anim = QVariantAnimation(self)
        self._flash_anim.setDuration(650)
        self._flash_anim.setStartValue(0.0)
        self._flash_anim.setEndValue(1.0)
        self._flash_anim.valueChanged.connect(self._set_flash)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title = QLabel(message["name"])
        title.setObjectName("messageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        title.setWordWrap(True)
        title.setMaximumHeight(46)
        title_row.addWidget(title, 1)

        star_button = QPushButton()
        star_button.setObjectName("starButton")
        star_button.setCheckable(True)
        star_button.setChecked(bool(message.get("starred")))
        star_button.setToolTip("تمييز الرسالة")
        star_button.setIconSize(QSize(15, 15))
        star_icons = (make_icon("bolt", "#C9D1E4", 15), make_icon("bolt", "#FFFFFF", 15))
        star_button.setIcon(star_icons[star_button.isChecked()])

        def on_star(checked, button=star_button):
            button.setIcon(star_icons[bool(checked)])
            self.starred = bool(checked)
            self._sync_star_timer()
            self.update()
            self.star_toggled.emit(self.message_id, checked)

        star_button.toggled.connect(on_star)
        edit_button = IconButton("pencil", "#C9D1E4", "#FFFFFF", size=15)
        edit_button.setObjectName("cardAction")
        edit_button.setToolTip("تعديل الرسالة")
        edit_button.clicked.connect(lambda: self.edit_requested.emit(self.message_id))
        delete_button = IconButton("trash", "#C9D1E4", "#FFFFFF", size=15)
        delete_button.setObjectName("deleteAction")
        delete_button.setToolTip("حذف الرسالة")
        delete_button.clicked.connect(lambda: self.delete_requested.emit(self.message_id))
        # مفيش graphics effect على الزراير: تأثير جوه تأثير (الجلو بتاع الكارت)
        # بيخلي Qt يرسمها في أماكن غلط.
        for button in (star_button, edit_button, delete_button):
            button.setFixedSize(30, 30)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            title_row.addWidget(button)
        layout.addLayout(title_row)

        content = QLabel(message["content"])
        content.setObjectName("messageContent")
        content.setWordWrap(True)
        content.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        content.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        layout.addWidget(content, 1)

        keybind = message.get("keybind")
        if keybind or group_name:
            footer = QHBoxLayout()
            footer.setSpacing(6)
            if keybind:
                keybind_label = QLabel(keybind)
                keybind_label.setObjectName("kbtag")
                footer.addWidget(keybind_label)
            if group_name:
                group_label = QLabel(group_name)
                group_label.setObjectName("kbtag")
                footer.addWidget(group_label)
            footer.addStretch(1)
            layout.addLayout(footer)
        for label in self.findChildren(QLabel):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._strike_overlay = _StrikeOverlay(self)

    # -- الحركة
    def _sync_star_timer(self):
        active = self.starred or self._hover > 0 or self.dragging
        if active and self.isVisible():
            if not self._star_timer.isActive():
                self._star_timer.start()
        else:
            self._star_timer.stop()

    BOLT_POINTS = 170

    def _star_tick(self):
        if not self.animations_enabled:
            return
        if self._hover > 0 or self.dragging:
            self._bolt_tick += 1
            if self._bolt_tick % 2 == 0 or self._bolt_jitter is None:
                self._bolt_jitter = [
                    [random.uniform(-1.0, 1.0) for _ in range(self.BOLT_POINTS)] for _ in range(2)
                ]
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_star_timer()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._sync_star_timer()

    def _bolt_base(self, rect):
        """نقط على محيط الكارت ومعاها اتجاه العمودي (لبرة) علشان نهزّها."""
        key = (round(rect.width()), round(rect.height()))
        if getattr(self, "_bolt_key", None) != key:
            outline = QPainterPath()
            outline.addRoundedRect(rect, self.RADIUS - 2, self.RADIUS - 2)
            points = []
            for i in range(self.BOLT_POINTS):
                t = i / self.BOLT_POINTS
                point = outline.pointAtPercent(t)
                angle = math.radians(outline.angleAtPercent(t))
                # العمودي على اتجاه الخط
                points.append((point.x(), point.y(), math.sin(angle), math.cos(angle)))
            self._bolt_key, self._bolt_points = key, points
        return self._bolt_points

    def _bolt_path(self, base, jitter, amplitude):
        path = QPainterPath()
        for i, (x, y, nx, ny) in enumerate(base):
            offset = jitter[i] * amplitude
            point = QPointF(x + nx * offset, y + ny * offset)
            if i == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        path.closeSubpath()
        return path

    def _paint_electric(self, painter, rect, path, strength):
        """إطار كهربا أزرق بيرتعش (لما الماوس يكون على الكارت)."""
        blue, light, core = effects.ACCENT, "#78A0FF", "#D6E2FF"
        painter.save()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if not self.animations_enabled or self._bolt_jitter is None:
            painter.setPen(QPen(effects.qcolor(light, 220 * strength), 1.6))
            painter.drawPath(path)
            painter.restore()
            return
        base = self._bolt_base(rect.adjusted(3, 3, -3, -3))
        outer = self._bolt_path(base, self._bolt_jitter[0], 2.4)
        inner = self._bolt_path(base, self._bolt_jitter[1], 1.2)
        cap, join = Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
        painter.setPen(QPen(effects.qcolor(blue, 70 * strength), 5.0, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(outer)
        painter.setPen(QPen(effects.qcolor(light, 190 * strength), 1.8, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(outer)
        painter.setPen(QPen(effects.qcolor(core, 230 * strength), 1.1, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(inner)
        painter.restore()

    def _paint_star(self, painter, rect, path):
        """الرسالة المميزة: شريط أزرق على اليمين ولمعة زرقا بتعدي."""
        light = "#78A0FF"
        if self.animations_enabled:
            t = effects.phase(3.2)
            if t < 0.55:
                band = rect.width() * 0.45
                x = rect.left() - band + (rect.width() + band * 2) * (t / 0.55)
                shine = QLinearGradient(QPointF(x, rect.top()), QPointF(x + band, rect.bottom()))
                shine.setColorAt(0.0, effects.qcolor(light, 0))
                shine.setColorAt(0.5, effects.qcolor(light, 42))
                shine.setColorAt(1.0, effects.qcolor(light, 0))
                painter.fillPath(path, QBrush(shine))
        bar = QRectF(rect.right() - 4, rect.top() + 16, 3.2, rect.height() - 32)
        gradient = QLinearGradient(bar.topLeft(), bar.bottomLeft())
        gradient.setColorAt(0, QColor(light))
        gradient.setColorAt(1, QColor(effects.ACCENT))
        bar_path = QPainterPath()
        bar_path.addRoundedRect(bar, 1.6, 1.6)
        painter.fillPath(bar_path, QBrush(gradient))

    def _strike_path(self, start, end, segments, amplitude):
        bolt = QPainterPath(start)
        for i in range(1, segments):
            t = i / segments
            bolt.lineTo(
                start.x() + (end.x() - start.x()) * t + random.uniform(-amplitude, amplitude),
                start.y() + (end.y() - start.y()) * t + random.uniform(-amplitude, amplitude) * 0.4,
            )
        bolt.lineTo(end)
        return bolt

    def _paint_strike(self, painter, rect, path, t):
        """t من 0 لـ 1: البرق أول ربع، وبعدين الكارت بينوّر ويطفي."""
        target = QPointF(self._ripple_center)
        if not rect.contains(target):
            target = rect.center()
        painter.save()
        painter.setClipPath(path)
        if t < 0.25 and int(t * 40) % 3 != 2:  # بيرمش وهو نازل
            start = QPointF(rect.left() + rect.width() * 0.55, rect.top() - 2)
            cap, join = Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
            outer = self._strike_path(start, target, 12, 16)
            inner = self._strike_path(start, target, 12, 6)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(effects.qcolor(effects.ACCENT, 110), 7, Qt.PenStyle.SolidLine, cap, join))
            painter.drawPath(outer)
            painter.setPen(QPen(effects.qcolor("#9DB8FF", 230), 2.4, Qt.PenStyle.SolidLine, cap, join))
            painter.drawPath(outer)
            painter.setPen(QPen(effects.qcolor("#FFFFFF", 240), 1.2, Qt.PenStyle.SolidLine, cap, join))
            painter.drawPath(inner)
            # لمعة مكان الضربة
            hit = QRadialGradient(target, 46)
            hit.setColorAt(0, effects.qcolor("#D6E2FF", 170))
            hit.setColorAt(1, effects.qcolor("#D6E2FF", 0))
            painter.fillPath(path, QBrush(hit))
        painter.restore()
        fill = 0.0 if t < 0.12 else max(0.0, 1 - abs(t - 0.45) / 0.45)
        if fill <= 0:
            return
        glow = QLinearGradient(rect.topLeft(), rect.bottomRight())
        glow.setColorAt(0, effects.qcolor(effects.ACCENT, 250 * fill))
        glow.setColorAt(1, effects.qcolor(effects.ACCENT_2, 250 * fill))
        painter.fillPath(path, QBrush(glow))
        painter.setPen(QPen(effects.qcolor("#9DB8FF", 255 * fill), 1.6))
        painter.drawPath(path)
        font = painter.font()
        font.setPointSize(13)
        font.setBold(True)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        label = "اتبعت"
        icon_size = 18
        gap = 6
        total = metrics.horizontalAdvance(label) + gap + icon_size
        left = rect.center().x() - total / 2
        painter.setOpacity(fill)
        painter.drawPixmap(QPointF(left + total - icon_size, rect.center().y() - icon_size / 2),
                           svg_pixmap("bolt", "#FFFFFF", icon_size))
        painter.setOpacity(1.0)
        painter.setPen(effects.qcolor("#FFFFFF", 255 * fill))
        text_rect = QRectF(left, rect.top(), total - icon_size - gap, rect.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, label)

    def _set_hover(self, value):
        self._hover = value
        self._sync_star_timer()
        self.apply_glow(max(value, 1.0 if self.dragging else 0.0))
        self.update()

    def apply_glow(self, strength):
        """جلو أزرق تحت الكارت. ما بيلمسش تأثير الظهور التدريجي لو شغال."""
        effect = self.graphicsEffect()
        if effect is not None and not isinstance(effect, QGraphicsDropShadowEffect):
            return
        if strength <= 0.02:
            if effect is not None:
                self.setGraphicsEffect(None)
            return
        if effect is None:
            effect = QGraphicsDropShadowEffect(self)
            effect.setOffset(0, 10)
            self.setGraphicsEffect(effect)
        effect.setBlurRadius(48 * strength)
        effect.setColor(effects.qcolor(effects.ACCENT, 170 * strength))

    def set_dragging(self, dragging):
        self.dragging = dragging
        self.apply_glow(1.0 if dragging else self._hover)
        self._sync_star_timer()
        self.update()

    def _set_flash(self, value):
        self._flash = value
        overlay = self._strike_overlay
        if 0 < value < 1:
            if not overlay.isVisible():
                overlay.setGeometry(self.rect())
                overlay.show()
                overlay.raise_()
            overlay.update()
        else:
            overlay.hide()

    def _animate_hover(self, target):
        self._hover_goal = target
        self._hover_anim.stop()
        if not self.animations_enabled:
            self._set_hover(target)
            return
        self._hover_anim.setStartValue(float(self._hover))
        self._hover_anim.setEndValue(float(target))
        self._hover_anim.start()

    def flash_success(self, local_point=None):
        """صاعقة بتنزل من فوق على مكان الضغطة، والكارت ينوّر أزرق ومكتوب عليه اتبعت."""
        self._ripple_center = QPointF(local_point) if local_point is not None else QPointF(self.rect().center())
        self._flash_anim.stop()
        self._flash_anim.start()

    def enterEvent(self, event):
        self._animate_hover(1.0)
        super().enterEvent(event)

    def sync_hover(self, inside_view):
        """ويندوز مش بيبعت دخول/خروج الماوس لما القايمة تتحرك بالسكرول والماوس
        واقف، فنحسبها بنفسنا من مكان الماوس."""
        inside = inside_view and self.rect().contains(self.mapFromGlobal(QCursor.pos()))
        target = 1.0 if inside else 0.0
        if getattr(self, "_hover_goal", None) != target:
            self._animate_hover(target)

    def leaveEvent(self, event):
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, self.RADIUS, self.RADIUS)
        painter.fillPath(path, effects.qcolor("#121720", 175 if not self.dragging else 230))

        hover = max(self._hover, 1.0 if self.dragging else 0.0)
        if hover > 0:
            mouse = self.mapFromGlobal(QCursor.pos())
            glare = QRadialGradient(QPointF(mouse), rect.width() * 0.55)
            glare.setColorAt(0, effects.qcolor("#FFFFFF", 26 * hover))
            glare.setColorAt(1, effects.qcolor("#FFFFFF", 0))
            painter.fillPath(path, QBrush(glare))

        painter.setPen(QPen(effects.qcolor("#FFFFFF", 22), 1))
        painter.drawPath(path)
        if self.starred:
            self._paint_star(painter, rect, path)
        if hover > 0:
            self._paint_electric(painter, rect, path, hover)

        painter.end()

    # -- الماوس (الضغط = لصق، السحب = ترتيب)
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_position = event.position().toPoint()
            self._dragging = False
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start_position is None or not event.buttons() & Qt.MouseButton.LeftButton:
            super().mouseMoveEvent(event)
            return
        if not self._dragging:
            moved = (event.position().toPoint() - self._drag_start_position).manhattanLength()
            if not self.draggable or moved < QApplication.startDragDistance():
                return
            self._dragging = True
            self.drag_started.emit(self.message_id, self._drag_start_position)
        self.drag_moved.emit(self.message_id, event.globalPosition().toPoint())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag_start_position is not None:
            was_dragging = self._dragging
            self._drag_start_position = None
            self._dragging = False
            if was_dragging:
                self.drag_finished.emit(self.message_id, event.globalPosition().toPoint())
            elif self.rect().contains(event.position().toPoint()):
                self._ripple_center = QPointF(event.position())
                self.clicked.emit(self.message_id)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self.message_id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class GroupIconDialog(QDialog):
    """اختيار أيقونة للمجموعة من شبكة أيقونات، أو الرجوع للاختيار التلقائي."""

    COLUMNS = 8

    def __init__(self, parent, group):
        super().__init__(parent)
        self.setWindowTitle("أيقونة المجموعة")
        self.chosen = group.get("icon")
        current = group_icons.icon_for(group)
        auto = group_icons.auto_icon(group.get("name"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        heading = QLabel(f"اختار أيقونة لمجموعة: {group.get('name', '')}")
        heading.setObjectName("settingsHeading")
        layout.addWidget(heading)

        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setSpacing(6)
        grid.setContentsMargins(0, 0, 0, 0)
        for index, key in enumerate(group_icons.ORDER):
            button = QPushButton()
            button.setObjectName("iconChoice")
            button.setCheckable(True)
            button.setChecked(key == current)
            button.setFixedSize(46, 46)
            button.setIcon(QIcon(group_icons.pixmap(key, "#E6EAF2", 20)))
            button.setIconSize(QSize(20, 20))
            button.setToolTip(group_icons.LABELS[key])
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, k=key: self._pick(k))
            grid.addWidget(button, index // self.COLUMNS, index % self.COLUMNS)
        layout.addWidget(grid_widget)

        row = QHBoxLayout()
        auto_button = QPushButton("  تلقائي من الاسم")
        auto_button.setObjectName("secondary")
        auto_button.setIcon(QIcon(group_icons.pixmap(auto, "#8FA9FF", 16)))
        auto_button.setToolTip("البرنامج يختار الأيقونة من اسم المجموعة")
        auto_button.clicked.connect(lambda: self._pick(None))
        row.addWidget(auto_button)
        row.addStretch(1)
        cancel = QPushButton("إلغاء")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        layout.addLayout(row)

    def _pick(self, key):
        self.chosen = key
        self.accept()


class KeybindCaptureDialog(QDialog):
    F_KEYS = {getattr(Qt.Key, f"Key_F{i}"): f"f{i}" for i in range(1, 25)}
    NAME_OVERRIDES = {
        Qt.Key.Key_Return: "enter",
        Qt.Key.Key_Enter: "enter",
        Qt.Key.Key_Backspace: "backspace",
        Qt.Key.Key_Tab: "tab",
        Qt.Key.Key_Escape: "esc",
        Qt.Key.Key_Space: "space",
        Qt.Key.Key_Delete: "delete",
        Qt.Key.Key_Up: "up",
        Qt.Key.Key_Down: "down",
        Qt.Key.Key_Left: "left",
        Qt.Key.Key_Right: "right",
        Qt.Key.Key_Home: "home",
        Qt.Key.Key_End: "end",
        Qt.Key.Key_PageUp: "page up",
        Qt.Key.Key_PageDown: "page down",
        Qt.Key.Key_Insert: "insert",
    }
    MODIFIER_KEYS = {Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr}
    DIGIT_OR_OPERATOR_KEYS = set(range(Qt.Key.Key_0.value, Qt.Key.Key_9.value + 1)) | {
        Qt.Key.Key_Plus.value, Qt.Key.Key_Minus.value, Qt.Key.Key_Asterisk.value,
        Qt.Key.Key_Slash.value, Qt.Key.Key_Period.value,
    }

    def __init__(self, parent=None, listener=None):
        super().__init__(parent)
        self.setWindowTitle("Set Keybind")
        self.combo = ""
        self.listener = listener
        if self.listener:
            self.listener.pause()
        layout = QVBoxLayout(self)
        self.label = QLabel("اضغط تركيبة المفاتيح اللي عايزها، وسيبها")
        layout.addWidget(self.label)
        btns = QHBoxLayout()
        clear = QPushButton("Clear")
        clear.clicked.connect(self._clear)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        btns.addWidget(clear)
        btns.addWidget(cancel)
        layout.addLayout(btns)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _clear(self):
        self.combo = ""
        self.label.setText("اضغط تركيبة المفاتيح اللي عايزها، وسيبها")

    def _key_name(self, key):
        if key in self.NAME_OVERRIDES:
            return self.NAME_OVERRIDES[key]
        if key in self.F_KEYS:
            return self.F_KEYS[key]
        if Qt.Key.Key_A.value <= key <= Qt.Key.Key_Z.value:
            return chr(key).lower()
        return None

    def _modifier_parts(self, mods):
        parts = []
        if mods & Qt.KeyboardModifier.ControlModifier:
            parts.append("ctrl")
        if mods & Qt.KeyboardModifier.AltModifier:
            parts.append("alt")
        if mods & Qt.KeyboardModifier.ShiftModifier:
            parts.append("shift")
        if mods & Qt.KeyboardModifier.MetaModifier:
            parts.append("windows")
        return parts

    def event(self, event):
        if event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.keyPressEvent(event)
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key in self.MODIFIER_KEYS:
            return
        parts = self._modifier_parts(event.modifiers())
        if key in self.DIGIT_OR_OPERATOR_KEYS:
            scan = event.nativeScanCode()
            is_keypad = bool(event.modifiers() & Qt.KeyboardModifier.KeypadModifier)
            name = f"scan:{scan}"
            suffix = " (نمباد)" if is_keypad else " (الصف العلوي)"
        else:
            name = self._key_name(key)
            suffix = ""
        if not name:
            return
        parts.append(name)
        self.combo = "+".join(parts)
        self.label.setText(self.combo + suffix)

    def keyReleaseEvent(self, event):
        if self.combo:
            self.accept()

    def done(self, result):
        if self.listener:
            self.listener.resume()
            self.listener = None
        super().done(result)


class MessageEditorDialog(QDialog):
    def __init__(self, parent=None, name="", content="", keybind=None):
        super().__init__(parent)
        self.setWindowTitle("Message")
        self.resize(460, 400)
        self.keybind = keybind
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Name"))
        self.name_edit = QLineEdit(name)
        layout.addWidget(self.name_edit)
        layout.addWidget(QLabel("Content"))
        self.content_edit = QTextEdit()
        self.content_edit.setPlainText(content)
        self.content_edit.setMinimumHeight(160)
        layout.addWidget(self.content_edit)

        kb_row = QHBoxLayout()
        self.kb_label = QLabel(keybind or "No keybind")
        kb_btn = QPushButton("Set Keybind")
        kb_btn.clicked.connect(self._set_keybind)
        kb_row.addWidget(self.kb_label, 1)
        kb_row.addWidget(kb_btn)
        layout.addLayout(kb_row)

        btns = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setObjectName("primary")
        save.clicked.connect(self.accept)
        btns.addWidget(cancel)
        btns.addWidget(save)
        layout.addLayout(btns)

    def _set_keybind(self):
        dlg = KeybindCaptureDialog(self, listener=self.parent().listener)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.combo:
            self.keybind = dlg.combo
            self.kb_label.setText(dlg.combo)

    def values(self):
        return self.name_edit.text().strip(), self.content_edit.toPlainText(), self.keybind


def relative_time_ar(ms):
    seconds = max(0, (time.time() * 1000 - ms) / 1000)
    if seconds < 45:
        return "الآن"
    if seconds < 3600:
        return f"{max(1, int(seconds // 60))} د"
    if seconds < 86400:
        return f"{int(seconds // 3600)} س"
    return f"{int(seconds // 86400)} ي"


class SettingsDialog(QDialog):
    _signed_in = pyqtSignal(object, object)

    def __init__(self, parent, store, on_change, sync=None):
        super().__init__(parent)
        self.setWindowTitle("الإعدادات")
        self.resize(560, 640)
        self.store = store
        self.on_change = on_change
        self.sync = sync
        self._flow = None
        self._signed_in.connect(self._on_signed_in)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 14)
        outer.setSpacing(10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 18, 20, 8)
        layout.setSpacing(8)
        scroll.setWidget(page)
        outer.addWidget(scroll, 1)

        # ---- الاختصارات
        card = self._section(layout, "الاختصارات")
        row = QHBoxLayout()
        row.addWidget(QLabel("اختصار إظهار وإخفاء النافذة"))
        row.addStretch(1)
        self.toggle_btn = QPushButton(store.get_setting("toggle_window_keybind") or "غير محدد")
        self.toggle_btn.setObjectName("secondary")
        self.toggle_btn.clicked.connect(self._set_toggle)
        row.addWidget(self.toggle_btn)
        card.addLayout(row)

        # ---- المزامنة
        card = self._section(layout, "المزامنة")
        hint = QLabel("رسايلك بتتزامن بين أجهزتك. اختار المكان اللي هتتحفظ فيه:")
        hint.setObjectName("pageSubtitle")
        hint.setWordWrap(True)
        card.addWidget(hint)
        segments = QHBoxLayout()
        segments.setSpacing(6)
        self._provider_buttons = {}
        for key, label in (("google", "جوجل درايف"), ("github", "جيت هب"), ("", "بدون مزامنة")):
            button = QPushButton(label)
            button.setObjectName("segment")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, k=key: self._choose_provider(k))
            segments.addWidget(button)
            self._provider_buttons[key] = button
        card.addLayout(segments)

        # جوجل
        self.google_panel = QWidget()
        google = QVBoxLayout(self.google_panel)
        google.setContentsMargins(0, 6, 0, 0)
        google.setSpacing(8)
        google_hint = QLabel("البرنامج بيحفظ ملف واحد في فولدر مخفي خاص بيه جوه الدرايف بتاعك، ومايقدرش يشوف أي ملف تاني.")
        google_hint.setObjectName("pageSubtitle")
        google_hint.setWordWrap(True)
        google.addWidget(google_hint)
        self.google_account = QLabel("")
        self.google_account.setWordWrap(True)
        google.addWidget(self.google_account)
        google_buttons = QHBoxLayout()
        self.google_sign_btn = QPushButton("تسجيل الدخول بجوجل")
        self.google_sign_btn.clicked.connect(self._google_sign_in)
        self.google_out_btn = QPushButton("تسجيل الخروج")
        self.google_out_btn.setObjectName("secondary")
        self.google_out_btn.clicked.connect(self._google_sign_out)
        google_buttons.addWidget(self.google_sign_btn)
        google_buttons.addWidget(self.google_out_btn)
        google_buttons.addStretch(1)
        google.addLayout(google_buttons)
        card.addWidget(self.google_panel)

        # جيت هب
        self.github_panel = QWidget()
        github = QVBoxLayout(self.github_panel)
        github.setContentsMargins(0, 6, 0, 0)
        github.setSpacing(6)
        github_hint = QLabel("بياناتك بتتخزن في مستودع خاص عندك على جيت هب.")
        github_hint.setObjectName("pageSubtitle")
        github_hint.setWordWrap(True)
        github.addWidget(github_hint)
        github.addWidget(QLabel("اسم المستودع"))
        self.repo_edit = QLineEdit(store.get_setting("sync_repo") or "")
        self.repo_edit.setPlaceholderText("username/repo-name")
        self.repo_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        github.addWidget(self.repo_edit)
        github.addWidget(QLabel("التوكن"))
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        has_token = bool(load_token(store))
        self.token_edit.setPlaceholderText(
            "محفوظ — اتركه فاضي للإبقاء عليه" if has_token else "github_pat_... (Contents: Read and write)"
        )
        github.addWidget(self.token_edit)
        github_buttons = QHBoxLayout()
        self.connect_btn = QPushButton("حفظ واختبار الاتصال")
        self.connect_btn.clicked.connect(self._connect)
        github_buttons.addWidget(self.connect_btn)
        github_buttons.addStretch(1)
        github.addLayout(github_buttons)
        card.addWidget(self.github_panel)

        sync_row = QHBoxLayout()
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        sync_row.addWidget(self.status_label, 1)
        self.sync_btn = QPushButton("مزامنة الآن")
        self.sync_btn.setObjectName("secondary")
        self.sync_btn.clicked.connect(self._sync_now)
        sync_row.addWidget(self.sync_btn)
        card.addLayout(sync_row)

        # ---- النسخ الاحتياطي
        card = self._section(layout, "النسخ الاحتياطي")
        backup_hint = QLabel("احفظ نسخة من كل رسايلك في ملف، أو رجّعها، أو انقل رسايلك من برنامج ديتو وإليه.")
        backup_hint.setObjectName("pageSubtitle")
        backup_hint.setWordWrap(True)
        card.addWidget(backup_hint)
        for buttons in (
            (("تصدير نسخة", "database", "_export_messages"),
             ("استرجاع نسخة", "folder", "_import_messages")),
            (("استيراد من ديتو", "plus", "_import_ditto"),
             ("تصدير لديتو", "export", "_export_ditto")),
        ):
            backup_row = QHBoxLayout()
            backup_row.setSpacing(8)
            for text, icon, handler in buttons:
                button = QPushButton("  " + text)
                button.setObjectName("secondary")
                button.setIcon(make_icon(icon, "#8FA9FF", 16))
                button.clicked.connect(lambda _=False, h=handler: getattr(self.parent(), h)())
                backup_row.addWidget(button)
            card.addLayout(backup_row)

        # ---- التشغيل
        if autostart.supported():
            card = self._section(layout, "التشغيل")
            self.autostart_check = QCheckBox("افتح البرنامج مع ويندوز")
            self.autostart_check.setChecked(autostart.is_enabled())
            self.autostart_check.toggled.connect(self._set_autostart)
            card.addWidget(self.autostart_check)

        # ---- الشكل
        card = self._section(layout, "الشكل")
        self.animations_check = QCheckBox("تشغيل الأنيميشن والخلفية المتحركة")
        self.animations_check.setChecked(store.get_setting("ui_animations") != "0")
        self.animations_check.toggled.connect(self._set_animations)
        card.addWidget(self.animations_check)
        anim_hint = QLabel("لو الجهاز ضعيف أو البرنامج تقيل، اقفلها.")
        anim_hint.setObjectName("pageSubtitle")
        card.addWidget(anim_hint)

        # ---- التحديثات
        card = self._section(layout, "التحديثات")
        update_row = QHBoxLayout()
        update_row.addWidget(QLabel(f"النسخة الحالية: {__version__}"))
        update_row.addStretch(1)
        self.update_btn = QPushButton("التحقق من التحديثات")
        self.update_btn.setObjectName("secondary")
        self.update_btn.clicked.connect(self._check_updates)
        update_row.addWidget(self.update_btn)
        card.addLayout(update_row)
        self.update_label = QLabel("")
        self.update_label.setWordWrap(True)
        self.update_label.hide()
        card.addWidget(self.update_label)
        layout.addStretch(1)

        close_row = QHBoxLayout()
        close_row.setContentsMargins(20, 0, 20, 0)
        close_row.addStretch(1)
        close_btn = QPushButton("إغلاق")
        close_btn.setMinimumWidth(120)
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        outer.addLayout(close_row)

        self._provider = self.sync.provider() if self.sync is not None else ""
        self._refresh_sync_ui()

    def _section(self, layout, title):
        heading = QLabel(title)
        heading.setObjectName("settingsHeading")
        layout.addWidget(heading)
        frame = QFrame()
        frame.setObjectName("settingsCard")
        inner = QVBoxLayout(frame)
        inner.setContentsMargins(16, 12, 16, 12)
        inner.setSpacing(8)
        layout.addWidget(frame)
        return inner

    def done(self, result):
        if self._flow is not None:
            self._flow.cancel()
        super().done(result)

    # -- المزامنة
    def _refresh_sync_ui(self):
        for key, button in self._provider_buttons.items():
            button.setChecked(key == self._provider)
        self.google_panel.setVisible(self._provider == "google")
        self.github_panel.setVisible(self._provider == "github")
        signed = bool(gdrive.load_refresh_token(self.store)) if self._provider == "google" else False
        email = self.store.get_setting("sync_google_email") or ""
        if self._flow is not None:
            self.google_account.setText("كمّل تسجيل الدخول في المتصفح...")
            self.google_sign_btn.setText("إلغاء")
        elif signed:
            self.google_account.setText(f"متصل بحساب:\n{email}" if email else "متصل بحساب جوجل ✓")
            self.google_sign_btn.setText("تغيير الحساب")
        else:
            self.google_account.setText("مش مسجل دخول")
            self.google_sign_btn.setText("تسجيل الدخول بجوجل")
        self.google_out_btn.setVisible(signed and self._flow is None)
        self.sync_btn.setVisible(self._provider != "")

    def _choose_provider(self, key):
        if key == self._provider:
            self._refresh_sync_ui()
            return
        self._provider = key
        if self.sync is not None:
            self.sync.reset_progress()
        self.store.set_setting("sync_provider", key or "none")
        self._say("")
        self._refresh_sync_ui()
        self.on_change()
        if self.sync is not None and self.sync.configured():
            self.sync.sync_now("setup")

    def _google_sign_in(self):
        if self._flow is not None:
            self._flow.cancel()
            return
        if not gdrive.available():
            self._say("إعدادات جوجل مش موجودة في النسخة دي من البرنامج", ok=False)
            return
        flow = gdrive.SignInFlow()
        self._flow = flow
        self._say("فتحنا صفحة جوجل في المتصفح، اختار حسابك ووافق.")
        self._refresh_sync_ui()

        def work():
            try:
                self._signed_in.emit(flow.run(), None)
            except Exception as error:  # noqa: BLE001
                self._signed_in.emit(None, error)

        threading.Thread(target=work, daemon=True).start()

    def _on_signed_in(self, result, error):
        self._flow = None
        if error is not None:
            self._say(str(error), ok=False)
            self._refresh_sync_ui()
            return
        old = gdrive.load_refresh_token(self.store)
        previous_email = self.store.get_setting("sync_google_email") or ""
        secure = gdrive.save_refresh_token(self.store, result["refresh_token"])
        self.store.set_setting("sync_google_email", result["email"])
        if old and old != result["refresh_token"]:
            threading.Thread(target=gdrive.revoke, args=(old,), daemon=True).start()
        if self.sync is not None and result["email"] != previous_email:
            self.sync.reset_progress()
        message = "تم تسجيل الدخول ✓"
        if not secure:
            message += "\nمخزن كلمات السر مش متاح، فالدخول اتحفظ محليًا."
        self._say(message)
        self._refresh_sync_ui()
        self.on_change()
        if self.sync is not None:
            self.sync.sync_now("setup")

    def _google_sign_out(self):
        answer = QMessageBox.question(
            self, "تسجيل الخروج",
            "هتوقف المزامنة مع جوجل على الجهاز ده. رسايلك هتفضل موجودة هنا وفي الدرايف.\nتكمل؟",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        token = gdrive.clear_refresh_token(self.store)
        threading.Thread(target=gdrive.revoke, args=(token,), daemon=True).start()
        self.store.set_setting("sync_google_email", None)
        if self.sync is not None:
            self.sync.reset_progress()
        self._say("تم تسجيل الخروج")
        self._refresh_sync_ui()
        self.on_change()

    def _say(self, text, ok=True):
        self.status_label.setStyleSheet("color: %s;" % ("#34D399" if ok else "#F87171"))
        self.status_label.setText(text)

    def _connect(self):
        repo = self.repo_edit.text().strip()
        if repo.count("/") != 1 or not all(repo.split("/")):
            self._say("اكتب اسم المستودع بصيغة username/repo", ok=False)
            return
        token = self.token_edit.text().strip() or load_token(self.store)
        if not token:
            self._say("ضيف التوكن الأول", ok=False)
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            info = GitHubBackend(repo, token, timeout=15).check()
        except SyncError as error:
            self._say(str(error), ok=False)
            return
        finally:
            QApplication.restoreOverrideCursor()
        if not info["private"]:
            self._say("المستودع ده عام (Public)! حوّله لـ Private الأول علشان بياناتك ما تتشافش.", ok=False)
            return
        if not info["can_push"]:
            self._say("التوكن للقراءة بس، محتاج صلاحية Contents: Read and write.", ok=False)
            return
        if (self.store.get_setting("sync_repo") or "") != repo and self.sync is not None:
            self.sync.reset_progress()
        self.store.set_setting("sync_repo", repo)
        self.store.set_setting("sync_provider", "github")
        message = f"تم الاتصال بـ {info['name']} ✓"
        if self.token_edit.text().strip():
            if not save_token(self.store, token):
                message += "\nمكتبة keyring مش متثبتة، فالتوكن اتحفظ محليًا. الأفضل: pip install keyring ثم أدخله تاني."
            self.token_edit.clear()
            self.token_edit.setPlaceholderText("محفوظ — اتركه فاضي للإبقاء عليه")
        self._say(message)
        self.on_change()
        if self.sync is not None:
            self.sync.sync_now("setup")

    def _check_updates(self):
        updates = getattr(self.parent(), "updates", None)
        if updates is None:
            return
        self.update_btn.setEnabled(False)
        self.update_label.setStyleSheet("")
        self.update_label.setText("جاري التحقق...")
        self.update_label.show()
        updates.check_finished.connect(self._on_update_checked)
        updates.check(manual=True)

    def _on_update_checked(self, tag, error):
        updates = getattr(self.parent(), "updates", None)
        if updates is not None:
            try:
                updates.check_finished.disconnect(self._on_update_checked)
            except TypeError:
                pass
        self.update_btn.setEnabled(True)
        if error:
            self.update_label.setStyleSheet("color: #F87171;")
            self.update_label.setText(f"تعذر التحقق من التحديثات: {error}")
        elif tag and updater.is_newer(tag):
            self.update_label.setStyleSheet("color: #FBBF24;")
            self.update_label.setText(f"نسخة {tag} متاحة")
        else:
            self.update_label.setStyleSheet("color: #34D399;")
            self.update_label.setText("انت على آخر نسخة ✓")

    def _sync_now(self):
        if self.sync is None or not self.sync.configured():
            self._say("سجّل دخول بجوجل أو اضبط جيت هب الأول", ok=False)
            return
        self.sync.sync_now("manual")
        self._say("بدأت المزامنة، تابع الحالة في أسفل القائمة الجانبية.")

    def _set_autostart(self, enabled):
        try:
            autostart.set_enabled(enabled)
        except OSError as error:
            self.autostart_check.blockSignals(True)
            self.autostart_check.setChecked(not enabled)
            self.autostart_check.blockSignals(False)
            QMessageBox.warning(self, "التشغيل مع ويندوز", "معرفتش أغيّر الإعداد:\n" + str(error))

    def _set_animations(self, enabled):
        self.store.set_setting("ui_animations", "1" if enabled else "0")
        parent = self.parent()
        if hasattr(parent, "set_animations_enabled"):
            parent.set_animations_enabled(enabled)

    def _set_toggle(self):
        dialog = KeybindCaptureDialog(self, listener=self.parent().listener)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.combo:
            self.parent()._resolve_keybind_conflict(
                dialog.combo, exclude_setting_key="toggle_window_keybind"
            )
            self.store.set_setting("toggle_window_keybind", dialog.combo)
            self.toggle_btn.setText(dialog.combo)
            self.on_change()


class MainWindow(QMainWindow):


    def _do_paste_hidden(self, content, strike=False):
        was_visible = self.isVisible()
        self.hide()
        delay = 180 if was_visible else 0
        QTimer.singleShot(delay, lambda: self._do_paste(content, strike))


    def _on_search_changed(self, text):
        converted = normalize_digits(text)
        if converted != text:
            cursor_pos = self.search_input.cursorPosition()
            self.search_input.blockSignals(True)
            self.search_input.setText(converted)
            self.search_input.blockSignals(False)
            self.search_input.setCursorPosition(cursor_pos)
        self._main_search_timer.start()


    def _build_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(load_app_icon())
        menu = QMenu()
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show_and_raise)
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._quit)
        menu.addAction(show_action)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.toggle_visible() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        self.tray.show()

    def _quit(self):
        from PyQt6.QtWidgets import QApplication
        QApplication.instance().quit()

    def toggle_visible(self):
        if self.isVisible() and not self.isMinimized():
            self.hide()
        else:
            self.show_and_raise()

    def show_and_raise(self):
        if not self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint:
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.show()
        self.raise_()
        self.activateWindow()


    def _group_context_menu(self, pos):
        item = self.group_list.itemAt(pos)
        if not item:
            return
        gid = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu()
        rename = menu.addAction("تغيير الاسم")
        change_icon = menu.addAction("تغيير الأيقونة")
        menu.addSeparator()
        delete = menu.addAction("حذف المجموعة")
        action = menu.exec(self.group_list.mapToGlobal(pos))
        if action == rename:
            self._rename_group(item, gid)
        elif action == change_icon:
            self._change_group_icon(gid)
        elif action == delete:
            self._delete_group(gid)

    def _change_group_icon(self, gid):
        group = next((g for g in self.store.list_groups() if g["id"] == gid), None)
        if group is None:
            return
        dialog = GroupIconDialog(self, group)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.store.set_group_icon(gid, dialog.chosen)
        self._refresh_groups()
        self.sync.schedule()


    def _delete_group(self, gid):
        if QMessageBox.question(self, "Delete group", "Delete this group and its messages?") == QMessageBox.StandardButton.Yes:
            self.store.delete_group(gid)
            if self.current_group_id == gid:
                self.current_group_id = None
            self._refresh_groups()
            self._refresh_messages()
            self.refresh_bindings_cb()

    def _groups_reordered(self, *args):
        ids = [self.group_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.group_list.count())]
        self.store.reorder_groups(ids)


    def _message_context_menu(self, pos):
        item = self.msg_list.itemAt(pos)
        if not item:
            return
        mid = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu()
        edit = menu.addAction("Edit")
        delete = menu.addAction("Delete")
        action = menu.exec(self.msg_list.mapToGlobal(pos))
        if action == edit:
            self._message_edit(item)
        elif action == delete:
            if QMessageBox.question(self, "Delete message", "Delete this message?") == QMessageBox.StandardButton.Yes:
                self.store.delete_message(mid)
                self._refresh_groups()
                self._refresh_messages()
                self.refresh_bindings_cb()


    def _handle_message_dropped_on_group(self, message_id, group_id):
        if group_id == self.current_group_id:
            return
        self.store.move_message(message_id, group_id)
        self._refresh_groups()
        self._refresh_messages_animated()

    def _message_clicked(self, item):
        self._message_clicked_id(item.data(Qt.ItemDataRole.UserRole))

    def _message_clicked_id(self, mid):
        msg = next((m for m in self.store.list_all_messages() if m["id"] == mid), None)
        if msg and msg["flagged"]:
            self.store.set_flagged(mid, 0)
        card = next((c for c in self._card_widgets() if c.message_id == mid), None)
        if card is not None and self.animations_enabled and self.isVisible():
            # الكارت ينوّر أخضر لحظة قبل ما الشباك يستخبى ويلصق
            card.flash_success(card._ripple_center)
            QTimer.singleShot(230, lambda: self.paste_message_by_id(mid))
        else:
            self.paste_message_by_id(mid)
        if msg and msg["flagged"]:
            QTimer.singleShot(600, self._refresh_messages)

    def _resolve_keybind_conflict(self, keybind, exclude_message_id=None, exclude_setting_key=None):
        if not keybind:
            return
        for m in self.store.list_all_messages():
            if m["id"] == exclude_message_id:
                continue
            if m["keybind"] == keybind:
                self.store.set_keybind(m["id"], None)
                self.store.set_flagged(m["id"], 1)
        setting_labels = {
            "toggle_window_keybind": "فتح/إخفاء النافذة",
            "backspace_keybind": "Backspace",
            "numpad_enter_keybind": "Numpad Enter",
            "next_field_keybind": "الحقل التالي",
        }
        for key, label in setting_labels.items():
            if key == exclude_setting_key:
                continue
            if self.store.get_setting(key) == keybind:
                self.store.set_setting(key, "")
                QMessageBox.information(self, "تعارض اختصار", f'الاختصار ده كان متسجل لـ"{label}" في الإعدادات، اتشال منه.')

    def paste_message_by_id(self, mid, strike=True):
        """strike: إطار خانة الكتابة بيتكهرب (بالكيبايند أو بالضغط على الرسالة)."""
        all_msgs = self.store.list_all_messages()
        msg = next((m for m in all_msgs if m["id"] == mid), None)
        if not msg:
            return
        self._do_paste_hidden(msg["content"], strike)

    def _do_paste(self, content, strike=False):
        try:
            inputsim.paste_text(content)
        except Exception as e:
            show_error_dialog(self, "Paste failed", str(e))
            return
        if strike and self.animations_enabled:
            try:
                # بعد اللصق: البرق بيظهر لما خانة الكتابة تخلص تكبر
                caret_strike.strike_after_paste()
            except Exception as e:  # noqa: BLE001
                print(f"[ebo-clipboard] caret strike failed: {e}")

    def simulate_backspace(self):
        try:
            inputsim.simulate_backspace()
        except Exception as e:
            show_error_dialog(self, "Backspace failed", str(e))

    def simulate_numpad_enter(self):
        try:
            inputsim.simulate_numpad_enter()
        except Exception as e:
            show_error_dialog(self, "Numpad Enter failed", str(e))

    def _open_settings(self):
        dlg = SettingsDialog(self, self.store, self._on_settings_changed, self.sync)
        dlg.exec()

    def _on_settings_changed(self):
        self.refresh_bindings_cb()
        self._refresh_groups()
        self._update_sync_footer()

    # ---------- المزامنة ----------
    def _sync_clicked(self):
        if not self.sync.configured():
            self._open_settings()
        else:
            self.sync.sync_now("manual")

    def _update_sync_footer(self):
        state = self.sync.state
        message = self.sync.message
        configured = self.sync.configured()
        account = self.sync.account_name() if configured else ""
        if not configured:
            title, detail, tone = "حساب محلي", "المزامنة مش مفعّلة — اضغط ⟳ لتفعيلها", "off"
        elif state == "syncing":
            title, detail, tone = account, "جاري المزامنة...", "syncing"
        elif state == "error":
            title, detail, tone = account, "فشلت المزامنة", "error"
        elif state == "offline":
            title, detail, tone = account, "غير متصل حاليًا", "syncing"
        elif state == "ok" and message:
            title, detail, tone = account, message, "ok"
        else:
            last = self.sync.last_sync_ms()
            detail = f"آخر مزامنة: {relative_time_ar(last)}" if last else "جاهزة للمزامنة"
            title, tone = account, "ok"
        self.sync_title_label.setText(title)
        self.sync_title_label.setToolTip(self.sync.account_detail() if configured else title)
        self.sync_detail_label.setText(detail)
        self.sync_detail_label.setToolTip(message if message != detail else "")
        self.sync_detail_label.setProperty("state", tone)
        self.sync_detail_label.style().unpolish(self.sync_detail_label)
        self.sync_detail_label.style().polish(self.sync_detail_label)
        self.sync_dot.set_state(state if configured else "off")
        self.sync_button.set_spinning(state == "syncing")

    def _on_remote_data(self):
        if self._drag is not None:
            QTimer.singleShot(800, self._on_remote_data)
            return
        self._refresh_groups()
        self._refresh_messages()
        self.refresh_bindings_cb()
        self._refresh_messages()

    def __init__(self, store, listener):
        super().__init__()
        load_app_fonts()
        self._window_themer = effects.install_window_themer(QApplication.instance())
        self.store = store
        self.listener = listener
        self.refresh_bindings_cb = lambda: None
        self.animations_enabled = store.get_setting("ui_animations") != "0"
        self.current_group_id = None
        self._message_rows = []
        self._message_rows_group_id = None
        self._card_animations = {}
        self._enter_animations = []
        self._drag = None
        self._drag_timer = QTimer(self)
        self._drag_timer.setInterval(25)
        self._drag_timer.timeout.connect(self._drag_autoscroll)
        self._main_search_timer = QTimer(self)
        self._main_search_timer.setSingleShot(True)
        self._main_search_timer.setInterval(SEARCH_DEBOUNCE_MS)
        self._main_search_timer.timeout.connect(self._apply_search)
        self._window_settings = QSettings("ClipMaster", "ClipMaster")
        self._window_size_save_timer = QTimer(self)
        self._window_size_save_timer.setSingleShot(True)
        self._window_size_save_timer.setInterval(300)
        self._window_size_save_timer.timeout.connect(self._save_window_size)

        self.setWindowTitle("ebo clipboard")
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen is not None else QRect(0, 0, 1536, 864)
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        saved_size = self._window_settings.value("window/size")
        if isinstance(saved_size, QSize) and saved_size.isValid():
            self.resize(saved_size)
        else:
            self.resize(
                max(WINDOW_MIN_WIDTH, int(available.width() * WINDOW_WIDTH_RATIO)),
                max(WINDOW_MIN_HEIGHT, int(available.height() * WINDOW_HEIGHT_RATIO)),
            )
        self.move(available.center() - self.rect().center())
        self.setStyleSheet(STYLE)
        self.setWindowIcon(load_app_icon())

        central = effects.NetworkBackground()
        central.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.background = central
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(270)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 0, 14, 14)
        sidebar_layout.setSpacing(12)

        sidebar_header = QFrame()
        sidebar_header.setObjectName("sidebarHeader")
        brand_layout = QHBoxLayout(sidebar_header)
        brand_layout.setContentsMargins(0, 16, 0, 16)
        brand_layout.setSpacing(10)
        self.logo = effects.LogoWidget(load_brand_pixmap(112), 54)
        brand_layout.addWidget(self.logo)
        brand = QLabel('ebo <span style="color:#3B6BFF;">clipboard</span>')
        brand.setObjectName("appTitle")
        brand.setTextFormat(Qt.TextFormat.RichText)
        brand_layout.addWidget(brand, 1)
        sidebar_layout.addWidget(sidebar_header)

        groups_heading = QLabel("المجموعات")
        groups_heading.setObjectName("sectionheading")
        groups_heading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        sidebar_layout.addWidget(groups_heading)

        self.group_list = GroupListWidget()
        self.group_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.group_list.verticalScrollBar().setSingleStep(36)
        self.group_list.setObjectName("groupList")
        self.group_list.setIconSize(QSize(12, 12))
        self.group_list.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.group_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.group_list.setStyleSheet("QListWidget { direction: rtl; } QScrollBar:vertical { subcontrol-position: top right; }")
        self.group_list.message_drop_handler = self._handle_message_dropped_on_group
        self.group_list.currentItemChanged.connect(self._group_selected)
        self.group_list.model().rowsMoved.connect(self._groups_reordered)
        self.group_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.group_list.customContextMenuRequested.connect(self._group_context_menu)
        sidebar_layout.addWidget(self.group_list, 1)

        self.add_group_button = QPushButton("  مجموعة جديدة")
        self.add_group_button.setIcon(make_icon("plus", "#8FA9FF", 16))
        self.add_group_button.setObjectName("addGroupButton")
        self.add_group_button.setFixedHeight(44)
        self.add_group_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_group_button.clicked.connect(self._add_group)
        sidebar_layout.addWidget(self.add_group_button)

        sidebar_footer = QFrame()
        sidebar_footer.setObjectName("sidebarFooter")
        footer_layout = QHBoxLayout(sidebar_footer)
        footer_layout.setContentsMargins(8, 8, 8, 8)
        footer_layout.setSpacing(6)
        self.sync_dot = effects.PulseDot()
        footer_layout.addWidget(self.sync_dot)

        local_status_layout = QVBoxLayout()
        local_status_layout.setContentsMargins(0, 0, 0, 0)
        local_status_layout.setSpacing(0)
        self.sync_title_label = QLabel("حساب محلي")
        self.sync_title_label.setObjectName("localStatus")
        self.sync_title_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        self.sync_title_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.sync_detail_label = QLabel("البيانات محفوظة على هذا الجهاز")
        self.sync_detail_label.setObjectName("localStatusDetail")
        self.sync_detail_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        self.sync_detail_label.setWordWrap(False)
        self.sync_detail_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        local_status_layout.addWidget(self.sync_title_label)
        local_status_layout.addWidget(self.sync_detail_label)
        footer_layout.addLayout(local_status_layout, 1)

        self.sync_button = effects.SpinIconButton(svg_pixmap("refresh", "#E6EAF2", 17), mode="spin")
        self.sync_button.setToolTip("مزامنة الآن")
        self.sync_button.clicked.connect(self._sync_clicked)
        footer_layout.addWidget(self.sync_button)
        settings_button = effects.SpinIconButton(svg_pixmap("settings", "#E6EAF2", 17), mode="hover")
        settings_button.setToolTip("الإعدادات")
        settings_button.clicked.connect(self._open_settings)
        footer_layout.addWidget(settings_button)
        sidebar_layout.addWidget(sidebar_footer)

        main_panel = QWidget()
        main_panel.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        main_layout = QVBoxLayout(main_panel)
        main_layout.setContentsMargins(28, 24, 20, 18)
        main_layout.setSpacing(18)

        header = QHBoxLayout()
        header.setSpacing(12)
        page_heading = QVBoxLayout()
        page_heading.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        self.messages_heading = QLabel("جميع الرسائل")
        self.messages_heading.setObjectName("pageTitle")
        self.messages_heading.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.message_count_label = QLabel("0 رسالة")
        self.message_count_label.setObjectName("messageCount")
        title_row.addWidget(self.messages_heading)
        title_row.addWidget(self.message_count_label)
        title_row.addStretch(1)
        page_heading.addLayout(title_row)
        self.messages_subtitle = QLabel("")
        self.messages_subtitle.setObjectName("pageSubtitle")
        self.messages_subtitle.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.messages_subtitle.setVisible(False)
        subtitle_row = QHBoxLayout()
        subtitle_row.addWidget(self.messages_subtitle)
        subtitle_row.addStretch(1)
        page_heading.addLayout(subtitle_row)
        header.addLayout(page_heading, 0)
        header.addSpacing(18)

        self.search_input = SearchBox("ابحث في رسايلك...   Ctrl+F")
        self.search_input.setFixedHeight(46)
        self.search_input.setMinimumWidth(220)
        self.search_input.textChanged.connect(self._on_search_changed)
        header.addWidget(self.search_input, 1)
        header.addSpacing(18)

        add_message_button = QPushButton("  إضافة رسالة")
        add_message_button.setObjectName("addMessage")
        add_message_button.setIcon(make_icon("plus", "#FFFFFF", 18))
        add_message_button.setIconSize(QSize(18, 18))
        add_message_button.setFixedHeight(46)
        add_message_button.setCursor(Qt.CursorShape.PointingHandCursor)
        add_message_button.clicked.connect(self._add_message)
        header.addWidget(add_message_button)
        main_layout.addLayout(header)

        self.empty_state = QFrame()
        self.empty_state.setObjectName("emptyState")
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(0, 28, 0, 28)
        empty_layout.setSpacing(8)
        empty_layout.addStretch(1)
        empty_icon = QLabel("▤")
        empty_icon.setObjectName("emptyIcon")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setFixedSize(68, 68)
        empty_layout.addWidget(empty_icon, 0, Qt.AlignmentFlag.AlignHCenter)
        empty_title = QLabel("لا توجد رسائل في هذه المجموعة")
        empty_title.setObjectName("emptyTitle")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_title)
        empty_description = QLabel("أضف رسالة جديدة لتظهر هنا")
        empty_description.setObjectName("emptyDescription")
        empty_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_description)
        empty_add_button = QPushButton("  إضافة رسالة")
        empty_add_button.setIcon(make_icon("plus", "#FFFFFF", 16))
        empty_add_button.setObjectName("addMessage")
        empty_add_button.clicked.connect(self._add_message)
        empty_layout.addWidget(empty_add_button, 0, Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addStretch(1)
        main_layout.addWidget(self.empty_state, 1)

        self.msg_list = MessageListWidget()
        self.msg_list.setObjectName("msgList")
        self.msg_list.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.msg_list.setViewMode(QListView.ViewMode.IconMode)
        self.msg_list.setFlow(QListView.Flow.LeftToRight)
        self.msg_list.setWrapping(True)
        self.msg_list.setResizeMode(QListView.ResizeMode.Adjust)
        self.msg_list.setMovement(QListView.Movement.Snap)
        self.msg_list.setGridSize(QSize(380, 250))
        self.msg_list.setSpacing(0)
        self.msg_list.setFrameShape(QFrame.Shape.NoFrame)
        self.msg_list.viewport().setAutoFillBackground(False)
        self.msg_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.msg_list.verticalScrollBar().valueChanged.connect(self._on_list_scrolled)
        self.msg_list.itemClicked.connect(self._message_clicked)
        self.msg_list.itemDoubleClicked.connect(self._message_edit)
        self.msg_list.customContextMenuRequested.connect(self._message_context_menu)
        main_layout.addWidget(self.msg_list, 1)

        root.addWidget(sidebar)
        root.addWidget(main_panel, 1)
        self.setCentralWidget(central)
        self.group_list.viewport().setAutoFillBackground(False)
        self.set_animations_enabled(self.animations_enabled)

        search_action = QAction(self)
        search_action.setShortcut(QKeySequence("Ctrl+F"))
        search_action.triggered.connect(self.search_input.setFocus)
        self.addAction(search_action)

        self._build_tray()
        self._refresh_groups()
        self._refresh_messages()

        self.sync = SyncManager(self.store, parent=self)
        self.sync.status_changed.connect(lambda *_: self._update_sync_footer())
        self.sync.data_changed.connect(self._on_remote_data)
        self.store.add_change_listener(self.sync.schedule)
        self._sync_clock = QTimer(self)
        self._sync_clock.setInterval(30000)
        self._sync_clock.timeout.connect(self._update_sync_footer)
        self._sync_clock.start()
        self._sync_pull_timer = QTimer(self)
        self._sync_pull_timer.setInterval(5 * 60 * 1000)
        self._sync_pull_timer.timeout.connect(lambda: self.sync.sync_now("periodic", force=False))
        self._sync_pull_timer.start()
        QApplication.instance().aboutToQuit.connect(self.sync.sync_blocking)
        self._update_sync_footer()
        QTimer.singleShot(2500, lambda: self.sync.sync_now("startup", force=True) if self.sync.configured() else None)

        self.updates = UpdateManager(self)
        self.updates.update_available.connect(self._offer_update)
        self._update_progress = None
        self.updates.start()

    # -- التحديث التلقائي
    def _offer_update(self, tag):
        if self._update_progress is not None:
            return
        box = QMessageBox(self)
        box.setWindowTitle("تحديث جديد")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"نسخة جديدة من ebo clipboard متاحة: {tag} — انت على نسخة {__version__}.")
        if updater.can_self_update():
            box.setInformativeText("البرنامج هينزّل التحديث ويفتح تاني لوحده. رسايلك مش هتتأثر.")
            yes = box.addButton("تحديث دلوقتي", QMessageBox.ButtonRole.AcceptRole)
        else:
            box.setInformativeText("افتح صفحة التنزيل ونزّل النسخة الجديدة.")
            yes = box.addButton("فتح صفحة التنزيل", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("بعدين", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(yes)
        self.show_and_raise()
        box.exec()
        if box.clickedButton() is not yes:
            self.updates.dismiss(tag)
            return
        if not updater.can_self_update():
            QDesktopServices.openUrl(QUrl(f"https://github.com/{updater.REPO}/releases/latest"))
            return
        self._start_update_download(tag)

    def _start_update_download(self, tag):
        progress = QProgressDialog(f"جاري تنزيل النسخة {tag}...", "", 0, 0, self)
        progress.setWindowTitle("تحديث")
        progress.setCancelButton(None)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.show()
        self._update_progress = progress

        def on_progress(done, total):
            if total:
                progress.setMaximum(100)
                progress.setValue(int(done * 100 / total))

        def on_finished(path, error):
            self.updates.download_progress.disconnect(on_progress)
            self.updates.download_finished.disconnect(on_finished)
            progress.close()
            self._update_progress = None
            if error:
                QMessageBox.warning(self, "التحديث", f"فشل التحديث: {error} — هتقدر تجرب تاني بعدين.")
                return
            try:
                updater.install_and_restart(path)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "التحديث", f"تعذر تركيب التحديث: {exc}")
                return
            QApplication.instance().quit()

        self.updates.download_progress.connect(on_progress)
        self.updates.download_finished.connect(on_finished)
        self.updates.download(tag)

    def _import_messages(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "استيراد الرسائل", "", "ebo clipboard (*.zdb);;All files (*)"
        )
        if not path:
            return
        try:
            self.store.import_zdb(path, merge=True)
            self._refresh_groups()
            self._refresh_messages()
            self.refresh_bindings_cb()
            QMessageBox.information(self, "استيراد", "تم استيراد الرسائل بنجاح")
        except Exception as exc:
            show_error_dialog(self, "فشل الاستيراد", str(exc))

    def _import_ditto(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "استيراد من Ditto", "", "Ditto (*.zdb *.db *.gz);;All files (*)"
        )
        if not path:
            return
        try:
            if not ditto_import.is_ditto_backup(path):
                raise ValueError("الملف ده مش نسخة احتياطية من Ditto")
            self.store.import_zdb(path, merge=True)
            self._refresh_groups()
            self._refresh_messages()
            self.refresh_bindings_cb()
            QMessageBox.information(self, "استيراد", "تم استيراد رسائل Ditto بنجاح")
        except Exception as exc:
            show_error_dialog(self, "فشل الاستيراد", str(exc))

    def _export_ditto(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "تصدير لديتو", "ebo-clipboard-ditto.db", "Ditto (*.db)"
        )
        if not path:
            return
        if not path.lower().endswith(".db"):
            path += ".db"
        try:
            groups, messages, shortcuts = ditto_export.export_store(self.store, path)
        except Exception as exc:
            show_error_dialog(self, "فشل التصدير", str(exc))
            return
        QMessageBox.information(
            self,
            "تصدير لديتو",
            f"اتصدّر {messages} رسالة في {groups} مجموعة، ومعاهم {shortcuts} اختصار.\n\n"
            "افتح الملف في ديتو من الإعدادات، من مكان قاعدة البيانات.",
        )

    def _export_messages(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "تصدير الرسائل", "backup.zdb", "ebo clipboard (*.zdb)"
        )
        if not path:
            return
        if not path.lower().endswith(".zdb"):
            path += ".zdb"
        try:
            self.store.export_zdb(path)
            QMessageBox.information(self, "تصدير", "تم تصدير الرسائل بنجاح")
        except Exception as exc:
            show_error_dialog(self, "فشل التصدير", str(exc))

    def _add_group(self):
        name, accepted = QInputDialog.getText(self, "مجموعة جديدة", "اسم المجموعة")
        if not accepted or not name.strip():
            return
        self.current_group_id = self.store.add_group(name.strip())
        self._refresh_groups()
        self._refresh_messages()

    def _refresh_groups(self):
        groups = self.store.list_groups()
        group_ids = [group["id"] for group in groups]
        if self.current_group_id not in group_ids:
            self.current_group_id = group_ids[0] if group_ids else None

        self.group_list.blockSignals(True)
        self.group_list.clear()
        selected_row = -1
        for row, group in enumerate(groups):
            item = QListWidgetItem(group["name"])
            item.setData(GROUP_ICON_ROLE, group_icons.icon_for(group))
            item.setData(Qt.ItemDataRole.UserRole, group["id"])
            item.setData(Qt.ItemDataRole.UserRole + 1, group["name"])
            item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.group_list.addItem(item)
            if group["id"] == self.current_group_id:
                selected_row = row
        if selected_row >= 0:
            self.group_list.setCurrentRow(selected_row)
        else:
            self.group_list.setCurrentRow(-1)
        self.group_list.blockSignals(False)
        self.group_list.move_indicator(False)
        QTimer.singleShot(0, lambda: self.group_list.move_indicator(False))

    def _apply_search(self):
        self._refresh_messages(reload=False)

    def _refresh_messages(self, reload=True):
        self._stop_card_animations()
        query = normalize_digits(self.search_input.text().strip()).casefold()
        # لو بنعيد رسم نفس المجموعة (بعد سحب أو تعديل أو حذف) نفضل في نفس مكان
        # الاسكرول، بدل ما clear() يرجّع القايمة لفوق خالص.
        view_key = (self.current_group_id, query)
        bar = self.msg_list.verticalScrollBar()
        previous_key = getattr(self, "_messages_view_key", None)
        keep_scroll = bar.value() if view_key == previous_key else None
        # الكروت بتظهر ورا بعض لما تغيّر المجموعة (مش مع كل حرف في البحث)
        animate_in = previous_key is not None and previous_key[0] != view_key[0] and not query
        self._messages_view_key = view_key
        self.msg_list.stop_wheel_animation()
        self.msg_list.clear()
        if query:
            groups = self.store.list_groups()
            group_names = {group["id"]: group["name"] for group in groups}
            if reload or self._message_rows_group_id != 0:
                rows = []
                for group in groups:
                    rows.extend(self.store.list_messages(group["id"]))
                self._message_rows = rows
                self._message_rows_group_id = 0
        elif self.current_group_id is None:
            self._message_rows = []
            self._message_rows_group_id = None
            group_names = {}
        else:
            groups = self.store.list_groups()
            group_names = {group["id"]: group["name"] for group in groups}
            if reload or self._message_rows_group_id != self.current_group_id:
                self._message_rows = self.store.list_messages(self.current_group_id)
                self._message_rows_group_id = self.current_group_id

        can_reorder = self.current_group_id is not None and not query
        visible_messages = 0
        for message in self._message_rows:
            searchable_text = normalize_digits(
                f'{message["name"]} {message["content"]}'
            ).casefold()
            if query and query not in searchable_text:
                continue
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, message["id"])
            item.setData(Qt.ItemDataRole.UserRole + 1, message["name"])
            item.setData(Qt.ItemDataRole.UserRole + 2, message["keybind"] or "")
            item.setData(Qt.ItemDataRole.UserRole + 3, message["flagged"])
            item.setSizeHint(QSize(380, 250))
            self.msg_list.addItem(item)
            card = MessageCard(
                message,
                group_names.get(message["group_id"], "رسائل") if query else "",
                self.msg_list,
                draggable=can_reorder,
                color=effects.group_color(message["group_id"]),
            )
            card.animations_enabled = self.animations_enabled
            card.copy_requested.connect(self._copy_message_by_id)
            card.edit_requested.connect(self._edit_message_by_id)
            card.delete_requested.connect(self._delete_message_by_id)
            card.star_toggled.connect(self._toggle_star)
            card.clicked.connect(self._message_clicked_id)
            card.double_clicked.connect(self._edit_message_by_id)
            card.drag_started.connect(self._drag_started)
            card.drag_moved.connect(self._drag_moved)
            card.drag_finished.connect(self._drag_finished)
            self.msg_list.setItemWidget(item, card)
            visible_messages += 1

        self.message_count_label.setText(f"{visible_messages} رسالة")
        self.empty_state.setVisible(visible_messages == 0)
        self.msg_list.setVisible(visible_messages > 0)
        if query:
            self.messages_heading.setText("نتائج البحث")
            self.messages_subtitle.setText("البحث في كل المجموعات")
            self.messages_subtitle.setVisible(True)
        else:
            current_group = next(
                (group for group in self.store.list_groups() if group["id"] == self.current_group_id),
                None,
            )
            self.messages_heading.setText(current_group["name"] if current_group else "الرسائل")
            self.messages_subtitle.setVisible(False)

        self.msg_list.setDragEnabled(False)
        self.msg_list.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
        self._apply_grid_size()
        if keep_scroll is not None:
            bar.setValue(keep_scroll)

        def relayout():
            self.msg_list.doItemsLayout()
            if keep_scroll is not None:
                bar.setValue(keep_scroll)
            if animate_in:
                self._animate_cards_in()

        QTimer.singleShot(0, relayout)

    def _animate_cards_in(self):
        if not self.animations_enabled:
            return
        viewport = self.msg_list.viewport().rect()
        index = 0
        for card in self._card_widgets():
            if not viewport.intersects(card.geometry()) or card.graphicsEffect() is not None:
                continue
            opacity = QGraphicsOpacityEffect(card)
            opacity.setOpacity(0.0)
            card.setGraphicsEffect(opacity)
            target = QPoint(card.pos())
            card.move(target + QPoint(0, 26))
            fade = QPropertyAnimation(opacity, b"opacity")
            fade.setDuration(380)
            fade.setStartValue(0.0)
            fade.setEndValue(1.0)
            slide = QPropertyAnimation(card, b"pos")
            slide.setDuration(420)
            slide.setStartValue(card.pos())
            slide.setEndValue(target)
            slide.setEasingCurve(QEasingCurve.Type.OutCubic)
            both = QParallelAnimationGroup()
            both.addAnimation(fade)
            both.addAnimation(slide)
            sequence = QSequentialAnimationGroup(card)
            sequence.addPause(min(index, 14) * 45)
            sequence.addAnimation(both)

            def done(c=card, effect=opacity, s=sequence):
                if s in self._enter_animations:
                    self._enter_animations.remove(s)
                if c.graphicsEffect() is effect:
                    c.setGraphicsEffect(None)
                if c.underMouse():
                    c.apply_glow(1.0)

            sequence.finished.connect(done)
            self._enter_animations.append(sequence)
            sequence.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
            index += 1

    def _apply_grid_size(self):
        if not self._drag:
            self._snap_cards()
        available = max(self.msg_list.width() - 14, CARD_MIN_WIDTH + 20)
        columns = max(1, available // (CARD_MIN_WIDTH + 20))
        cell_width = available // columns
        self.msg_list.setGridSize(QSize(cell_width, CARD_HEIGHT + 14))
        for row in range(self.msg_list.count()):
            item = self.msg_list.item(row)
            item.setSizeHint(QSize(cell_width, CARD_HEIGHT + 14))
            card = self.msg_list.itemWidget(item)
            if card is not None:
                card.setFixedSize(cell_width - 20, CARD_HEIGHT)
        self.msg_list.doItemsLayout()

    def _group_selected(self, current, previous):
        if not current:
            return
        self.current_group_id = current.data(Qt.ItemDataRole.UserRole)
        self._refresh_messages()

    def _rename_group(self, item, group_id):
        current_name = item.data(Qt.ItemDataRole.UserRole + 1) or item.text()
        name, accepted = QInputDialog.getText(
            self, "تعديل المجموعة", "اسم المجموعة", text=current_name
        )
        if accepted and name.strip():
            self.store.rename_group(group_id, name.strip())
            self._refresh_groups()
            self._refresh_messages()

    # ---------- card animation / drag-to-reorder ----------
    def _card_widgets(self):
        cards = []
        for row in range(self.msg_list.count()):
            card = self.msg_list.itemWidget(self.msg_list.item(row))
            if card is not None:
                cards.append(card)
        return cards

    def _stop_card_animations(self):
        animations = list(self._card_animations.values())
        self._card_animations = {}
        for animation in animations:
            animation.stop()
            animation.deleteLater()
        enter = self._enter_animations
        self._enter_animations = []
        for sequence in enter:
            sequence.stop()
        for card in self._card_widgets():
            if isinstance(card.graphicsEffect(), QGraphicsOpacityEffect):
                card.setGraphicsEffect(None)

    def _snap_cards(self):
        """الأنيميشن بيحرك الكروت لأماكن ثابتة، فلو القايمة اتحركت أو اتغير
        حجمها في النص الكروت بتقف في أماكن غلط. نوقفه ونرجّع كل كارت لمكانه."""
        if not self._card_animations and not self._enter_animations:
            return
        self._stop_card_animations()
        self.msg_list.updateEditorGeometries()

    def _animate_card_to(self, card, target, duration=220):
        key = card.message_id
        previous = self._card_animations.pop(key, None)
        if previous is not None:
            previous.stop()
            previous.deleteLater()
        if card.pos() == target:
            return None
        animation = QPropertyAnimation(card, b"pos", self)
        animation.setDuration(duration)
        animation.setStartValue(card.pos())
        animation.setEndValue(target)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        def done(k=key, a=animation):
            if self._card_animations.get(k) is a:
                del self._card_animations[k]
            a.deleteLater()

        animation.finished.connect(done)
        self._card_animations[key] = animation
        animation.start()
        return animation

    def _refresh_messages_animated(self, reload=True):
        old_positions = {card.message_id: QPoint(card.pos()) for card in self._card_widgets()}
        self._refresh_messages(reload=reload)

        def run():
            for card in self._card_widgets():
                old = old_positions.get(card.message_id)
                new = QPoint(card.pos())
                if old is not None and old != new:
                    card.move(old)
                    self._animate_card_to(card, new, 280)

        QTimer.singleShot(0, run)

    def _drag_started(self, message_id, offset):
        cards = {card.message_id: card for card in self._card_widgets()}
        card = cards.get(message_id)
        if card is None:
            return
        self._stop_card_animations()
        self.msg_list.stop_wheel_animation()
        scroll = self.msg_list.verticalScrollBar().value()
        order = [
            self.msg_list.item(row).data(Qt.ItemDataRole.UserRole)
            for row in range(self.msg_list.count())
        ]
        slots = [QPoint(cards[mid].pos().x(), cards[mid].pos().y() + scroll) for mid in order]
        self._drag = {
            "id": message_id,
            "offset": QPoint(offset),
            "order": order,
            "initial_order": list(order),
            "slots": slots,
            "size": card.size(),
            "cards": cards,
            "last": None,
            "index": order.index(message_id),
        }
        card.raise_()
        card.set_dragging(True)
        self._drag_timer.start()

    def _drag_moved(self, message_id, global_pos):
        drag = self._drag
        if not drag or drag["id"] != message_id:
            return
        drag["last"] = QPoint(global_pos)
        self._update_drag(animate=True)

    def _update_drag(self, animate):
        drag = self._drag
        if not drag or drag["last"] is None:
            return
        card = drag["cards"][drag["id"]]
        scroll = self.msg_list.verticalScrollBar().value()
        point = self.msg_list.viewport().mapFromGlobal(drag["last"])
        card.move(point - drag["offset"])
        content = QPoint(point.x(), point.y() + scroll)
        slots, size = drag["slots"], drag["size"]
        target = None
        for index, slot in enumerate(slots):
            if QRect(slot, size).contains(content):
                target = index
                break
        if target is None:
            center = QPoint(size.width() // 2, size.height() // 2)
            target = min(
                range(len(slots)),
                key=lambda i: (slots[i] + center - content).manhattanLength(),
            )
        changed = target != drag["index"]
        if changed:
            drag["order"].insert(target, drag["order"].pop(drag["index"]))
            drag["index"] = target
        if changed or not animate:
            self._layout_drag_cards(animate)

    def _layout_drag_cards(self, animate):
        drag = self._drag
        scroll = self.msg_list.verticalScrollBar().value()
        for index, mid in enumerate(drag["order"]):
            if mid == drag["id"]:
                continue
            card = drag["cards"][mid]
            target = QPoint(drag["slots"][index].x(), drag["slots"][index].y() - scroll)
            if animate:
                self._animate_card_to(card, target, 200)
            else:
                running = self._card_animations.pop(mid, None)
                if running is not None:
                    running.stop()
                    running.deleteLater()
                card.move(target)

    def _on_list_scrolled(self, _value):
        if not self._drag:
            self._snap_cards()
            QTimer.singleShot(0, self._sync_card_hover)
        if self._drag:
            self._update_drag(animate=False)
            QTimer.singleShot(0, lambda: self._drag and self._update_drag(animate=False))

    def _sync_card_hover(self):
        if self._drag:
            return
        viewport = self.msg_list.viewport()
        under = QApplication.widgetAt(QCursor.pos())
        inside = under is not None and (under is viewport or viewport.isAncestorOf(under))
        for card in self._card_widgets():
            card.sync_hover(inside)

    def _drag_autoscroll(self):
        drag = self._drag
        if not drag or drag["last"] is None:
            return
        viewport = self.msg_list.viewport()
        y = viewport.mapFromGlobal(drag["last"]).y()
        edge = 56
        if y < edge:
            delta = -(int((edge - y) / 3) + 5)
        elif y > viewport.height() - edge:
            delta = int((y - (viewport.height() - edge)) / 3) + 5
        else:
            return
        bar = self.msg_list.verticalScrollBar()
        bar.setValue(bar.value() + delta)

    def _drag_finished(self, message_id, global_pos):
        drag = self._drag
        if not drag or drag["id"] != message_id:
            return
        self._drag_timer.stop()
        self._drag = None
        card = drag["cards"][message_id]
        card.set_dragging(False)

        group_viewport = self.group_list.viewport()
        group_point = group_viewport.mapFromGlobal(global_pos)
        if group_viewport.rect().contains(group_point):
            item = self.group_list.itemAt(group_point)
            if item is not None:
                group_id = item.data(Qt.ItemDataRole.UserRole)
                if group_id != self.current_group_id:
                    self._handle_message_dropped_on_group(message_id, group_id)
                    return

        order = drag["order"]
        scroll = self.msg_list.verticalScrollBar().value()
        slot = drag["slots"][order.index(message_id)]
        target = QPoint(slot.x(), slot.y() - scroll)
        if order == drag["initial_order"]:
            self._animate_card_to(card, target, 200)
            return
        self.store.reorder_messages(self.current_group_id, order)
        position = {mid: index for index, mid in enumerate(order)}
        self._message_rows.sort(key=lambda row: position.get(row["id"], len(order)))
        animation = self._animate_card_to(card, target, 220)
        if animation is None:
            self._refresh_messages()
        else:
            animation.finished.connect(lambda: self._drag is None and self._refresh_messages())

    def _add_message(self):
        if self.current_group_id is None:
            QMessageBox.information(self, "لا توجد مجموعة", "أنشئ مجموعة أولًا.")
            return
        target_group_id = self.current_group_id

        dialog = MessageEditorDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, content, keybind = dialog.values()
            if not name:
                return
            self._resolve_keybind_conflict(keybind)
            message_id = self.store.add_message(target_group_id, name, content)
            if keybind:
                self.store.set_keybind(message_id, keybind)
            self._refresh_groups()
            self._refresh_messages()
            self.refresh_bindings_cb()

    def _message_edit(self, item):
        self._edit_message_by_id(item.data(Qt.ItemDataRole.UserRole))

    def _edit_message_by_id(self, message_id):
        message = next(
            (row for row in self.store.list_all_messages() if row["id"] == message_id),
            None,
        )
        if not message:
            return
        dialog = MessageEditorDialog(self, message["name"], message["content"], message["keybind"])
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, content, keybind = dialog.values()
            if not name:
                return
            self._resolve_keybind_conflict(
                keybind, exclude_message_id=message_id
            )
            self.store.update_message(message_id, name=name, content=content)
            self.store.set_keybind(message_id, keybind)
            self._refresh_groups()
            self._refresh_messages_animated()
            self.refresh_bindings_cb()

    def _delete_message_by_id(self, message_id):
        if QMessageBox.question(
            self, "حذف الرسالة", "هل تريد حذف هذه الرسالة؟"
        ) != QMessageBox.StandardButton.Yes:
            return
        card = next((c for c in self._card_widgets() if c.message_id == message_id), None)

        def finish():
            self.store.delete_message(message_id)
            self._refresh_groups()
            self._refresh_messages_animated()
            self.refresh_bindings_cb()

        if card is None or not self.animations_enabled:
            finish()
            return
        card.apply_glow(0)
        opacity = QGraphicsOpacityEffect(card)
        card.setGraphicsEffect(opacity)
        fade = QPropertyAnimation(opacity, b"opacity")
        fade.setDuration(260)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        drop = QPropertyAnimation(card, b"pos")
        drop.setDuration(260)
        drop.setStartValue(card.pos())
        drop.setEndValue(card.pos() + QPoint(0, 18))
        drop.setEasingCurve(QEasingCurve.Type.InCubic)
        group = QParallelAnimationGroup(self)
        group.addAnimation(fade)
        group.addAnimation(drop)
        group.finished.connect(finish)
        group.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)

    def _toggle_star(self, message_id, starred):
        self.store.set_starred(message_id, starred)
        message = None
        for row in self._message_rows:
            if row["id"] == message_id:
                row["starred"] = starred
                message = row
        if not starred or message is None:
            return
        group_id = message["group_id"]
        ids = [row["id"] for row in self.store.list_messages(group_id)]
        if not ids or ids[0] == message_id:
            return
        ids.remove(message_id)
        ids.insert(0, message_id)
        self.store.reorder_messages(group_id, ids)
        QTimer.singleShot(0, self._refresh_messages_animated)

    def _copy_message_by_id(self, message_id):
        message = next(
            (row for row in self.store.list_all_messages() if row["id"] == message_id),
            None,
        )
        if message and message["flagged"]:
            self.store.set_flagged(message_id, 0)
            self._refresh_messages()
        self.paste_message_by_id(message_id)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.isMaximized() and not self.isFullScreen():
            self._window_size_save_timer.start()
        QTimer.singleShot(0, self._apply_grid_size)

    def _save_window_size(self):
        if not self.isMaximized() and not self.isFullScreen():
            self._window_settings.setValue("window/size", self.size())

    def set_animations_enabled(self, enabled):
        self.animations_enabled = enabled
        self.background.set_animated(enabled)
        self.group_list.animations_enabled = enabled
        self.sync_dot.set_animated(enabled)
        for card in self._card_widgets():
            card.animations_enabled = enabled

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._apply_grid_size)
        QTimer.singleShot(0, self.msg_list.doItemsLayout)
        QTimer.singleShot(0, self.msg_list.viewport().update)

    def closeEvent(self, event):
        event.ignore()
        self._save_window_size()
        self.hide()