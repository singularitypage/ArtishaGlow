"""Кастомные виджеты Artisha Glow: слайдеры, цветовой пикер, переключатели."""

from __future__ import annotations

import math
import zlib
from contextlib import contextmanager
from typing import Iterable, Sequence

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QRegularExpression,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QRegularExpressionValidator,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..theme import (
    ACCENT,
    ACCENT_DARK,
    ACCENT_HI,
    ACCENT_LO,
    BG,
    BORDER,
    DANGER,
    HOVER,
    MUTED,
    MUTED_2,
    SUCCESS,
    SURFACE,
    SURFACE_2,
    SURFACE_3,
    TEXT,
    TEXT_SOFT,
    WARNING,
)


# --------------------------------------------------------------------------- helpers


def make_label(text: str = "", role: str | None = None, *, parent: QWidget | None = None, wrap: bool = False) -> QLabel:
    lbl = QLabel(text, parent)
    if role:
        lbl.setProperty("role", role)
    if wrap:
        lbl.setWordWrap(True)
    lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    return lbl


def set_prop(widget: QWidget, name: str, value: object, *, repolish: bool = True) -> None:
    changed = widget.property(name) != value
    widget.setProperty(name, value)
    if changed and repolish:
        repolish_widget(widget)


def repolish_widget(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


@contextmanager
def signals_blocked(*widgets: QWidget):
    previous = [w.blockSignals(True) for w in widgets]
    try:
        yield
    finally:
        for widget, old in zip(widgets, previous):
            widget.blockSignals(old)


def make_icon_button(icon_name: str, tooltip: str = "", icon_size: int = 18, color: str = MUTED, object_name: str | None = None) -> QPushButton:
    btn = QPushButton()
    btn.setProperty("kind", "icon")
    btn.setIcon(QIcon(icons.pixmap(icon_name, color, icon_size)))
    btn.setIconSize(QSize(icon_size, icon_size))
    btn.setFixedSize(icon_size + 20, icon_size + 20)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    if tooltip:
        btn.setToolTip(tooltip)
    if object_name:
        btn.setObjectName(object_name)
    return btn


def set_button_icon(btn: QAbstractButton, name: str, color: str, size: int = 18) -> None:
    btn.setIcon(QIcon(icons.pixmap(name, color, size)))
    btn.setIconSize(QSize(size, size))


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.deleteLater()
        else:
            child = item.layout()
            if child is not None:
                clear_layout(child)


def hline() -> QFrame:
    f = QFrame()
    f.setObjectName("divider")
    f.setFixedHeight(1)
    return f


# ------------------------------------------------------------------------- app surface


class AppSurface(QWidget):
    """Фон приложения с мягким цветным свечением в правом верхнем углу."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("appSurface")
        self._accent = QColor(ACCENT)

    def set_accent(self, color: str | QColor) -> None:
        c = QColor(color)
        if c.isValid() and c != self._accent:
            self._accent = c
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(BG))
        w, h = self.width(), self.height()
        c = QColor(self._accent)
        c.setAlpha(24)
        grad = QRadialGradient(QPointF(w - 120, 80), max(560.0, w * 0.44))
        grad.setColorAt(0.0, c)
        c2 = QColor(self._accent)
        c2.setAlpha(0)
        grad.setColorAt(1.0, c2)
        p.fillRect(0, 0, w, h, QBrush(grad))
        p.end()


# ------------------------------------------------------------------------------ brand


class BrandMark(QWidget):
    """Значок приложения: тёплый градиент и искра."""

    def __init__(self, size: int = 40, parent: QWidget | None = None):
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self._spark = icons.pixmap("sparkles", ACCENT_DARK, max(12, int(size * 0.56)), 2.25)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0, 0, self.width(), self.height())
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        grad.setColorAt(0.0, QColor("#B2EEFF"))
        grad.setColorAt(0.48, QColor(ACCENT))
        grad.setColorAt(1.0, QColor("#4F7FFF"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(r, self.width() * 0.30, self.width() * 0.30)
        # маленький блик
        p.setBrush(QColor(255, 255, 255, 38))
        p.drawEllipse(QRectF(self.width() * 0.12, self.height() * 0.08, self.width() * 0.55, self.height() * 0.24))
        p.drawPixmap((self.width() - self._spark.width()) // 2, (self.height() - self._spark.height()) // 2, self._spark)
        p.end()


class DeviceGlyph(QWidget):
    """Мини-иллюстрация светодиодной ленты или гирлянды."""

    def __init__(self, role: str, color: str = ACCENT, size: int = 46, parent: QWidget | None = None):
        super().__init__(parent)
        self.role = role
        self._color = QColor(color)
        self._dim = False
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def set_state(self, color: str | QColor, dim: bool = False) -> None:
        c = QColor(color)
        if c.isValid():
            self._color = c
        self._dim = dim
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        bg = QColor(self._color)
        bg.setAlpha(20 if not self._dim else 11)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0, 0, w, h), 13, 13)
        base = QColor(MUTED_2) if self._dim else QColor(self._color)
        if self.role == "strip":
            # пять светодиодов на ленте
            total = 22.0
            x0 = (w - total) / 2.0
            for i in range(5):
                lit = (base.lighter(145 - i * 8))
                p.setBrush(lit)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(QRectF(x0 + i * 5.2, h / 2 - 7.5, 3.6, 15), 1.8, 1.8)
            p.setPen(QPen(QColor(base.red(), base.green(), base.blue(), 130), 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(x0 - 3.2, h / 2), QPointF(x0 + total + 0.3, h / 2))
        else:
            # дуга гирлянды с лампочками
            path = QPainterPath(QPointF(w * 0.19, h * 0.34))
            path.quadTo(QPointF(w * 0.5, h * 0.97), QPointF(w * 0.81, h * 0.34))
            p.setPen(QPen(QColor(base.red(), base.green(), base.blue(), 130), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            for t in (0.12, 0.31, 0.5, 0.69, 0.88):
                # точка на квадратичной Безье
                u = 1 - t
                x = u * u * w * 0.19 + 2 * u * t * w * 0.5 + t * t * w * 0.81
                y = u * u * h * 0.34 + 2 * u * t * h * 0.97 + t * t * h * 0.34
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(base.red(), base.green(), base.blue(), 46 if not self._dim else 20))
                p.drawEllipse(QPointF(x, y), 6.2, 6.2)
                p.setBrush(base.lighter(140))
                p.drawEllipse(QPointF(x, y), 3.1, 3.1)
        p.end()


# ------------------------------------------------------------------------- controls


class ToggleSwitch(QAbstractButton):
    def __init__(self, checked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(bool(checked))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedSize(46, 28)
        self._pos = 1.0 if checked else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._on_toggled)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(46, 28)

    def _on_anim(self, value) -> None:
        try:
            self._pos = float(value)
        except (TypeError, ValueError):
            pass
        self.update()

    def _on_toggled(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(float(self._pos))
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def set_checked_silent(self, checked: bool) -> None:
        self._anim.stop()
        self.blockSignals(True)
        self.setChecked(bool(checked))
        self.blockSignals(False)
        self._pos = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        t = max(0.0, min(1.0, self._pos))
        off = QColor("#21445E")
        on = QColor(ACCENT)
        if not self.isEnabled():
            off = QColor("#16324A")
            on = QColor("#2C5A76")
        mix = QColor(
            int(off.red() + (on.red() - off.red()) * t),
            int(off.green() + (on.green() - off.green()) * t),
            int(off.blue() + (on.blue() - off.blue()) * t),
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mix)
        p.drawRoundedRect(QRectF(2, 4, w - 4, h - 8), (h - 8) / 2, (h - 8) / 2)
        d = h - 10
        x = 5 + t * (w - h)
        if self.isEnabled():
            p.setBrush(QColor(0, 0, 0, 42))
            p.drawEllipse(QRectF(x, 6, d, d))
            p.setBrush(QColor("#F4FAFF"))
        else:
            p.setBrush(QColor("#7798B2"))
        p.drawEllipse(QRectF(x, 5, d, d))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ACCENT_HI), 1.2))
            p.drawRoundedRect(QRectF(0.6, 1.6, w - 1.2, h - 3.2), 12, 12)
        p.end()


class SlimSlider(QSlider):
    """Аккуратный слайдер с собственной отрисовкой и точным кликом по треку."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._accent = QColor(ACCENT)
        self._margin = 11
        self._track_h = 6
        self._drag = False
        self.setMinimumHeight(30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_accent(self, color: str | QColor) -> None:
        c = QColor(color)
        if c.isValid():
            self._accent = c
            self.update()

    def _ratio(self) -> float:
        span = self.maximum() - self.minimum()
        return (self.value() - self.minimum()) / span if span > 0 else 0.0

    def _x_from_value(self, value: float) -> float:
        left = self._margin
        right = self.width() - self._margin
        span = self.maximum() - self.minimum()
        ratio = (value - self.minimum()) / span if span > 0 else 0.0
        return left + max(0.0, min(1.0, ratio)) * (right - left)

    def _set_from_x(self, x: float) -> None:
        left = self._margin
        right = self.width() - self._margin
        ratio = (x - left) / max(1.0, right - left)
        value = round(self.minimum() + max(0.0, min(1.0, ratio)) * (self.maximum() - self.minimum()))
        if value != self.value():
            self.setValue(int(value))

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._drag = True
            self.setSliderDown(True)
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._set_from_x(event.position().x())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag:
            self._set_from_x(event.position().x())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag and event.button() == Qt.MouseButton.LeftButton:
            self._set_from_x(event.position().x())
            self._drag = False
            self.setSliderDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        # Не меняем яркость случайным колесом мыши: слишком легко задеть.
        event.ignore()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(240, 30)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cy = h / 2.0
        x0, x1 = self._margin, w - self._margin
        th = self._track_h
        track = QColor("#1C3E59" if self.isEnabled() else "#102B41")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(QRectF(x0, cy - th / 2, x1 - x0, th), th / 2, th / 2)
        cx = self._x_from_value(self.value())
        if cx > x0 + 0.5:
            grad = QLinearGradient(x0, 0, x1, 0)
            light = self._accent.lighter(125)
            grad.setColorAt(0.0, self._accent)
            grad.setColorAt(1.0, light)
            if not self.isEnabled():
                grad.setColorAt(0.0, QColor("#2B586F"))
                grad.setColorAt(1.0, QColor("#2B586F"))
            p.setBrush(QBrush(grad))
            p.drawRoundedRect(QRectF(x0, cy - th / 2, cx - x0, th), th / 2, th / 2)
            # маленькая светящаяся точка на конце
        if self.isEnabled():
            halo = QColor(self._accent.red(), self._accent.green(), self._accent.blue(), 55)
            p.setBrush(halo)
            p.drawEllipse(QPointF(cx, cy), 11.5, 11.5)
            p.setPen(QPen(self._accent.lighter(115), 2.4))
            p.setBrush(QColor("#F4FAFF"))
            p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#375D79"))
            p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ACCENT_HI), 1.0, Qt.PenStyle.DotLine))
            p.drawRoundedRect(QRectF(0.5, 1.5, w - 1, h - 3), 10, 10)
        p.end()


