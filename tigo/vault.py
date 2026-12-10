"""Administrador de contrasenas con cifrado del sistema operativo.

En Windows usa DPAPI (CryptProtectData): el texto cifrado solo se puede abrir
con la cuenta de usuario actual. Si DPAPI no esta disponible, se guarda ofuscado
con base64 y la app lo advierte (modo no seguro).
"""

from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes as wintypes
import json
import os
import sys
import time
import uuid
from pathlib import Path


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_protect(data: bytes) -> bytes:
    blob_in = _DataBlob(len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_char)))
    blob_out = _DataBlob()
    ok = ctypes.windll.crypt32.CryptProtectData(  # type: ignore[attr-defined]
        ctypes.byref(blob_in), "TigoBusiness", None, None, None, 0, ctypes.byref(blob_out)
    )
    if not ok:
        raise OSError("CryptProtectData fallo")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)  # type: ignore[attr-defined]


def _dpapi_unprotect(data: bytes) -> bytes:
    blob_in = _DataBlob(len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_char)))
    blob_out = _DataBlob()
    ok = ctypes.windll.crypt32.CryptUnprotectData(  # type: ignore[attr-defined]
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    )
    if not ok:
        raise OSError("CryptUnprotectData fallo")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)  # type: ignore[attr-defined]


DPAPI_AVAILABLE = sys.platform == "win32"


def encrypt(plain: str) -> str:
    data = plain.encode("utf-8")
    if DPAPI_AVAILABLE:
        try:
            return "dpapi:" + base64.b64encode(_dpapi_protect(data)).decode("ascii")
        except OSError:
            pass
    key = os.environ.get("USERNAME", "tigo").encode()
    mixed = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))
    return "weak:" + base64.b64encode(mixed).decode("ascii")


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        if token.startswith("dpapi:"):
            raw = base64.b64decode(token[6:])
            return _dpapi_unprotect(raw).decode("utf-8")
        if token.startswith("weak:"):
            raw = base64.b64decode(token[5:])
            key = os.environ.get("USERNAME", "tigo").encode()
            return bytes(b ^ key[i % len(key)] for i, b in enumerate(raw)).decode("utf-8")
        return base64.b64decode(token).decode("utf-8")
    except Exception:  # token corrupto o de otra cuenta
        return ""


class Vault:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: list[dict] = []
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.entries = raw if isinstance(raw, list) else []
        except (OSError, ValueError):
            self.entries = []

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    # ---------------------------------------------------------------- cambio
    def add(self, site: str, username: str, password: str) -> dict:
        entry = {
            "id": uuid.uuid4().hex,
            "site": site.strip(),
            "username": username,
            "password": encrypt(password),
            "created": time.time(),
        }
        self.entries.append(entry)
        self.save()
        return entry

    def update(self, entry_id: str, site: str, username: str, password: str | None = None) -> None:
        for entry in self.entries:
            if entry["id"] == entry_id:
                entry["site"] = site.strip()
                entry["username"] = username
                if password is not None and password != "":
                    entry["password"] = encrypt(password)
                break
        self.save()

    def remove(self, entry_id: str) -> None:
        self.entries = [e for e in self.entries if e["id"] != entry_id]
        self.save()

    def clear(self) -> None:
        self.entries = []
        self.save()

    # --------------------------------------------------------------- lectura
    def password_of(self, entry: dict) -> str:
        return decrypt(entry.get("password", ""))

    def find_for_url(self, url: str) -> dict | None:
        host = _host(url)
        if not host:
            return None
        for entry in self.entries:
            site_host = _host(entry.get("site", "")) or entry.get("site", "").lower()
            if site_host and (host == site_host or host.endswith("." + site_host)):
                return entry
        return None


def _host(url: str) -> str:
    from urllib.parse import urlparse

    if not url:
        return ""
    parsed = urlparse(url if "://" in url else "https://" + url)
    return (parsed.hostname or "").lower()
