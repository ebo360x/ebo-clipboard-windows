"""العناصر المتحركة في واجهة 2.0 (ثيم Aurora / محيط).

كل الحاجات هنا بترسم نفسها بـ QPainter: الخلفية (شبكة نقط)، اللوجو اللي بيتهز
وينوّر لما الماوس يقف عليه، نقطة حالة المزامنة اللي بتنبض، والزراير الصغيرة اللي
أيقوناتها بتلف. وكمان تلوين شريط عنوان Windows بألوان البرنامج.
"""
import math
import random
import sys
import time

from PyQt6.QtCore import (
    QEasingCurve, QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation,
)
from PyQt6.QtGui import (
    QBrush, QColor, QCursor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
    QPixmap, QRadialGradient,
)
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QMainWindow, QPushButton, QWidget

# ---------------------------------------------------------------- الألوان
BG = "#03101A"
ACCENT = "#0EA5E9"
ACCENT_2 = "#2563EB"
TEXT = "#EEF1FA"
MUTED = "#8A93AD"
OK = "#34D399"
WARN = "#FBBF24"
ERROR = "#F87171"

GROUP_COLORS = (
    "#8B5CF6", "#06B6D4", "#EC4899", "#F59E0B", "#10B981", "#F97316", "#3B82F6", "#E11D48",
)

FPS = 30


def group_color(group_id):
    return GROUP_COLORS[(group_id or 0) % len(GROUP_COLORS)]


def qcolor(hex_color, alpha=255):
    color = QColor(hex_color)
    color.setAlpha(max(0, min(255, int(alpha))))
    return color


def accent_gradient(rect, horizontal=False):
    end = QPointF(rect.right(), rect.top()) if horizontal else QPointF(rect.right(), rect.bottom())
    gradient = QLinearGradient(QPointF(rect.left(), rect.top()), end)
    gradient.setColorAt(0, QColor(ACCENT))
    gradient.setColorAt(1, QColor(ACCENT_2))
    return gradient


