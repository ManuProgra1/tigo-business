"""Paletas, hojas de estilo e iconos vectoriales de TIGO BUSINESS."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer

TIGO_BLUE = "#0A67C7"
TIGO_BLUE_DARK = "#074A91"
TIGO_MAGENTA = "#E6007E"
TIGO_ORANGE = "#FF8A00"

THEMES = {
    "dark": {
        "window": "#0C141F",
        "surface": "#131E2B",
        "elevated": "#1A2836",
        "hover": "#22344A",
        "border": "#22344A",
        "text": "#E8EFF7",
        "muted": "#90A4B8",
        "accent": TIGO_BLUE,
        "accent_text": "#FFFFFF",
        "danger": "#FF5C74",
        "success": "#39C389",
    },
    "light": {
        "window": "#F3F6FA",
        "surface": "#FFFFFF",
        "elevated": "#FFFFFF",
        "hover": "#E7EEF7",
        "border": "#D3DDEA",
        "text": "#10202F",
        "muted": "#5D7288",
        "accent": TIGO_BLUE,
        "accent_text": "#FFFFFF",
        "danger": "#D32F4A",
        "success": "#1E9E6A",
    },
}


def palette(theme: str) -> dict:
    return THEMES.get(theme, THEMES["dark"])


def stylesheet(theme: str) -> str:
    c = palette(theme)
    return f"""
    * {{ outline: none; }}
    QWidget {{
        background: {c['window']};
        color: {c['text']};
        font-family: "Segoe UI", "Inter", "Arial";
        font-size: 13px;
    }}
    QMainWindow, QDialog {{ background: {c['window']}; }}
    QToolBar {{ background: {c['surface']}; border: none; padding: 4px 8px; spacing: 4px; }}
    QStatusBar {{ background: {c['surface']}; color: {c['muted']}; border-top: 1px solid {c['border']}; }}
    QTabWidget::pane {{ border: none; background: {c['surface']}; }}
    QTabBar {{ background: {c['surface']}; qproperty-drawBase: 0; }}
    QTabBar::tab {{
        background: transparent;
        color: {c['muted']};
        padding: 8px 12px;
        margin: 4px 2px 0 0;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        max-width: 240px;
        min-width: 120px;
    }}
    QTabBar::tab:hover {{ background: {c['hover']}; color: {c['text']}; }}
    QTabBar::tab:selected {{
        background: {c['elevated']};
        color: {c['text']};
        border-top: 2px solid {c['accent']};
    }}
    QTabBar::close-button {{ image: none; border-radius: 6px; }}
    QTabBar::close-button:hover {{ background: {c['hover']}; }}
    QLineEdit {{
        background: {c['elevated']};
        border: 1px solid {c['border']};
        border-radius: 16px;
        padding: 7px 14px;
        selection-background-color: {c['accent']};
        color: {c['text']};
    }}
    QLineEdit:focus {{ border: 1px solid {c['accent']}; }}
    QPushButton {{
        background: {c['elevated']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 7px 14px;
        color: {c['text']};
    }}
    QPushButton:hover {{ background: {c['hover']}; }}
    QPushButton:disabled {{ color: {c['muted']}; }}
    QPushButton#primary {{
        background: {c['accent']};
        border: 1px solid {c['accent']};
        color: {c['accent_text']};
        font-weight: 600;
    }}
    QPushButton#primary:hover {{ background: {TIGO_BLUE_DARK if theme == 'dark' else '#0857A8'}; }}
    QToolButton {{
        background: transparent;
        border: none;
        border-radius: 8px;
        padding: 6px;
        color: {c['text']};
    }}
    QToolButton:hover {{ background: {c['hover']}; }}
    QToolButton:pressed {{ background: {c['border']}; }}
    QToolButton::menu-indicator {{ image: none; }}
    QToolButton#star:checked {{ color: {TIGO_ORANGE}; }}
    QMenu {{
        background: {c['elevated']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 6px;
    }}
    QMenu::item {{ padding: 7px 24px 7px 12px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {c['accent']}; color: {c['accent_text']}; }}
    QMenu::separator {{ height: 1px; background: {c['border']}; margin: 6px 8px; }}
    QListWidget, QTreeWidget, QTableWidget, QTextBrowser, QPlainTextEdit {{
        background: {c['surface']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 4px;
    }}
    QListWidget::item {{ padding: 8px; border-radius: 6px; }}
    QListWidget::item:selected, QTreeWidget::item:selected {{ background: {c['accent']}; color: {c['accent_text']}; }}
    QListWidget::item:hover {{ background: {c['hover']}; }}
    QTreeWidget::item {{ padding: 6px; }}
    QHeaderView::section {{
        background: {c['elevated']};
        color: {c['muted']};
        border: none;
        padding: 6px;
    }}
    QComboBox, QSpinBox, QFontComboBox {{
        background: {c['elevated']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 6px 10px;
        min-height: 18px;
    }}
    QComboBox QAbstractItemView {{
        background: {c['elevated']};
        border: 1px solid {c['border']};
        selection-background-color: {c['accent']};
    }}
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 16px; height: 16px;
        border: 1px solid {c['border']};
        border-radius: 4px;
        background: {c['elevated']};
    }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}
    QGroupBox {{
        border: 1px solid {c['border']};
        border-radius: 10px;
        margin-top: 14px;
        padding: 12px;
        font-weight: 600;
    }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px; color: {c['muted']}; }}
    QProgressBar {{
        background: {c['hover']};
        border: none;
        border-radius: 3px;
        height: 6px;
        text-align: center;
    }}
    QProgressBar::chunk {{ background: {c['accent']}; border-radius: 3px; }}
    QProgressBar#download {{ height: 10px; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 5px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {c['muted']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {c['border']}; border-radius: 5px; min-width: 30px; }}
    QLabel#hint {{ color: {c['muted']}; }}
    QLabel#title {{ font-size: 20px; font-weight: 700; }}
    QLabel#brand {{ font-size: 15px; font-weight: 700; letter-spacing: 1px; }}
    QFrame#bookbar {{ background: {c['surface']}; border-bottom: 1px solid {c['border']}; }}
    QSplitter::handle {{ background: {c['border']}; }}
    QTabWidget::tab-bar {{ alignment: left; }}
    QToolTip {{
        background: {c['elevated']};
        color: {c['text']};
        border: 1px solid {c['border']};
        padding: 4px;
    }}
    """


_ICON_PATHS = {
    "back": "M15 5l-7 7 7 7",
    "close": "M6 6l12 12M18 6L6 18",
    "stop": "M6 6h12v12H6z",
    "forward": "M9 5l7 7-7 7",
    "reload": "M19 12a7 7 0 1 1-2.05-4.95M19 4v4h-4",
    "home": "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
    "star": "M12 3l2.7 5.7 6.3.9-4.6 4.4 1.1 6.2L12 17.3 6.5 20.2l1.1-6.2L3 9.6l6.3-.9z",
    "menu": "M4 7h16M4 12h16M4 17h16",
    "download": "M12 3v12m0 0l-5-5m5 5l5-5M4 21h16",
    "plus": "M12 5v14M5 12h14",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    "lock": "M7 11V8a5 5 0 0 1 10 0v3M5 11h14v10H5z",
    "book": "M5 4h9a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z M17 7h2v13H8",
    "history": "M12 7v5l4 2M4 12a8 8 0 1 0 3-6.3M4 4v4h4",
    "settings": "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2",
    "key": "M15 7a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM11 11L3 19v2h3v-2h2v-2h2l1-1",
    "incognito": "M6 10h12l-2 8H8zM4 10l2-5h12l2 5M3 19h18M9 14h6",
    "trash": "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "folder": "M3 6h7l2 2h9v11H3z",
    "print": "M7 9V3h10v6M7 18H4v-7h16v7h-3M7 14h10v7H7z",
    "zoom": "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4M8 11h6M11 8v6",
}


def icon(name: str, color: str = "#E8EFF7", size: int = 40) -> QIcon:
    path = _ICON_PATHS.get(name, _ICON_PATHS["globe"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" '
        f'stroke-linejoin="round"><path d="{path}"/></svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    from PySide6.QtGui import QPainter

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


LOGO_SVG = f"""
<svg xmlns="http://www.w3.org/2000/svg" width="360" height="72" viewBox="0 0 360 72">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{TIGO_BLUE}"/>
      <stop offset="1" stop-color="{TIGO_MAGENTA}"/>
    </linearGradient>
  </defs>
  <rect x="2" y="8" width="56" height="56" rx="16" fill="url(#g)"/>
  <text x="30" y="50" font-family="Segoe UI, Arial" font-size="34" font-weight="700"
        fill="#ffffff" text-anchor="middle">T</text>
  <text x="70" y="38" font-family="Segoe UI, Arial" font-size="26" font-weight="700"
        fill="#0A67C7">TIGO</text>
  <text x="70" y="60" font-family="Segoe UI, Arial" font-size="14" font-weight="600"
        letter-spacing="3" fill="#8FA3B8">BUSINESS</text>
