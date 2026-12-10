"""Puente de comandos entre la pagina de nueva pestana y Python.

La pagina de inicio envia ordenes con el esquema interno tigo://
(ejemplo: tigo://open?url=https%3A%2F%2Fwww.google.com). Chromium entrega esa
navegacion a BrowserPage.acceptNavigationRequest, que la deriva a la ventana.
Asi no se necesita ningun canal JavaScript externo ni acceso a Internet.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse


def parse_command(url) -> tuple[str, dict[str, str]]:
    """Devuelve (comando, parametros) de una URL tigo://."""
    text = url.toString() if hasattr(url, "toString") else str(url)
    parsed = urlparse(text)
    command = (parsed.netloc or parsed.path or "").strip("/").lower()
    params = {key: values[0] for key, values in parse_qs(parsed.query).items() if values}
    return command, params
