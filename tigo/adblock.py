"""Bloqueador de anuncios/rastreadores mediante interceptor de peticiones.

Trabaja dentro del motor Chromium: intercepta cada peticion antes de que salga a
la red. Las listas son locales (sin descargas externas) y el usuario puede
desactivar el bloqueo desde Configuracion.
"""

from __future__ import annotations

import re

from PySide6.QtCore import QByteArray, QObject, Signal
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor

# Dominios de publicidad, analitica agresiva y rastreo mas comunes.
AD_HOSTS = {
    "doubleclick.net",
    "googleadservices.com",
    "googlesyndication.com",
    "google-analytics.com",
    "googletagmanager.com",
    "adservice.google.com",
    "pagead2.googlesyndication.com",
    "amazon-adsystem.com",
    "adnxs.com",
    "adsrvr.org",
    "adform.net",
    "criteo.com",
    "criteo.net",
    "taboola.com",
    "outbrain.com",
    "zedo.com",
    "popads.net",
    "popcash.net",
    "propellerads.com",
    "revcontent.com",
    "mgid.com",
    "media.net",
    "rubiconproject.com",
    "pubmatic.com",
    "openx.net",
    "smartadserver.com",
    "casalemedia.com",
    "scorecardresearch.com",
    "serving-sys.com",
    "adcolony.com",
    "applovin.com",
    "unityads.unity3d.com",
    "moatads.com",
    "quantserve.com",
    "exelator.com",
    "bluekai.com",
    "demdex.net",
    "krxd.net",
    "bidswitch.net",
    "yieldmo.com",
    "sharethrough.com",
    "spotxchange.com",
    "teads.tv",
    "adroll.com",
    "brightcove.com",
    "imasdk.googleapis.com",
}

TRACKER_HOSTS = {
    "facebook.com/tr",
    "connect.facebook.net",
    "pixel.facebook.com",
    "analytics.twitter.com",
    "static.ads-twitter.com",
    "bat.bing.com",
    "clarity.ms",
    "hotjar.com",
    "static.hotjar.com",
    "segment.io",
    "segment.com",
    "mixpanel.com",
    "amplitude.com",
    "heapanalytics.com",
    "fullstory.com",
    "mouseflow.com",
    "luckyorange.com",
    "crazyegg.com",
    "newrelic.com",
    "nr-data.net",
    "sentry-cdn.com",
    "adobedtm.com",
    "omtrdc.net",
    "2o7.net",
    "chartbeat.com",
    "parsely.com",
    "tidio.co",
    "intercom.io",
    "drift.com",
    "hubspot.com",
}

AD_PATH_PATTERNS = [
    re.compile(r"/ads?/"),
    re.compile(r"/adserver/"),
    re.compile(r"/advert", re.I),
    re.compile(r"/banners?/"),
    re.compile(r"/popunder", re.I),
    re.compile(r"/(page)?ads?\.js$", re.I),
    re.compile(r"/gampad/"),
    re.compile(r"/prebid", re.I),
    re.compile(r"/vast\.xml", re.I),
]

# Recursos que nunca se bloquean (evita romper sitios).
SAFE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "i.ytimg.com",
    "s.ytimg.com",
    "googlevideo.com",
    "accounts.google.com",
    "mail.google.com",
    "apis.google.com",
    "gstatic.com",
    "googleusercontent.com",
}


def host_matches(host: str, entries: set[str]) -> bool:
    if not host:
        return False
    for entry in entries:
        base = entry.split("/")[0]
        if host == base or host.endswith("." + base):
            return True
    return False


class RequestInterceptor(QWebEngineUrlRequestInterceptor):
    """Interceptor compartido por los perfiles normal e incognito."""

    blocked_count_changed = Signal(int)

    def __init__(self, config, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.blocked_count = 0

    def interceptRequest(self, info) -> None:  # noqa: N802 (API Qt)
        url = info.requestUrl()
        host = url.host().lower()
        scheme = url.scheme().lower()

        if self.config.get("do_not_track"):
            info.setHttpHeader(QByteArray(b"DNT"), QByteArray(b"1"))

        if scheme not in ("http", "https"):
            return

        if self.config.get("adblock"):
            blocked = host_matches(host, AD_HOSTS)
            if not blocked and host not in SAFE_HOSTS:
                path = url.path()
                blocked = any(pattern.search(path) for pattern in AD_PATH_PATTERNS)
            if blocked:
                info.block(True)
                self._count()
                return

        if self.config.get("block_trackers") and host_matches(host, TRACKER_HOSTS):
            if host not in SAFE_HOSTS:
                info.block(True)
                self._count()
                return

        cookie_policy = self.config.get("cookie_policy")
        if cookie_policy == "block_all":
            info.setHttpHeader(QByteArray(b"Cookie"), QByteArray(b""))
        elif cookie_policy == "block_third_party":
            first_party = info.firstPartyUrl().host().lower()
            if first_party and host and not host.endswith(first_party) and not first_party.endswith(host):
                info.setHttpHeader(QByteArray(b"Cookie"), QByteArray(b""))

    def _count(self) -> None:
        self.blocked_count += 1
        self.blocked_count_changed.emit(self.blocked_count)