class HueBar(QWidget):
    hueChanged = Signal(int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._hue = 0
        self._drag = False
        self._margin = 10
        self.setMinimumHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def hue(self) -> int:
        return self._hue

    def set_hue(self, hue: int) -> None:
        self._hue = int(hue) % 360
        self.update()

    def _set_from_x(self, x: float) -> None:
        left = self._margin
        right = self.width() - self._margin
        ratio = max(0.0, min(1.0, (x - left) / max(1.0, right - left)))
        hue = min(359, round(ratio * 359))
        if hue != self._hue:
            self._hue = hue
            self.update()
            self.hueChanged.emit(hue)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._drag = True
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._set_from_x(event.position().x())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag:
            self._set_from_x(event.position().x())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag and event.button() == Qt.MouseButton.LeftButton:
            self._drag = False
            self._set_from_x(event.position().x())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        d = {Qt.Key.Key_Left: -2, Qt.Key.Key_Right: 2, Qt.Key.Key_Up: 2, Qt.Key.Key_Down: -2}.get(event.key())
        if d is not None and self.isEnabled():
            new = max(0, min(359, (self._hue + d) % 360))
            if new != self._hue:
                self._hue = new
                self.update()
                self.hueChanged.emit(new)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cy = h / 2.0
        rect = QRectF(self._margin, cy - 6, w - 2 * self._margin, 12)
        grad = QLinearGradient(rect.left(), 0, rect.right(), 0)
        for i in range(7):
            grad.setColorAt(i / 6.0, QColor.fromHsv((i * 60) % 360, 255, 255))
        clip = QPainterPath()
        clip.addRoundedRect(rect, 6, 6)
        p.save()
        p.setClipPath(clip)
        p.fillRect(rect, QBrush(grad))
        if not self.isEnabled():
            p.fillRect(rect, QColor(9, 11, 18, 140))
        p.restore()
        if self.isEnabled():
            cx = rect.left() + (self._hue / 359.0) * rect.width()
            p.setPen(QPen(QColor(9, 11, 18, 190), 4.0))
            p.setBrush(QColor("#F4FAFF"))
            p.drawEllipse(QPointF(cx, cy), 7.5, 7.5)
            p.setPen(QPen(QColor(255, 255, 255, 190), 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), 8.5, 8.5)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ACCENT_HI), 1.0, Qt.PenStyle.DotLine))
            p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 9, 9)
        p.end()


