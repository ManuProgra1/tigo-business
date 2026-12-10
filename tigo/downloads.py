"""Descargas reales del motor Chromium: progreso, pausa, reanudar y cancelar."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


class Download:
    def __init__(self, request, config) -> None:
        self.request = request
        self.config = config
        self.name = request.downloadFileName()
        folder = config.get("download_dir")
        if config.get("ask_download_folder") or not folder:
            folder = str(Path.home() / "Downloads")
        Path(folder).mkdir(parents=True, exist_ok=True)
        self.path = str(Path(folder) / self.name)
        request.setDownloadDirectory(folder)
        request.setDownloadFileName(self.name)
        self.state = "running"
        self.on_update = None
        self._connect()

    def _connect(self) -> None:
        self.request.receivedBytesChanged.connect(self._on_bytes)
        self.request.totalBytesChanged.connect(self._on_bytes)
        self.request.stateChanged.connect(self._on_state)

    def _on_bytes(self) -> None:
        if self.on_update:
            self.on_update(self)

    def _on_state(self, state) -> None:
        from PySide6.QtWebEngineCore import QWebEngineDownloadRequest as Req

        mapping = {
            Req.DownloadState.DownloadRequested: "requested",
            Req.DownloadState.DownloadInProgress: "running",
            Req.DownloadState.DownloadCompleted: "finished",
            Req.DownloadState.DownloadCancelled: "cancelled",
            Req.DownloadState.DownloadInterrupted: "failed",
        }
        self.state = mapping.get(state, "running")
        if self.on_update:
            self.on_update(self)

    on_update = None

    @property
    def received(self) -> int:
        return self.request.receivedBytes()

    @property
    def total(self) -> int:
        return self.request.totalBytes()

    @property
    def percent(self) -> int:
        total = self.total
        return int(self.received * 100 / total) if total > 0 else 0

    def pause(self) -> None:
        self.request.pause()

    def resume(self) -> None:
        self.request.resume()

    def cancel(self) -> None:
        self.request.cancel()


class DownloadManager(QObject):
    changed = Signal()

    def __init__(self, config, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self.items: list[Download] = []

    def handle(self, request) -> Download:
        download = Download(request, self.config)
        download.on_update = lambda _item: self.changed.emit()
        self.items.append(download)
        request.accept()
        self.changed.emit()
        return download

    def active(self) -> int:
        return sum(1 for item in self.items if item.state == "running")

    def clear_finished(self) -> None:
        self.items = [i for i in self.items if i.state not in ("finished", "cancelled")]
        self.changed.emit()

    def open_folder(self, item: Download | None = None) -> None:
        folder = str(Path(item.path).parent) if item else self.config.get("download_dir")
        _open_path(folder)


def _open_path(path: str) -> None:
    try:
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


class DownloadsDialog(QDialog):
    def __init__(self, manager: DownloadManager, parent=None) -> None:
        super().__init__(parent)
        self.manager = manager
        self.setWindowTitle("Descargas - TIGO BUSINESS")
        self.resize(620, 460)
        self._rows: list[QWidget] = []

        outer = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("Descargas")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        self.folder_button = QPushButton("Abrir carpeta")
        self.folder_button.clicked.connect(lambda: manager.open_folder())
        clear_button = QPushButton("Limpiar finalizadas")
        clear_button.clicked.connect(self._clear)
        header.addWidget(self.folder_button)
        header.addWidget(clear_button)
        outer.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self.container)
        outer.addWidget(scroll, 1)

        self.empty = QLabel("No hay descargas por ahora.")
        self.empty.setObjectName("hint")
        self.list_layout.addWidget(self.empty)

        manager.changed.connect(self.refresh)
        self.refresh()

    def _clear(self) -> None:
        self.manager.clear_finished()
        self.refresh()

    def refresh(self) -> None:
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            widget = child.widget()
            if widget:
                widget.deleteLater()

        if not self.manager.items:
            label = QLabel("No hay descargas por ahora.")
            label.setObjectName("hint")
            self.list_layout.addWidget(label)
            return

        for item in reversed(self.manager.items):
            self.list_layout.addWidget(self._row(item))

    def _row(self, item: Download) -> QWidget:
        box = QWidget()
        box.setStyleSheet(
            "background: rgba(255,255,255,0.03); border: 1px solid rgba(140,160,180,0.25);"
            " border-radius: 10px;"
        )
        layout = QVBoxLayout(box)
        name = QLabel(item.name)
        name.setStyleSheet("font-weight: 600; border: none;")
        layout.addWidget(name)

        meta = QLabel()
        meta.setObjectName("hint")
        meta.setStyleSheet("border: none;")
        if item.state == "finished":
            meta.setText(f"Completado - {human_size(item.received)} - {item.path}")
        elif item.state == "failed":
            meta.setText("Error en la descarga")
        elif item.state == "cancelled":
            meta.setText("Cancelado")
        elif item.total > 0:
            meta.setText(f"{human_size(item.received)} de {human_size(item.total)}")
        else:
            meta.setText(f"{human_size(item.received)} descargados")
        layout.addWidget(meta)

        bar = QProgressBar()
        bar.setObjectName("download")
        bar.setRange(0, 100)
        bar.setValue(item.percent)
        if item.state == "running" and item.total <= 0:
            bar.setRange(0, 0)
        layout.addWidget(bar)

        buttons = QHBoxLayout()
        open_button = QPushButton("Abrir")
        open_button.setEnabled(item.state == "finished")
        open_button.clicked.connect(lambda: _open_path(item.path))
        folder_button = QPushButton("Carpeta")
        folder_button.clicked.connect(lambda: self.manager.open_folder(item))
        pause_button = QPushButton("Pausar")
        pause_button.setEnabled(item.state == "running")
        pause_button.clicked.connect(item.pause)
        resume_button = QPushButton("Reanudar")
        resume_button.setEnabled(item.state == "paused")
        resume_button.clicked.connect(item.resume)
        cancel_button = QPushButton("Cancelar")
        cancel_button.setEnabled(item.state in ("running", "paused"))
        cancel_button.clicked.connect(item.cancel)

        for button in (open_button, folder_button, pause_button, resume_button, cancel_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        return box

    def closeEvent(self, event) -> None:  # noqa: N802
        try:
            self.manager.changed.disconnect(self.refresh)
        except (RuntimeError, TypeError):
            pass
        super().closeEvent(event)


def warn(message: str, parent=None) -> None:
    QMessageBox.warning(parent, "TIGO BUSINESS", message)
