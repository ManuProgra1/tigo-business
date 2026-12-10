"""Ajustes persistentes de TIGO BUSINESS.

Los datos del usuario se guardan en %LOCALAPPDATA%/TigoBusiness (Windows) o en
el directorio de datos equivalente en otros sistemas. Nada sale del equipo.
"""

from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path


def app_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or str(
        Path.home() / ".local" / "share"
    )
    path = Path(base) / "TigoBusiness"
    path.mkdir(parents=True, exist_ok=True)
    return path


DATA_DIR = app_data_dir()
CONFIG_FILE = DATA_DIR / "settings.json"

SEARCH_ENGINES = {
    "google": {
        "name": "Google",
        "url": "https://www.google.com/search?q={q}",
        "home": "https://www.google.com/",
    },
    "bing": {
        "name": "Bing",
        "url": "https://www.bing.com/search?q={q}",
        "home": "https://www.bing.com/",
    },
    "duckduckgo": {
        "name": "DuckDuckGo",
        "url": "https://duckduckgo.com/?q={q}",
        "home": "https://duckduckgo.com/",
    },
    "brave": {
        "name": "Brave Search",
        "url": "https://search.brave.com/search?q={q}",
        "home": "https://search.brave.com/",
    },
}

DEFAULT_SHORTCUTS = [
    {"name": "Google", "url": "https://www.google.com/"},
    {"name": "YouTube", "url": "https://www.youtube.com/"},
    {"name": "Gmail", "url": "https://mail.google.com/"},
    {"name": "WhatsApp Web", "url": "https://web.whatsapp.com/"},
    {"name": "Facebook", "url": "https://www.facebook.com/"},
    {"name": "Microsoft 365", "url": "https://www.office.com/"},
]

DEFAULTS = {
    "search_engine": "google",
    "homepage": "tigo://newtab",
    "theme": "dark",  # dark | light
    "download_dir": str(Path.home() / "Downloads" / "TigoBusiness"),
    "adblock": True,
    "block_trackers": True,
    "cookie_policy": "allow_all",  # allow_all | block_third_party | block_all
    "do_not_track": True,
    "javascript": True,
    "images": True,
    "webgl": True,
    "plugins": True,
    "autoplay": False,
    "default_zoom": 100,
    "font_size": 16,
    "page_language": "es-ES",
    "ignore_cert_errors": False,
    "open_tabs_foreground": True,
    "restore_session": True,
    "ask_download_folder": False,
    "permissions": {},
    "shortcuts": DEFAULT_SHORTCUTS,
}


class Config:
    """Lectura/escritura de ajustes con guardado atómico."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or CONFIG_FILE
        self._data = copy.deepcopy(DEFAULTS)
        self._lock = threading.Lock()
        self.load()

    # ------------------------------------------------------------------ base
    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        if isinstance(raw, dict):
            for key, value in raw.items():
                if key in DEFAULTS or key in {"shortcuts", "permissions"}:
                    self._data[key] = value

    def save(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            os.replace(tmp, self.path)

    # ---------------------------------------------------------------- acceso
    def get(self, key: str, default=None):
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value) -> None:
        self._data[key] = value

    def update(self, values: dict) -> None:
        self._data.update(values)

    def as_dict(self) -> dict:
        return copy.deepcopy(self._data)

    # ---------------------------------------------------------------- ayudas
    @property
    def search_engine(self) -> dict:
        return SEARCH_ENGINES.get(self.get("search_engine"), SEARCH_ENGINES["google"])

    def search_url(self, query: str) -> str:
        from urllib.parse import quote_plus

        return self.search_engine["url"].format(q=quote_plus(query))

    # ------------------------------------------------------------ permisos
    def permission_state(self, origin: str, feature: str):
        perms = self._data.setdefault("permissions", {})
        return perms.get(origin, {}).get(feature)

    def set_permission(self, origin: str, feature: str, allowed: bool) -> None:
        perms = self._data.setdefault("permissions", {})
        perms.setdefault(origin, {})[feature] = bool(allowed)
        self.save()


def guess_input(text: str, config: Config) -> str:
    """Convierte lo escrito en la barra de direcciones en una URL navegable."""
    text = text.strip()
    if not text:
        return "tigo://newtab"
    if text.startswith("tigo://"):
        return text
    lowered = text.lower()
    if " " not in text and ("." in text or lowered.startswith(("localhost", "http://", "https://"))):
        if lowered.startswith(("http://", "https://", "file://")):
            return text
        return "https://" + text
    return config.search_url(text)