class ColorField(QWidget):
    svChanged = Signal(float, float)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._hue = 0
        self._s = 1.0
        self._v = 1.0
        self._drag = False
        self.setMinimumHeight(210)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_hue(self, hue: int) -> None:
        self._hue = int(hue) % 360
        self.update()

    def set_sv(self, s: float, v: float) -> None:
        self._s = max(0.0, min(1.0, float(s)))
        self._v = max(0.0, min(1.0, float(v)))
        self.update()

    def _sv_from_pos(self, pos: QPointF) -> tuple[float, float]:
        w = max(1, self.width() - 1)
        h = max(1, self.height() - 1)
        return max(0.0, min(1.0, pos.x() / w)), max(0.0, min(1.0, 1.0 - pos.y() / h))

    def _apply_pos(self, pos: QPointF) -> None:
        s, v = self._sv_from_pos(pos)
        if abs(s - self._s) > 0.0005 or abs(v - self._v) > 0.0005:
            self._s, self._v = s, v
            self.update()
            self.svChanged.emit(s, v)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._drag = True
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._apply_pos(event.position())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag:
            self._apply_pos(event.position())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag and event.button() == Qt.MouseButton.LeftButton:
            self._drag = False
            self._apply_pos(event.position())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self.isEnabled():
            ds = dv = 0.0
            k = event.key()
            if k == Qt.Key.Key_Left:
                ds = -0.02
            elif k == Qt.Key.Key_Right:
                ds = 0.02
            elif k == Qt.Key.Key_Up:
                dv = 0.02
            elif k == Qt.Key.Key_Down:
                dv = -0.02
            if ds or dv:
                self._s = max(0.0, min(1.0, self._s + ds))
                self._v = max(0.0, min(1.0, self._v + dv))
                self.update()
                self.svChanged.emit(self._s, self._v)
                event.accept()
                return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0, 0, self.width(), self.height())
        radius = 18.0
        clip = QPainterPath()
        clip.addRoundedRect(r, radius, radius)
        p.save()
        p.setClipPath(clip)
        base = QColor.fromHsv(self._hue, 255, 255)
        p.fillRect(r, base)
        # Белый слева → насыщенный оттенок справа.
        g1 = QLinearGradient(r.left(), 0, r.right(), 0)
        g1.setColorAt(0.0, QColor(255, 255, 255))
        g1.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(r, QBrush(g1))
        # Чёрный снизу → прозрачный сверху.
        g2 = QLinearGradient(0, r.top(), 0, r.bottom())
        g2.setColorAt(0.0, QColor(0, 0, 0, 0))
        g2.setColorAt(1.0, QColor(0, 0, 0))
        p.fillRect(r, QBrush(g2))
        if not self.isEnabled():
            p.fillRect(r, QColor(9, 11, 18, 150))
        p.restore()
        if self.isEnabled():
            x = min(max(self._s * self.width(), 10.0), self.width() - 10.0)
            y = min(max((1.0 - self._v) * self.height(), 10.0), self.height() - 10.0)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(0, 0, 0, 170), 3.2))
            p.drawEllipse(QPointF(x, y), 8.5, 8.5)
            p.setPen(QPen(QColor("#FFFFFF"), 2.0))
            p.drawEllipse(QPointF(x, y), 8.5, 8.5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 230))
            p.drawEllipse(QPointF(x, y), 2.0, 2.0)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ACCENT_HI), 1.2))
            p.drawRoundedRect(r.adjusted(1.0, 1.0, -1.0, -1.0), radius - 1, radius - 1)
        p.end()