</svg>
"""


def logo_pixmap(width: int = 180) -> QPixmap:
    """Logotipo horizontal dibujado con QPainter (sin depender de SVG de texto)."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QFont, QLinearGradient, QPainter, QPen

    height = int(width * 72 / 360)
    scale = width / 360.0
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.TextAntialiasing)

    gradient = QLinearGradient(0, 0, 60 * scale, 64 * scale)
    gradient.setColorAt(0, QColor(TIGO_BLUE))
    gradient.setColorAt(1, QColor(TIGO_MAGENTA))
    painter.setBrush(gradient)
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(QRectF(2 * scale, 8 * scale, 56 * scale, 56 * scale), 16 * scale, 16 * scale)

    mark_font = QFont("Segoe UI", 1, QFont.Bold)
    mark_font.setPixelSize(int(34 * scale))
    painter.setFont(mark_font)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(QRectF(2 * scale, 6 * scale, 56 * scale, 56 * scale), Qt.AlignCenter, "T")

    brand_font = QFont("Segoe UI", 1, QFont.Bold)
    brand_font.setPixelSize(int(26 * scale))
    painter.setFont(brand_font)
    painter.setPen(QColor(TIGO_BLUE))
    painter.drawText(QRectF(70 * scale, 10 * scale, 240 * scale, 30 * scale), Qt.AlignLeft | Qt.AlignVCenter, "TIGO")

    sub_font = QFont("Segoe UI", 1, QFont.DemiBold)
    sub_font.setPixelSize(int(13 * scale))
    sub_font.setLetterSpacing(QFont.AbsoluteSpacing, 3.4 * scale)
    painter.setFont(sub_font)
    painter.setPen(QColor("#8FA3B8"))
    painter.drawText(
        QRectF(70 * scale, 40 * scale, 260 * scale, 22 * scale),
        Qt.AlignLeft | Qt.AlignVCenter,
        "BUSINESS",
    )
    painter.end()
    return pixmap