def dot_icon(hex_color, size=12):
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    glow = QRadialGradient(QPointF(size * ratio / 2, size * ratio / 2), size * ratio / 2)
    glow.setColorAt(0.0, qcolor(hex_color, 255))
    glow.setColorAt(0.55, qcolor(hex_color, 255))
    glow.setColorAt(0.56, qcolor(hex_color, 90))
    glow.setColorAt(1.0, qcolor(hex_color, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(glow))
    painter.drawEllipse(QRectF(0, 0, size * ratio, size * ratio))
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return QIcon(pixmap)


# ---------------------------------------------------------------- الخلفية
class NetworkBackground(QWidget):
    """خلفية البرنامج: لون المحيط الغامق وشبكة نقط بتتحرك وبتتوصل بالماوس."""

    LINK_DISTANCE = 150
    MOUSE_DISTANCE = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self._points = []
        self._animated = True
        self._last = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(int(1000 / FPS))
        self._timer.timeout.connect(self._tick)

    def set_animated(self, enabled):
        self._animated = enabled
        self._sync_timer()
        self.update()

    def _sync_timer(self):
        window = self.window()
        running = (
            self._animated and self.isVisible()
            and not (window is not None and window.isMinimized())
        )
        if running and not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()
        elif not running and self._timer.isActive():
            self._timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_timer()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._sync_timer()

    def changeEvent(self, event):
        super().changeEvent(event)
        self._sync_timer()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width, height = max(1, self.width()), max(1, self.height())
        wanted = max(36, min(90, int(width * height / 15000)))
        while len(self._points) < wanted:
            angle = random.uniform(0, math.tau)
            speed = random.uniform(6, 16)
            self._points.append([
                random.uniform(0, width), random.uniform(0, height),
                math.cos(angle) * speed, math.sin(angle) * speed,
            ])
        del self._points[wanted:]
        for point in self._points:
            point[0] = min(point[0], width)
            point[1] = min(point[1], height)

    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        width, height = self.width(), self.height()
        for point in self._points:
            point[0] += point[2] * dt
            point[1] += point[3] * dt
            if point[0] < 0 or point[0] > width:
                point[2] = -point[2]
                point[0] = max(0, min(width, point[0]))
            if point[1] < 0 or point[1] > height:
                point[3] = -point[3]
                point[1] = max(0, min(height, point[1]))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(BG))
        width, height = self.width(), self.height()

        # إضاءة خفيفة ثابتة في الأركان علشان الخلفية ما تبقاش مسطحة
        for cx, cy, radius, color, alpha in (
            (width * 0.85, height * 0.1, width * 0.55, "#0E7490", 70),
            (width * 0.1, height * 0.95, width * 0.5, "#1E40AF", 60),
        ):
            glow = QRadialGradient(QPointF(cx, cy), radius)
            glow.setColorAt(0, qcolor(color, alpha))
            glow.setColorAt(1, qcolor(color, 0))
            painter.fillRect(self.rect(), QBrush(glow))

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        points = self._points
        mouse = self.mapFromGlobal(QCursor.pos())
        has_mouse = self.rect().contains(mouse)
        mx, my = mouse.x(), mouse.y()
        link, link2 = self.LINK_DISTANCE, self.LINK_DISTANCE ** 2
        reach, reach2 = self.MOUSE_DISTANCE, self.MOUSE_DISTANCE ** 2
        accent, accent_2 = QColor(ACCENT), QColor(ACCENT_2)
        pen = QPen()
        pen.setWidthF(1.0)
        for i, (x1, y1, _, _) in enumerate(points):
            for x2, y2, _, _ in points[i + 1:]:
                dx, dy = x1 - x2, y1 - y2
                d2 = dx * dx + dy * dy
                if d2 < link2:
                    accent.setAlphaF(0.32 * (1 - math.sqrt(d2) / link))
                    pen.setColor(accent)
                    painter.setPen(pen)
                    painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            if has_mouse:
                dx, dy = x1 - mx, y1 - my
                d2 = dx * dx + dy * dy
                if d2 < reach2:
                    accent_2.setAlphaF(0.75 * (1 - math.sqrt(d2) / reach))
                    pen.setColor(accent_2)
                    painter.setPen(pen)
                    painter.drawLine(QPointF(x1, y1), QPointF(mx, my))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(ACCENT, 220))
        for x, y, _, _ in points:
            painter.drawEllipse(QPointF(x, y), 1.8, 1.8)
        painter.end()