class ColorPicker(QWidget):
    """SV-поле, радужная полоса, hex-поле и RGB-подсказка."""

    colorChanged = Signal(QColor)

    def __init__(self, color: str = "#63D7FF", parent: QWidget | None = None):
        super().__init__(parent)
        self._h = 30
        self._s = 0.8
        self._v = 1.0
        self._color = QColor()
        self._updating = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.field = ColorField()
        layout.addWidget(self.field, 1)
        self.hue = HueBar()
        layout.addWidget(self.hue)
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 2, 0, 0)
        bottom.setSpacing(10)
        self.preview = QLabel()
        self.preview.setFixedSize(42, 42)
        bottom.addWidget(self.preview)
        self.hex_edit = QLineEdit()
        self.hex_edit.setFixedSize(112, 42)
        self.hex_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hex_edit.setPlaceholderText("#63D7FF")
        self.hex_edit.setMaxLength(7)
        self.hex_edit.setToolTip("HEX-цвет, например #63D7FF")
        self.hex_edit.setFont(QFont("Cascadia Mono", 11))
        self.hex_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"^#?[0-9A-Fa-f]{0,6}$"), self.hex_edit))
        bottom.addWidget(self.hex_edit)
        self.rgb_label = make_label("", "caption")
        self.rgb_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bottom.addWidget(self.rgb_label, 1)
        layout.addLayout(bottom)

        self.field.svChanged.connect(self._on_sv)
        self.hue.hueChanged.connect(self._on_hue)
        self.hex_edit.editingFinished.connect(self._on_hex_finished)
        self.set_color(color, emit=False)

    # ---- state
    def color(self) -> QColor:
        return QColor(self._color)

    def hex_color(self) -> str:
        return self._color.name().upper()

    def _recompute(self) -> QColor:
        return QColor.fromHsv(self._h % 360, int(round(self._s * 255)), int(round(self._v * 255)))

    def _refresh_ui(self) -> None:
        self._updating = True
        try:
            self.field.set_hue(self._h)
            self.field.set_sv(self._s, self._v)
            self.hue.set_hue(self._h)
            if not self.hex_edit.hasFocus():
                self.hex_edit.setText(self.hex_color())
            self.hex_edit.setStyleSheet("")
            self.preview.setStyleSheet(
                f"background-color: {self.hex_color()}; border: 1px solid rgba(255,255,255,0.20); border-radius: 13px;"
            )
            self.rgb_label.setText(f"RGB  {self._color.red()} · {self._color.green()} · {self._color.blue()}")
        finally:
            self._updating = False

    def _emit_if_changed(self) -> None:
        new = self._recompute()
        if new.rgb() != self._color.rgb():
            self._color = new
            self._refresh_ui()
            if not self._updating:
                self.colorChanged.emit(QColor(new))

    def set_color(self, color: str | QColor, emit: bool = False) -> None:
        qc = QColor(color) if not isinstance(color, QColor) else QColor(color)
        if not qc.isValid():
            return
        hue = qc.hsvHue()
        if hue < 0:
            hue = self._h
        self._h = hue
        self._s = qc.hsvSaturationF()
        self._v = qc.valueF()
        self._color = qc
        self._refresh_ui()
        if emit:
            self.colorChanged.emit(QColor(qc))

    def _on_sv(self, s: float, v: float) -> None:
        self._s, self._v = s, v
        self._emit_if_changed()

    def _on_hue(self, hue: int) -> None:
        self._h = hue
        self.field.set_hue(hue)
        self._emit_if_changed()

    def _on_hex_finished(self) -> None:
        text = self.hex_edit.text().strip()
        if not text.startswith("#"):
            text = "#" + text
        if len(text) == 4:
            text = "#" + "".join(c * 2 for c in text[1:])
        qc = QColor(text)
        if qc.isValid() and len(text) == 7:
            self.set_color(qc, emit=True)
        else:
            self.hex_edit.setText(self.hex_color())


