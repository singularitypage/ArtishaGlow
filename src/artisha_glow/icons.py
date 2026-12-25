"""Иконки интерфейса (Lucide, ISC License — https://lucide.dev)."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICONS: dict[str, str] = {
    'circle-x': '<circle cx="12" cy="12" r="10" />\n  <path d="m15 9-6 6" />\n  <path d="m9 9 6 6" />',
    'shield': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" />',
    'trash': '<path d="M10 11v6" />\n  <path d="M14 11v6" />\n  <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />\n  <path d="M3 6h18" />\n  <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />',
    'power': '<path d="M12 2v10" />\n  <path d="M18.4 6.6a9 9 0 1 1-12.77.04" />',
    'sliders-horizontal': '<path d="M10 5H3" />\n  <path d="M12 19H3" />\n  <path d="M14 3v4" />\n  <path d="M16 17v4" />\n  <path d="M21 12h-9" />\n  <path d="M21 19h-5" />\n  <path d="M21 5h-7" />\n  <path d="M8 10v4" />\n  <path d="M8 12H3" />',
    'sparkles': '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z" />\n  <path d="M20 2v4" />\n  <path d="M22 4h-4" />\n  <circle cx="4" cy="20" r="2" />',
    'clock-3': '<circle cx="12" cy="12" r="10" />\n  <path d="M12 6v6h4" />',
    'settings': '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915" />\n  <circle cx="12" cy="12" r="3" />',
    'radar': '<path d="M19.07 4.93A10 10 0 0 0 6.99 3.34" />\n  <path d="M4 6h.01" />\n  <path d="M2.29 9.62a10 10 0 1 0 19.02-1.27" />\n  <path d="M16.24 7.76a6 6 0 1 0-8.01 8.91" />\n  <path d="M12 18h.01" />\n  <path d="M17.99 11.66a6 6 0 0 1-2.22 5.01" />\n  <circle cx="12" cy="12" r="2" />\n  <path d="m13.41 10.59 5.66-5.66" />',
    'plus': '<path d="M5 12h14" />\n  <path d="M12 5v14" />',
    'pencil': '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z" />\n  <path d="m15 5 4 4" />',
    'star': '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z" />',
    'search': '<path d="m21 21-4.34-4.34" />\n  <circle cx="11" cy="11" r="8" />',
    'x': '<path d="M18 6 6 18" />\n  <path d="m6 6 12 12" />',
    'check': '<path d="M20 6 9 17l-5-5" />',
    'copy': '<rect width="14" height="14" x="8" y="8" rx="2" ry="2" />\n  <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />',
    'folder-open': '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2" />',
    'info': '<circle cx="12" cy="12" r="10" />\n  <path d="M12 16v-4" />\n  <path d="M12 8h.01" />',
    'zap': '<path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z" />',
    'sun': '<circle cx="12" cy="12" r="4" />\n  <path d="M12 2v2" />\n  <path d="M12 20v2" />\n  <path d="m4.93 4.93 1.41 1.41" />\n  <path d="m17.66 17.66 1.41 1.41" />\n  <path d="M2 12h2" />\n  <path d="M20 12h2" />\n  <path d="m6.34 17.66-1.41 1.41" />\n  <path d="m19.07 4.93-1.41 1.41" />',
    'wifi': '<path d="M12 20h.01" />\n  <path d="M2 8.82a15 15 0 0 1 20 0" />\n  <path d="M5 12.859a10 10 0 0 1 14 0" />\n  <path d="M8.5 16.429a5 5 0 0 1 7 0" />',
    'refresh-cw': '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />\n  <path d="M21 3v5h-5" />\n  <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />\n  <path d="M8 16H3v5" />',
    'minus': '<path d="M5 12h14" />',
    'chevron-right': '<path d="m9 18 6-6-6-6" />',
    'chevron-down': '<path d="m6 9 6 6 6-6" />',
    'mic': '<path d="M12 19v3" />\n  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />\n  <rect x="9" y="2" width="6" height="13" rx="3" />',
    'play': '<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z" />',
    'timer': '<line x1="10" x2="14" y1="2" y2="2" />\n  <line x1="12" x2="15" y1="14" y2="11" />\n  <circle cx="12" cy="14" r="8" />',
    'palette': '<path d="M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z" />\n  <circle cx="13.5" cy="6.5" r=".5" fill="currentColor" />\n  <circle cx="17.5" cy="10.5" r=".5" fill="currentColor" />\n  <circle cx="6.5" cy="12.5" r=".5" fill="currentColor" />\n  <circle cx="8.5" cy="7.5" r=".5" fill="currentColor" />',
    'lightbulb': '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5" />\n  <path d="M9 18h6" />\n  <path d="M10 22h4" />',
    'bluetooth': '<path d="m7 7 10 10-5 5V2l5 5L7 17" />',
    'external-link': '<path d="M15 3h6v6" />\n  <path d="M10 14 21 3" />\n  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />',
    'rotate-ccw': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" />\n  <path d="M3 3v5h5" />',
    'circle-check': '<circle cx="12" cy="12" r="10" />\n  <path d="m16 9-5.5 5.5L8 12" />',
    'list-plus': '<path d="M16 5H3" />\n  <path d="M11 12H3" />\n  <path d="M16 19H3" />\n  <path d="M18 9v6" />\n  <path d="M21 12h-6" />',
    'sliders-vertical': '<path d="M10 8h4" />\n  <path d="M12 21v-9" />\n  <path d="M12 8V3" />\n  <path d="M17 16h4" />\n  <path d="M19 12V3" />\n  <path d="M19 21v-5" />\n  <path d="M3 14h4" />\n  <path d="M5 10V3" />\n  <path d="M5 21v-7" />',
    'grip': '<circle cx="12" cy="5" r="1" />\n  <circle cx="19" cy="5" r="1" />\n  <circle cx="5" cy="5" r="1" />\n  <circle cx="12" cy="12" r="1" />\n  <circle cx="19" cy="12" r="1" />\n  <circle cx="5" cy="12" r="1" />\n  <circle cx="12" cy="19" r="1" />\n  <circle cx="19" cy="19" r="1" />\n  <circle cx="5" cy="19" r="1" />',
    'list-filter': '<path d="M2 5h20" />\n  <path d="M6 12h12" />\n  <path d="M9 19h6" />',
    'tally-5': '<path d="M4 4v16" />\n  <path d="M9 4v16" />\n  <path d="M14 4v16" />\n  <path d="M19 4v16" />\n  <path d="M22 6 2 18" />',
    'circle-slash-2': '<circle cx="12" cy="12" r="10" />\n  <path d="M22 2 2 22" />',
    'speaker': '<rect width="16" height="20" x="4" y="2" rx="2" />\n  <path d="M12 6h.01" />\n  <circle cx="12" cy="14" r="4" />\n  <path d="M12 14h.01" />',
    'volume-2': '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z" />\n  <path d="M16 9a5 5 0 0 1 0 6" />\n  <path d="M19.364 18.364a9 9 0 0 0 0-12.728" />',
    'monitor': '<rect width="20" height="14" x="2" y="3" rx="2" />\n  <line x1="8" x2="16" y1="21" y2="21" />\n  <line x1="12" x2="12" y1="17" y2="21" />',
    'activity': '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2" />',
    'circle-dot': '<circle cx="12" cy="12" r="1" />\n  <circle cx="12" cy="12" r="10" />',
    'loader-circle': '<path d="M21 12a9 9 0 1 1-6.219-8.56" />',
}

def icon_svg(name: str, color: str = "#F2F8FC", stroke: float = 1.9) -> bytes:
    inner = ICONS.get(name, ICONS.get("sparkles", ""))
    inner = inner.replace("currentColor", color)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>').encode("utf-8")

def pixmap(name: str, color: str = "#F2F8FC", size: int = 20, stroke: float = 1.9) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(icon_svg(name, color, stroke)))
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    from PySide6.QtGui import QPainter
    painter = QPainter(pm)
    renderer.render(painter)
    painter.end()
    return pm

def icon(name: str, color: str = "#F2F8FC", size: int = 20, stroke: float = 1.9) -> QIcon:
    return QIcon(pixmap(name, color, size, stroke))


def filled_pixmap(name: str, color: str = "#63D7FF", size: int = 18, stroke: float = 1.9) -> QPixmap:
    """Залитая версия контурной иконки (например, избранная звезда)."""
    inner = ICONS.get(name, "")
    inner = inner.replace("currentColor", color)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{color}" stroke="{color}" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    ).encode("utf-8")
    renderer = QSvgRenderer(QByteArray(svg))
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    from PySide6.QtGui import QPainter
    painter = QPainter(pm)
    renderer.render(painter)
    painter.end()
    return pm
