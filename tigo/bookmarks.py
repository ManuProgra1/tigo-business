"""Marcadores con carpetas, guardados en JSON."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path


class Bookmarks:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.items: list[dict] = []
        self.load()

    # ------------------------------------------------------------------ E/S
    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                self.items = [item for item in raw if isinstance(item, dict) and item.get("url")]
        except (OSError, ValueError):
            self.items = []

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    # --------------------------------------------------------------- lectura
    def all(self) -> list[dict]:
        return sorted(self.items, key=lambda item: item.get("order", 0))

    def folders(self) -> list[str]:
        return sorted({item.get("folder", "") for item in self.items if item.get("folder")})

    def in_folder(self, folder: str) -> list[dict]:
        return [item for item in self.all() if item.get("folder", "") == folder]

    def find_by_url(self, url: str) -> dict | None:
        for item in self.items:
            if item.get("url") == url:
                return item
        return None

    # ---------------------------------------------------------------- cambio
    def add(self, title: str, url: str, folder: str = "") -> dict:
        existing = self.find_by_url(url)
        if existing:
            existing["title"] = title or existing.get("title", url)
            existing["folder"] = folder
            self.save()
            return existing
        item = {
            "id": uuid.uuid4().hex,
            "title": title or url,
            "url": url,
            "folder": folder or "",
            "created": time.time(),
            "order": max((i.get("order", 0) for i in self.items), default=0) + 1,
        }
        self.items.append(item)
        self.save()
        return item

    def update(self, item_id: str, title: str, url: str, folder: str) -> None:
        for item in self.items:
            if item["id"] == item_id:
                item.update({"title": title, "url": url, "folder": folder})
                break
        self.save()

    def remove(self, item_id: str) -> None:
        self.items = [item for item in self.items if item["id"] != item_id]
        self.save()

    def remove_by_url(self, url: str) -> None:
        self.items = [item for item in self.items if item.get("url") != url]
        self.save()

    def toggle(self, title: str, url: str) -> bool:
        """Devuelve True si quedo guardado."""
        existing = self.find_by_url(url)
        if existing:
            self.remove(existing["id"])
            return False
        self.add(title, url)
        return True

    def suggestions(self, text: str, limit: int = 6) -> list[str]:
        text = text.lower()
        if not text:
            return []
        hits = [
            item["url"]
            for item in self.all()
            if text in item.get("url", "").lower() or text in item.get("title", "").lower()
        ]
        return hits[:limit]
