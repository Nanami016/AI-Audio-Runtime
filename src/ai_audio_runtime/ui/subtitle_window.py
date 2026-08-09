"""Always-on-top subtitle overlay window using PySide6.

Renders translucent captions near the bottom of the screen.
The main processing thread pushes subtitle segments via Qt signals.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont, QColor, QPalette
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QApplication


class SubtitleWindow(QWidget):
    """Frameless, always-on-top, semi-transparent subtitle overlay."""

    subtitle_received = Signal(str, str)  # original, translated

    def __init__(self, max_lines: int = 4):
        super().__init__()
        self._max_lines = max_lines
        self._line_count = 0
        self._init_ui()

    def _init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 12, 24, 12)
        layout.setSpacing(2)

        self._status_label = QLabel("Ready")
        self._status_label.setFont(QFont("PingFang SC", 11))
        self._status_label.setStyleSheet("color: rgba(150, 200, 255, 200);")
        layout.addWidget(self._status_label)

        self._text_label = QLabel("")
        self._text_label.setFont(QFont("PingFang SC", 18, QFont.Weight.Bold))
        self._text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text_label.setWordWrap(True)
        self._text_label.setMaximumWidth(900)
        self._text_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 240);
                background-color: rgba(0, 0, 0, 180);
                border-radius: 8px;
                padding: 10px 20px;
            }
        """)
        layout.addWidget(self._text_label, alignment=Qt.AlignmentFlag.AlignCenter)

        self.subtitle_received.connect(self._on_subtitle)

        self._position_bottom_center()

    def _position_bottom_center(self):
        app = QApplication.instance()
        if not app:
            return
        screen = app.primaryScreen().availableGeometry()
        self.adjustSize()
        w = max(self.width(), 600)
        h = max(self.height(), 80)
        x = screen.x() + (screen.width() - w) // 2
        y = screen.y() + screen.height() - h - 80
        self.setGeometry(x, y, w, h)

    def set_status(self, status: str):
        self._status_label.setText(status)

    def show_subtitle(self, original: str, translated: str):
        self.subtitle_received.emit(original, translated)

    def _on_subtitle(self, original: str, translated: str):
        display = translated if translated else original
        self._text_label.setText(display)
        self.adjustSize()
        self._position_bottom_center()
        self.raise_()
