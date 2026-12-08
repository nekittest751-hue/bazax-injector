from __future__ import annotations

import asyncio
import random
from typing import Callable

from PyQt5.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QTextCursor
from PyQt5.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu, QProgressBar,
    QPushButton, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget,
)

from config import APP_NAME, APP_VERSION, resolve_endpoints

STYLE = """
QWidget#Root { background: #0b0b0d; }
QWidget { color: #e8e8ea; font-family: 'Segoe UI'; font-size: 12px; }
#TitleBar { background: #111114; border-bottom: 1px solid #1f1f24; }
#Brand { color: #ff2d3f; font-size: 15px; font-weight: 800; letter-spacing: 2px; }
#Version { color: #55555f; font-size: 10px; }
#WinBtn { background: transparent; color: #9a9aa5; font-size: 13px; border: none; width: 34px; }
#WinBtn:hover { background: #1d1d22; color: #fff; }
#WinClose:hover { background: #c0182a; color: #fff; }
#Card { background: #101014; border: 1px solid #1c1c22; border-radius: 10px; }
#SectionTitle { color: #8a8a96; font-size: 10px; font-weight: 700; letter-spacing: 1.6px; }
#Script { background: #08080a; border: 1px solid #1c1c22; border-radius: 8px; color: #d8d8de; font-family: 'Consolas'; font-size: 12px; padding: 8px; }
#Log { background: #08080a; border: 1px solid #1c1c22; border-radius: 8px; color: #7d7d88; font-family: 'Consolas'; font-size: 11px; padding: 6px; }
#Exec { background: #e01b24; color: #fff; border: none; border-radius: 8px; font-weight: 800; letter-spacing: 1.4px; padding: 12px; }
#Exec:hover { background: #ff2d3f; }
#Exec:disabled { background: #5a1218; color: #b98087; }
#Pill { border-radius: 9px; padding: 3px 10px; font-size: 10px; font-weight: 700; }
#Footer { color: #4c4c56; font-size: 10px; }
QProgressBar { background: #131317; border: none; border-radius: 3px; height: 6px; }
QProgressBar::chunk { background: #e01b24; border-radius: 3px; }
"""

FAKE_STEPS = [
    "Scanning process list...", "RobloxPlayerBeta.exe found (pid {pid})",
    "Checking Hyperion / Byfron state...", "Allocating memory block ({kb} KB)",
    "Resolving module base addresses...", "Writing payload...",
    "Patching import table...", "Flushing instruction cache...",
    "Calling entry point...", "Handshake complete",
]

SCRIPT_SAMPLE = """-- BazaX | Lua Sandbox
local Players = game:GetService("Players")
local lp = Players.LocalPlayer

print("[BazaX] injected for", lp.Name)
lp.CharacterAdded:Connect(function(char)
    local hrp = char:WaitForChild("HumanoidRootPart")
    hrp.CFrame = hrp.CFrame * CFrame.new(0, 3, 0)
end)
"""


def _make_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor("#0b0b0d"))
    painter.setPen(QColor("#e01b24"))
    painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
    font = QFont("Segoe UI", 26, QFont.Black)
    painter.setFont(font)
    painter.setPen(QColor("#ff2d3f"))
    painter.drawText(pix.rect(), Qt.AlignCenter, "B")
    painter.end()
    return QIcon(pix)


class TitleBar(QWidget):
    def __init__(self, window: "BazaXWindow") -> None:
        super().__init__()
        self.window = window
        self.setObjectName("TitleBar")
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 0, 0)
        layout.setSpacing(8)

        brand = QLabel(APP_NAME.upper())
        brand.setObjectName("Brand")
        version = QLabel(f"v{APP_VERSION}")
        version.setObjectName("Version")

        layout.addWidget(brand)
        layout.addWidget(version)
        layout.addStretch(1)

        self.status = QLabel("OFFLINE")
        self.status.setObjectName("Pill")
        self._paint_status(False)
        layout.addWidget(self.status)
        layout.addSpacing(10)

        for text, slot, name in (
            ("\u2013", window.showMinimized, "WinBtn"),
            ("\u2715", window.close_to_tray, "WinBtn WinClose"),
        ):
            btn = QPushButton(text)
            btn.setObjectName(name)
            btn.setFixedHeight(44)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(slot)
            layout.addWidget(btn)

        self._drag: QPoint | None = None

    def _paint_status(self, online: bool) -> None:
        if online:
            self.status.setText("CONNECTED")
            self.status.setStyleSheet("background:#12351d; color:#4ade80;")
        else:
            self.status.setText("OFFLINE")
            self.status.setStyleSheet("background:#2a1215; color:#ff5c6c;")

    def set_online(self, online: bool) -> None:
        self._paint_status(online)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPos() - self.window.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.window.move(event.globalPos() - self._drag)

    def mouseReleaseEvent(self, event) -> None:
        self._drag = None


