"""Pestana del navegador: vista Chromium + estado de navegacion."""

from __future__ import annotations

import json
import os
from pathlib import Path

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QVBoxLayout, QWidget

from .config import Config
from .webpage import BrowserPage

RESOURCES = Path(__file__).resolve().parent / "resources"
NEWTAB_FILE = RESOURCES / "newtab.html"


class BrowserTab(QWidget):
    title_changed = Signal(object)
    icon_changed = Signal(object)
    url_changed = Signal(object)
    load_started = Signal(object)
    load_progress = Signal(object, int)
    load_finished = Signal(object, bool)
    audio_changed = Signal(object, bool)

    def __init__(
        self, window, profile, config: Config, incognito: bool = False
    ) -> None:
        super().__init__(window)
        self.main_window = window
        self.config = config
        self.incognito = incognito
        self.internal_url = ""
        self._handling_command = False

        self.view = QWebEngineView(self)
        self.page = BrowserPage(profile, window, config, incognito)
        self.view.setPage(self.page)
        self.view.setContextMenuPolicy(Qt.DefaultContextMenu)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.view)

        self.view.titleChanged.connect(lambda title: self.title_changed.emit(self))
        self.view.iconChanged.connect(lambda _icon: self.icon_changed.emit(self))
        self.view.urlChanged.connect(self._on_url_changed)
        self.view.loadStarted.connect(lambda: self.load_started.emit(self))
        self.view.loadProgress.connect(lambda value: self.load_progress.emit(self, value))
        self.view.loadFinished.connect(self._on_load_finished)
        self.page.audioMutedChanged.connect(lambda muted: self.audio_changed.emit(self, not muted))
        if hasattr(self.page, "recentlyAudibleChanged"):
            self.page.recentlyAudibleChanged.connect(
                lambda audible: self.audio_changed.emit(self, audible)
            )
        self.page.certificate_warning.connect(
            lambda host: self.main_window.show_certificate_warning(host)
        )

    # ---------------------------------------------------------- nueva pestana
    def load_newtab(self) -> None:
        self.internal_url = "tigo://newtab"
        self.view.load(QUrl.fromLocalFile(str(NEWTAB_FILE)))

    def is_newtab(self) -> bool:
        return self.internal_url == "tigo://newtab"

    # ----------------------------------------------------------- navegacion
    def load_url(self, url: str) -> None:
        if url in ("about:blank", ""):
            url = "tigo://newtab"
        if url.startswith("tigo://newtab"):
            self.load_newtab()
            return
        self.internal_url = ""
        if url.startswith("tigo://"):
            url = "https://www.google.com/"
        parsed = QUrl(url)
        if not parsed.isValid() or parsed.scheme() == "":
            parsed = QUrl("https://" + url)
        self.view.load(parsed)

    def current_url(self) -> str:
        if self.is_newtab():
            return "tigo://newtab"
        return self.view.url().toString()

    def display_url(self) -> str:
        url = self.current_url()
        if url == "tigo://newtab":
            return ""
        return url

    def title(self) -> str:
        if self.is_newtab():
            return "Nueva pestana"
        return self.view.title() or self.view.url().toString() or "Nueva pestana"

    def favicon(self):
        return self.view.icon()

    def set_zoom(self, factor: float) -> None:
        self.view.setZoomFactor(factor)

    def zoom(self) -> float:
        return self.view.zoomFactor()

    def set_muted(self, muted: bool) -> None:
        self.page.setAudioMuted(muted)

    def is_muted(self) -> bool:
        return self.page.isAudioMuted()

    def _on_url_changed(self, url: QUrl) -> None:
        if self.internal_url == "tigo://newtab":
            if url.isLocalFile():
                current = os.path.normcase(os.path.abspath(url.toLocalFile()))
                newtab = os.path.normcase(os.path.abspath(str(NEWTAB_FILE)))
                if current != newtab:
                    self.internal_url = ""
            fragment = url.fragment()
            if fragment.startswith("tigo/") and not self._handling_command:
                self._handling_command = True
                try:
                    self.main_window.handle_tigo_command(
                        self.page, QUrl("tigo://" + fragment[len("tigo/"):])
                    )
                finally:
                    self._handling_command = False
                self.page.runJavaScript(
                    "history.replaceState(null, '', location.pathname + location.search)"
                )
        self.url_changed.emit(self)

    # ------------------------------------------------------------- newtab JS
    def _on_load_finished(self, ok: bool) -> None:
        if ok and self.is_newtab():
            self.refresh_newtab()
        self.load_finished.emit(self, ok)

    def refresh_newtab(self) -> None:
        if not self.is_newtab():
            return
        window = self.main_window
        data = {
            "theme": self.config.get("theme"),
            "searchName": self.config.search_engine["name"],
            "shortcuts": self.config.get("shortcuts") or [],
            "recent": [
                {"url": row[0], "title": row[1] or row[0]}
                for row in window.history.recent(8)
            ],
            "bookmarks": [
                {"url": item["url"], "title": item.get("title", item["url"])}
                for item in window.bookmarks.all()[:8]
            ],
            "incognito": self.incognito,
        }
        payload = json.dumps(data, ensure_ascii=False)
        self.page.runJavaScript(f"window.tigoInit && window.tigoInit({payload})")

    def fill_password(self, username: str, password: str) -> None:
        script = """
        (function(user, pass) {
            var userInput = document.querySelector(
                'input[type=email], input[type=text][name*=user], input[type=text][name*=mail], input[name*=login], input[type=text]'
            );
            var passInput = document.querySelector('input[type=password]');
            if (userInput) {
                userInput.focus();
                userInput.value = user;
                userInput.dispatchEvent(new Event('input', {bubbles: true}));
                userInput.dispatchEvent(new Event('change', {bubbles: true}));
            }
            if (passInput) {
                passInput.focus();
                passInput.value = pass;
                passInput.dispatchEvent(new Event('input', {bubbles: true}));
                passInput.dispatchEvent(new Event('change', {bubbles: true}));
            }
            return !!(userInput || passInput);
        })(%s, %s);
        """ % (
            json.dumps(username),
            json.dumps(password),
        )
        self.page.runJavaScript(script)

    def print_page(self) -> None:
        from PySide6.QtPrintSupport import QPrintDialog, QPrinter

        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() == QPrintDialog.Accepted:
            self.page.print(printer, lambda ok: None)