class SegmentedControl(QWidget):
    changed = Signal(str)

    def __init__(self, options: Sequence[tuple[str, str]] = (), parent: QWidget | None = None, *, object_name: str = "segmented"):
        super().__init__(parent)
        self.setObjectName(object_name)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(3, 3, 3, 3)
        self._layout.setSpacing(3)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        self._value: str | None = None
        self._options: list[tuple[str, str]] = []
        if options:
            self.set_options(options)
        self.setStyleSheet(
            "QWidget#segmented { background-color: #071B2D; border: 1px solid #21445E; border-radius: 12px; }"
            "QPushButton[kind=\"seg\"] { font-size: 12px; padding: 7px 12px 7px 12px; }"
        )

    def set_options(self, options: Sequence[tuple[str, str]], current: str | None = None) -> None:
        for btn in self._buttons.values():
            self._group.removeButton(btn)
            btn.deleteLater()
        self._buttons.clear()
        self._options = list(options)
        for value, label in self._options:
            btn = QPushButton(label)
            btn.setProperty("kind", "seg")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, v=value: self._choose(v))
            self._group.addButton(btn)
            self._layout.addWidget(btn)
            self._buttons[value] = btn
        wanted = current if current is not None else (self._value or (self._options[0][0] if self._options else None))
        self.set_value(wanted or "", emit=False)

    def value(self) -> str:
        return self._value or ""

    def set_value(self, value: str, emit: bool = False) -> None:
        if value not in self._buttons:
            return
        changed = self._value != value
        self._value = value
        with signals_blocked(*self._buttons.values()):
            self._buttons[value].setChecked(True)
        if emit and changed:
            self.changed.emit(value)

    def _choose(self, value: str) -> None:
        current = self._value
        self._value = value
        if current != value:
            self.changed.emit(value)

    def set_option_text(self, value: str, text: str) -> None:
        if value in self._buttons:
            self._buttons[value].setText(text)


