"""Виджеты-индикаторы для страницы «Датчики»."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..theme import ACCENT, ACCENT_HI, BORDER, DANGER, TEXT, WARNING


class LevelMeter(QWidget):
    """Сегментный индикатор уровня голоса с маркером порога и пика."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._level = 0.0
        self._peak = 0.0
        self._threshold = 33.0
        self._voice = False
        self.setMinimumHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def set_level(self, level: float, peak: float, voice: bool = False) -> None:
        new = (max(0.0, min(100.0, float(level))), max(0.0, min(100.0, float(peak))), bool(voice))
        old = (self._level, self._peak, self._voice)
        if new != old:
            self._level, self._peak, self._voice = new
            self.update()

    def set_threshold(self, percent: float) -> None:
        percent = max(0.0, min(100.0, float(percent)))
        if abs(percent - self._threshold) > 0.05:
            self._threshold = percent
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        gap = 3.0
        margin = 2.0
        n = 48
        seg_w = (w - 2 * margin - gap * (n - 1)) / n
        seg_h = min(26.0, h - 12.0)
        y = (h - seg_h) / 2.0
        peak_i = round(self._peak / 100.0 * (n - 1))
        for i in range(n):
            fraction = i / (n - 1)
            x = margin + i * (seg_w + gap)
            active = self._level > 0.05 and fraction * 100.0 <= self._level + 0.1
            if active:
                if fraction >= 0.92:
                    col = QColor(DANGER)
                elif fraction >= 0.78:
                    col = QColor(WARNING)
                else:
                    col = QColor(ACCENT)
                if fraction > 0.78:
                    mix = max(0.0, (fraction - 0.78) / 0.22)
                    col = QColor(
                        int(ACCENT.red() + (col.red() - ACCENT.red()) * mix),
                        int(ACCENT.green() + (col.green() - ACCENT.green()) * mix),
                        int(ACCENT.blue() + (col.blue() - ACCENT.blue()) * mix),
                    )
            else:
                col = QColor("#183B55")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(x, y, max(1.0, seg_w), seg_h), 2.1, 2.1)
        # Пиковый маркер
        if self._peak > 0.5 and 0 <= peak_i < n:
            x = margin + peak_i * (seg_w + gap)
            p.setBrush(QColor(TEXT))
            p.drawRoundedRect(QRectF(x - 1.0, y - 4.0, seg_w + 2.0, seg_h + 8.0), 2.3, 2.3)
        # Маркер порога чувствительности
        tx = margin + (self._threshold / 100.0) * (w - 2 * margin)
        p.setPen(QPen(QColor(ACCENT_HI), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(int(tx), int(y - 7), int(tx), int(h - 2))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACCENT_HI))
        p.drawEllipse(QRectF(tx - 2.5, y - 9.5, 5.0, 5.0))
        p.end()