def logo_pixmap_scaled(width: int = 150) -> QPixmap:
    """Logo listo para pantallas HiDPI (pixeles fisicos + factor de escala)."""
    from PySide6.QtGui import QGuiApplication

    screen = QGuiApplication.primaryScreen()
    dpr = float(screen.devicePixelRatio()) if screen is not None else 1.0
    pixmap = logo_pixmap(int(round(width * dpr)))
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def logo_pixmap_icon(width: int = 150) -> QIcon:
    """Logo horizontal encajado en 150x30 sin deformar el texto."""
    pixmap = logo_pixmap(width)
    return QIcon(pixmap.scaled(width, int(width * 0.2), Qt.KeepAspectRatio, Qt.SmoothTransformation))


def logo_icon() -> QIcon:
    from PySide6.QtGui import QPainter

    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QPainter

    renderer = QSvgRenderer(QByteArray(LOGO_SVG.encode("utf-8")))
    pixmap = QPixmap(512, 512)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    # Fondo redondeado con degradado corporativo + marca T.
    from PySide6.QtGui import QLinearGradient

    gradient = QLinearGradient(0, 0, 512, 512)
    gradient.setColorAt(0, QColor(TIGO_BLUE))
    gradient.setColorAt(1, QColor(TIGO_MAGENTA))
    painter.setBrush(gradient)
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(32, 32, 448, 448, 120, 120)
    painter.setPen(QColor("#ffffff"))
    font = painter.font()
    font.setPointSize(210)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(QRectF(32, 32, 448, 448), Qt.AlignCenter, "T")
    painter.end()
    return QIcon(pixmap)