class Stepper(QWidget):
    valueChanged = Signal(int)

    def __init__(self, minimum: int = 1, maximum: int = 720, value: int = 30, parent: QWidget | None = None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5)
        self.minus = make_icon_button("minus", "Уменьшить", 14)
        self.minus.setFixedSize(32, 36)
        self.spin = QSpinBox()
        self.spin.setRange(minimum, maximum)
        self.spin.setValue(value)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin.setFixedSize(62, 36)
        self.spin.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.spin.setStyleSheet(
            'QSpinBox { font-family: "Bahnschrift"; font-size: 18px; padding: 2px 4px 2px 4px; '
            'border-radius: 10px; background-color: #071B2D; border: 1px solid #2C5B7A; }'
        )
        self.plus = make_icon_button("plus", "Увеличить", 14)
        self.plus.setFixedSize(32, 36)
        lay.addWidget(self.minus)
        lay.addWidget(self.spin)
        lay.addWidget(self.plus)
        self.minus.clicked.connect(lambda: self.spin.setValue(self.spin.value() - 1))
        self.plus.clicked.connect(lambda: self.spin.setValue(self.spin.value() + 1))
        self.spin.valueChanged.connect(self.valueChanged.emit)

    def value(self) -> int:
        return self.spin.value()

    def setValue(self, value: int) -> None:  # noqa: N802
        self.spin.setValue(value)

    def setRange(self, lo: int, hi: int) -> None:  # noqa: N802
        self.spin.setRange(lo, hi)