# ---------------------------------------------------------------- اللوجو
class LogoWidget(QWidget):
    """أيقونة الذئب: ثابتة، ولما الماوس يقف عليها بتتهز وتنوّر أزرق."""

    def __init__(self, pixmap, size=52, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pixmap = pixmap
        self._wiggle = 0.0
        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setColor(QColor(ACCENT))
        self._glow.setBlurRadius(0)
        self._glow.setEnabled(False)
        self.setGraphicsEffect(self._glow)

        self._glow_anim = QVariantAnimation(self)
        self._glow_anim.setDuration(450)
        self._glow_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._glow_anim.valueChanged.connect(self._set_glow)

        self._wiggle_anim = QVariantAnimation(self)
        self._wiggle_anim.setDuration(650)
        self._wiggle_anim.setStartValue(0.0)
        self._wiggle_anim.setEndValue(1.0)
        self._wiggle_anim.valueChanged.connect(self._set_wiggle)

    def _set_glow(self, value):
        self._glow.setBlurRadius(value)
        self._glow.setEnabled(value > 0.5)

    def _set_wiggle(self, value):
        self._wiggle = value
        self.update()

    def _animate_glow(self, target):
        self._glow_anim.stop()
        self._glow_anim.setStartValue(float(self._glow.blurRadius()))
        self._glow_anim.setEndValue(float(target))
        self._glow_anim.start()

    def enterEvent(self, event):
        self._animate_glow(34)
        self._wiggle_anim.stop()
        self._wiggle_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_glow(0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._wiggle
        angle = math.sin(t * math.pi * 3) * 9 * (1 - t) if 0 < t < 1 else 0
        scale = 1 + 0.08 * math.sin(t * math.pi) if 0 < t < 1 else 1
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(angle)
        painter.scale(scale, scale)
        side = min(self.width(), self.height()) - 4
        painter.drawPixmap(QRectF(-side / 2, -side / 2, side, side), self._pixmap, QRectF(self._pixmap.rect()))
        painter.end()


# ---------------------------------------------------------------- نقطة الحالة
class PulseDot(QWidget):
    COLORS = {"ok": OK, "syncing": WARN, "offline": WARN, "error": ERROR, "off": MUTED}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(30, 30)
        self._state = "off"
        self._phase = 0.0
        self._animated = True
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(2000)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._set_phase)

    def _set_phase(self, value):
        self._phase = value
        self.update()

    def set_animated(self, enabled):
        self._animated = enabled
        self.set_state(self._state)

    def set_state(self, state):
        self._state = state
        if state != "off" and self._animated:
            if self._anim.state() != QVariantAnimation.State.Running:
                self._anim.start()
        else:
            self._anim.stop()
            self._phase = 0.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = self.COLORS.get(self._state, MUTED)
        center = QPointF(self.width() / 2, self.height() / 2)
        if self._phase > 0:
            ring = 6 + self._phase * 9
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(qcolor(color, 150 * (1 - self._phase)))
            painter.drawEllipse(center, ring, ring)
        painter.setBrush(QColor(color))
        painter.drawEllipse(center, 6, 6)
        painter.end()


# ---------------------------------------------------------------- زرار أيقونة بيلف
class SpinIconButton(QPushButton):
    """زرار مربع صغير: بيتلوّن أزرق متدرّج لما الماوس يقف عليه، وأيقونته بتلف.

    mode="hover": الأيقونة تلف زاوية لما الماوس يقف عليه (الترس).
    mode="spin":  الأيقونة تلف باستمرار طول ما set_spinning(True) (المزامنة).
    """

    def __init__(self, icon_pixmap, mode="hover", size=34, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pixmap = icon_pixmap
        self._mode = mode
        self._angle = 0.0
        self._hover = 0.0
        self._spinning = False
        self._angle_anim = QVariantAnimation(self)
        self._angle_anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._angle_anim.setDuration(600)
        self._angle_anim.valueChanged.connect(self._set_angle)
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(220)
        self._hover_anim.valueChanged.connect(self._set_hover)
        self._spin_timer = QTimer(self)
        self._spin_timer.setInterval(int(1000 / FPS))
        self._spin_timer.timeout.connect(self._spin_step)

    def _set_angle(self, value):
        self._angle = value
        self.update()

    def _set_hover(self, value):
        self._hover = value
        self.update()

    def _spin_step(self):
        self._angle = (self._angle - 12) % 360
        self.update()

    def set_spinning(self, spinning):
        if self._mode != "spin" or spinning == self._spinning:
            return
        self._spinning = spinning
        if spinning:
            self._spin_timer.start()
        else:
            self._spin_timer.stop()
            self._angle = 0.0
            self.update()

    def _animate(self, anim, start, end):
        anim.stop()
        anim.setStartValue(float(start))
        anim.setEndValue(float(end))
        anim.start()

    def enterEvent(self, event):
        self._animate(self._hover_anim, self._hover, 1)
        if self._mode == "hover":
            self._animate(self._angle_anim, self._angle, 120)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate(self._hover_anim, self._hover, 0)
        if self._mode == "hover":
            self._animate(self._angle_anim, self._angle, 0)
        super().leaveEvent(event)

    def sizeHint(self):
        return QSize(self.width(), self.height())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)
        painter.fillPath(path, qcolor("#FFFFFF", 13 * (1 - self._hover)))
        if self._hover > 0:
            painter.setOpacity(self._hover)
            painter.fillPath(path, QBrush(accent_gradient(rect)))
            painter.setOpacity(1)
        painter.setPen(QPen(qcolor("#FFFFFF", 26 * (1 - self._hover)), 1))
        painter.drawPath(path)
        painter.translate(rect.center())
        painter.rotate(self._angle)
        side = 17
        painter.setOpacity(1 if self.isEnabled() else 0.4)
        painter.drawPixmap(QRectF(-side / 2, -side / 2, side, side), self._pixmap, QRectF(self._pixmap.rect()))
        painter.end()


# ---------------------------------------------------------------- شريط عنوان Windows
_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_BORDER_COLOR = 34
_DWMWA_CAPTION_COLOR = 35
_DWMWA_TEXT_COLOR = 36


def _colorref(hex_color):
    color = QColor(hex_color)
    return color.red() | (color.green() << 8) | (color.blue() << 16)


def apply_window_theme(widget, active=True, caption=BG):
    """يلوّن إطار وشريط عنوان الشباك بألوان البرنامج (Windows 11).

    على Windows 10 الألوان مش مدعومة، فبيتبقى بس الوضع الداكن. أي فشل بيتجاهل.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        hwnd = wintypes.HWND(int(widget.winId()))
        dwm = ctypes.windll.dwmapi

        def set_attr(attribute, value):
            data = ctypes.c_int(value)
            dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))

        set_attr(_DWMWA_USE_IMMERSIVE_DARK_MODE, 1)
        set_attr(_DWMWA_CAPTION_COLOR, _colorref(caption))
        set_attr(_DWMWA_TEXT_COLOR, _colorref(TEXT if active else MUTED))
        set_attr(_DWMWA_BORDER_COLOR, _colorref("#1E3A55" if active else "#14212E"))
    except Exception:  # noqa: BLE001
        pass


DIALOG_BG = "#071726"


class WindowThemer(QObject):
    """فلتر على مستوى البرنامج: أي شباك أو dialog يظهر بياخد ألوان البرنامج في إطاره."""

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind in (QEvent.Type.Show, QEvent.Type.ActivationChange) and isinstance(obj, QWidget) and obj.isWindow():
            window_type = obj.windowType()
            if window_type in (Qt.WindowType.Window, Qt.WindowType.Dialog):
                caption = BG if isinstance(obj, QMainWindow) else DIALOG_BG
                active = True if kind == QEvent.Type.Show else obj.isActiveWindow()
                apply_window_theme(obj, active, caption)
        return False


def install_window_themer(app):
    themer = WindowThemer(app)
    app.installEventFilter(themer)
    return themer


def gradient_border_pen(rect, phase, width=1.6):
    """قلم بتدرّج أزرق بيتحرك على حسب phase (0..1) — لحدود مربع البحث."""
    span = rect.width() * 2
    offset = -phase * span
    gradient = QLinearGradient(QPointF(rect.left() + offset, 0), QPointF(rect.left() + offset + span, 0))
    gradient.setSpread(QLinearGradient.Spread.RepeatSpread)
    gradient.setColorAt(0.0, QColor(ACCENT))
    gradient.setColorAt(0.33, QColor(ACCENT_2))
    gradient.setColorAt(0.66, QColor("#22D3EE"))
    gradient.setColorAt(1.0, QColor(ACCENT))
    return QPen(QBrush(gradient), width)


def phase(period_seconds):
    return (time.monotonic() % period_seconds) / period_seconds


__all__ = [
    "ACCENT", "ACCENT_2", "BG", "ERROR", "LogoWidget", "MUTED", "NetworkBackground", "OK",
    "PulseDot", "SpinIconButton", "TEXT", "WARN", "accent_gradient", "apply_window_theme",
    "dot_icon", "gradient_border_pen", "group_color", "phase", "qcolor",
]
