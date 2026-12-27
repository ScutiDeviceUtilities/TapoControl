"""The app logo, painted in code: window, tray and the packaged .ico."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

ACCENT = "#287351"


def power_icon(color: str = ACCENT) -> QIcon:
    """Paint at several sizes so window and tray icons remain sharp."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 32, size / 32)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRectF(1, 1, 30, 30), 8, 8)
        foreground = "#ffffff" if QColor(color).lightness() < 128 else "#132137"
        painter.setPen(QPen(QColor(foreground), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(8, 8, 16, 17), 135 * 16, 270 * 16)
        painter.drawLine(16, 7, 16, 16)
        painter.end()
        icon.addPixmap(pixmap)
    return icon