class MenuSelect(QPushButton):
    """Кнопка-меню с единственным выбранным значением."""

    valueChanged = Signal(str)

    def __init__(self, options: Sequence[tuple[str, str]], current: str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("kind", "select")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._options: list[tuple[str, str]] = list(options)
        self._value = current or (options[0][0] if options else "")
        self._menu = QMenu(self)
        self.setMenu(self._menu)
        self._actions: list[tuple[str, QAction]] = []
        self._rebuild()
        self._update_text()

    def _rebuild(self) -> None:
        self._menu.clear()
        self._actions = []
        for value, label in self._options:
            act = self._menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(value == self._value)
            act.triggered.connect(lambda checked=False, v=value: self._choose(v))
            self._actions.append((value, act))

    def _update_text(self) -> None:
        label = next((lbl for val, lbl in self._options if val == self._value), "")
        self.setText(label + "   ▾")

    def set_options(self, options: Sequence[tuple[str, str]], current: str | None = None) -> None:
        self._options = list(options)
        if current is not None:
            self._value = current
        if not any(v == self._value for v, _ in self._options):
            self._value = self._options[0][0] if self._options else ""
        self._rebuild()
        self._update_text()

    def set_value(self, value: str, emit: bool = False) -> None:
        if not any(v == value for v, _ in self._options):
            return
        changed = value != self._value
        self._value = value
        for v, act in self._actions:
            act.setChecked(v == value)
        self._update_text()
        if emit and changed:
            self.valueChanged.emit(value)

    def value(self) -> str:
        return self._value

    def _choose(self, value: str) -> None:
        if value != self._value:
            self.set_value(value, emit=False)
            self.valueChanged.emit(value)
        else:
            for v, act in self._actions:
                act.setChecked(v == self._value)


# --------------------------------------------------------------------- compound pieces


class EffectGlyph(QWidget):
    def __init__(self, key: str, size: int = 40, parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        crc = zlib.crc32(self.key.encode("utf-8")) & 0xFFFFFFFF
        hue = crc % 360
        hue2 = (hue + 52 + (crc >> 8) % 70) % 360
        c1 = QColor.fromHsv(hue, 190, 245)
        c2 = QColor.fromHsv(hue2, 195, 170)
        r = QRectF(0, 0, w, h)
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        grad.setColorAt(0.0, c1)
        grad.setColorAt(1.0, c2)
        path = QPainterPath()
        path.addRoundedRect(r, 12, 12)
        p.setClipPath(path)
        p.fillRect(r, QBrush(grad))
        # световые «полосы», детерминированные по id эффекта
        for i in range(3):
            x = ((crc >> (i * 3 + 1)) % 100) / 100.0 * w
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 30 - i * 6))
            p.drawEllipse(QRectF(x - w * 0.42, -h * 0.30 + i * h * 0.37, w * 0.84, h * 0.34))
        # три «диода»
        for i, (fx, fy) in enumerate(((0.26, 0.58), (0.5, 0.41), (0.74, 0.58))):
            p.setBrush(QColor(255, 255, 255, 185 - i * 15))
            p.drawEllipse(QPointF(fx * w, fy * h), 2.4, 2.4)
        p.end()