class BazaXWindow(QMainWindow):
    log_signal = pyqtSignal(str)
    status_signal = pyqtSignal(bool, str)

    def __init__(self, submit: Callable[[str], None]) -> None:
        super().__init__()
        self.submit = submit
        self._fake_timer: QTimer | None = None
        self._fake_index = 0

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(_make_icon())
        self.resize(560, 640)

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_bar = TitleBar(self)
        outer.addWidget(self.title_bar)

        body = QVBoxLayout()
        body.setContentsMargins(18, 16, 18, 16)
        body.setSpacing(12)
        outer.addLayout(body)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 14)
        card_layout.setSpacing(8)

        caption = QLabel("SCRIPT EDITOR")
        caption.setObjectName("SectionTitle")
        card_layout.addWidget(caption)

        self.script = QTextEdit()
        self.script.setObjectName("Script")
        self.script.setMinimumHeight(190)
        self.script.setPlainText(SCRIPT_SAMPLE)
        card_layout.addWidget(self.script)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        card_layout.addWidget(self.progress)

        self.execute_btn = QPushButton("EXECUTE")
        self.execute_btn.setObjectName("Exec")
        self.execute_btn.setCursor(Qt.PointingHandCursor)
        self.execute_btn.clicked.connect(self.on_execute)
        card_layout.addWidget(self.execute_btn)
        body.addWidget(card)

        log_caption = QLabel("INJECTION LOG")
        log_caption.setObjectName("SectionTitle")
        body.addWidget(log_caption)

        self.log_view = QTextEdit()
        self.log_view.setObjectName("Log")
        self.log_view.setReadOnly(True)
        body.addWidget(self.log_view, 1)

        self.footer = QLabel("hwid: — | server: —")
        self.footer.setObjectName("Footer")
        body.addWidget(self.footer)

        self.log_signal.connect(self._append_log)
        self.status_signal.connect(self._apply_status)

        self.tray = QSystemTrayIcon(_make_icon(), self)
        menu = QMenu()
        menu.addAction("Show", self.restore_from_tray)
        menu.addAction("Execute", self.on_execute)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.restore_from_tray() if reason == QSystemTrayIcon.DoubleClick else None
        )
        self.tray.show()

    def bind_meta(self, hwid: str, server: str) -> None:
        self.footer.setText(f"hwid: {hwid[:16]}… | server: {server}")

    def push_status(self, online: bool, text: str) -> None:
        self.status_signal.emit(online, text)

    def push_log(self, text: str) -> None:
        self.log_signal.emit(text)

    def close_to_tray(self) -> None:
        self.hide()
        self.tray.showMessage(APP_NAME, "Minimized to tray", QSystemTrayIcon.Information, 2000)

    def restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _apply_status(self, online: bool, text: str) -> None:
        self.title_bar.set_online(online)
        self._append_log(text)

    def _append_log(self, text: str) -> None:
        self.log_view.append(f"<span style='color:#5f5f6a'>&gt;</span> {text}")
        self.log_view.moveCursor(QTextCursor.End)

    def on_execute(self) -> None:
        script = self.script.toPlainText().strip()
        if not script:
            self._append_log("empty script, aborted")
            return
        self.execute_btn.setEnabled(False)
        self.execute_btn.setText("INJECTING...")
        self.progress.setValue(0)
        self._fake_index = 0
        self._fake_timer = QTimer(self)
        self._fake_timer.timeout.connect(self._fake_tick)
        self._fake_timer.start(random.randint(180, 420))

    def _fake_tick(self) -> None:
        self._fake_index += 1
        if self._fake_index > len(FAKE_STEPS):
            self._finish_injection()
            return
        step = FAKE_STEPS[self._fake_index - 1].format(pid=random.randint(2000, 18000), kb=random.randint(64, 2048))
        self._append_log(step)
        self.progress.setValue(int(self._fake_index / len(FAKE_STEPS) * 92))

    def _finish_injection(self) -> None:
        if self._fake_timer:
            self._fake_timer.stop()
            self._fake_timer = None
        self.progress.setValue(100)
        self._append_log("<span style='color:#4ade80'>script dispatched to agent</span>")
        self.execute_btn.setEnabled(True)
        self.execute_btn.setText("EXECUTE")
        self.submit(self.script.toPlainText())
        QTimer.singleShot(1200, lambda: self.progress.setValue(0))

    def closeEvent(self, event) -> None:
        event.ignore()
        self.close_to_tray()