class DeviceCard(QFrame):
    clicked = Signal()

    def __init__(self, role: str, alias: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.role = role
        self.setObjectName("deviceCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setProperty("selected", False)
        self.setProperty("connected", False)
        self.setFixedHeight(80)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 12, 10)
        row.setSpacing(10)
        self.glyph = DeviceGlyph(role, ACCENT, 44)
        row.addWidget(self.glyph)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        self.alias_label = QLabel(alias)
        self.alias_label.setObjectName("deviceAlias")
        self.state_label = QLabel("не в сети")
        self.state_label.setObjectName("deviceState")
        self.ble_label = QLabel("")
        self.ble_label.setObjectName("deviceBleName")
        for lbl in (self.alias_label, self.state_label, self.ble_label):
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        col.addWidget(self.alias_label)
        col.addWidget(self.state_label)
        col.addWidget(self.ble_label)
        row.addLayout(col, 1)
        self.badge = QLabel("")
        self.badge.setProperty("role", "badge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.hide()
        row.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)
        self._refresh_style()

    def _refresh_style(self) -> None:
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def refresh(self, *, connected: bool, connecting: bool, power: bool, color: str, selected: bool, ble_name: str, address: str, model_id: str = "") -> None:
        set_prop(self, "selected", bool(selected))
        set_prop(self, "connected", bool(connected or connecting))
        self._refresh_style()
        if connected:
            state_text = "в сети · включена" if power else "в сети · выключена"
            state_color = SUCCESS if power else MUTED
        elif connecting:
            state_text = "подключение…"
            state_color = WARNING
        else:
            state_text = "не в сети"
            state_color = MUTED_2
        self.state_label.setText(state_text)
        self.state_label.setStyleSheet(f"color: {state_color}; font-size: 11px;")
        self.ble_label.setText(ble_name.strip() or (address or "поиск устройства…"))
        self.glyph.set_state(color if (connected or connecting) else MUTED_2, dim=not (connected or connecting))
        if model_id:
            self.setToolTip(f"{ble_name.strip()}\n{address}\nID: {model_id}")
        else:
            self.setToolTip(ble_name.strip() or address or "Устройство не найдено")


class CombinedCard(QFrame):
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("combinedCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setProperty("selected", False)
        self.setFixedHeight(48)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(9)
        self.icon_label = QLabel()
        self.icon_label.setPixmap(icons.pixmap("layers", ACCENT_HI, 19))
        self.icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        row.addWidget(self.icon_label)
        self.title = QLabel("Обе вместе")
        self.title.setObjectName("combinedTitle")
        self.hint = QLabel("общее управление")
        self.hint.setObjectName("combinedHint")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for w in (self.title, self.hint):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        row.addWidget(self.title)
        row.addStretch(1)
        row.addWidget(self.hint)

    def refresh(self, selected: bool, online: int) -> None:
        set_prop(self, "selected", bool(selected))
        self.style().unpolish(self)
        self.style().polish(self)
        self.hint.setText("общее управление" if online == 2 else f"{online} из 2 в сети")
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class SettingRow(QFrame):
    def __init__(self, title: str, subtitle: str, control: QWidget, *, last: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("settingRow")
        self.setProperty("last", bool(last))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 13, 0, 13)
        row.setSpacing(14)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("settingTitle")
        self.sub_label = QLabel(subtitle)
        self.sub_label.setObjectName("settingSub")
        self.sub_label.setWordWrap(True)
        col.addWidget(self.title_label)
        col.addWidget(self.sub_label)
        row.addLayout(col, 1)
        self.control = control
        row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)


class Toast(QLabel):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._effect.setOpacity(1.0)
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(180)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)
        self._anim.finished.connect(self._on_anim_finished)
        self._fading_out = False

    def show_message(self, text: str, tone: str = "info", duration: int = 3200) -> None:
        self._anim.stop()
        self._fading_out = False
        self.setText(text)
        self.setProperty("tone", tone if tone in ("success", "warning", "error") else "info")
        repolish_widget(self)
        self.setMaximumWidth(max(280, self.parentWidget().width() - 100))
        self.adjustSize()
        x = max(20, (self.parentWidget().width() - self.width()) // 2)
        y = max(20, self.parentWidget().height() - self.height() - 32)
        self.move(x, y)
        self._effect.setOpacity(0.0)
        self.raise_()
        self.show()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._timer.start(max(1200, duration))

    def _fade_out(self) -> None:
        self._fading_out = True
        self._anim.stop()
        self._anim.setStartValue(self._effect.opacity())
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _on_anim_finished(self) -> None:
        if self._fading_out:
            self.hide()


class Spinner(QWidget):
    def __init__(self, size: int = 22, color: str = ACCENT, parent: QWidget | None = None):
        super().__init__(parent)
        self._angle = 0
        self._color = QColor(color)
        self.setFixedSize(size, size)
        self._timer = QTimer(self)
        self._timer.setInterval(36)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self) -> None:
        self._angle = (self._angle + 9) % 360
        self.update()

    def stop(self) -> None:
        self._timer.stop()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = min(self.width(), self.height())
        pen_w = max(1.8, w * 0.10)
        for i in range(12):
            a = (i * 30 + self._angle) % 360
            col = QColor(self._color)
            col.setAlpha(35 + int(200 * (i / 11.0)))
            p.setPen(QPen(col, pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            r = w * 0.34
            cx = cy = w / 2.0
            angle = math.radians(a)
            p.drawLine(
                QPointF(cx + r * 0.70 * math.cos(angle), cy + r * 0.70 * math.sin(angle)),
                QPointF(cx + r * math.cos(angle), cy + r * math.sin(angle)),
            )
        p.end()
