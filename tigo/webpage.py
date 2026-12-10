"""Pagina web de TIGO BUSINESS: permisos, ventanas emergentes, certificados."""

from __future__ import annotations

from PySide6.QtCore import QUrl, Signal
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineSettings,
    QWebEngineUrlRequestInterceptor,
)

from .config import Config

def _feature_map() -> dict:
    feature = QWebEnginePage.Feature
    pairs = {
        "MediaAudioCapture": "microphone",
        "MediaVideoCapture": "camera",
        "MediaAudioVideoCapture": "camera",
        "Geolocation": "location",
        "Notifications": "notifications",
        "MouseLock": "mouse_lock",
        "ClipboardReadWrite": "clipboard",
        "ClipboardSanitizedWrite": "clipboard",
        "LocalFontsAccess": "fonts",
        "DesktopVideoCapture": "screen_share",
        "DesktopAudioVideoCapture": "screen_share",
        "MidiSysex": "midi",
    }
    result = {}
    for name, label in pairs.items():
        value = getattr(feature, name, None)
        if value is not None:
            result[value] = label
    return result


FEATURE_NAMES = _feature_map()

FEATURE_LABELS = {
    "microphone": "usar el microfono",
    "camera": "usar la camara",
    "location": "conocer tu ubicacion",
    "notifications": "enviar notificaciones",
    "mouse_lock": "bloquear el puntero del raton",
    "clipboard": "leer o escribir el portapapeles",
    "fonts": "leer las fuentes instaladas",
    "screen_share": "compartir tu pantalla",
    "midi": "usar dispositivos MIDI",
}


class BrowserPage(QWebEnginePage):
    """Pagina con aislamiento de perfil, permisos y proteccion de datos."""

    certificate_warning = Signal(str)

    def __init__(self, profile, window, config: Config, incognito: bool = False) -> None:
        super().__init__(profile, window)
        self.main_window = window
        self.config = config
        self.incognito = incognito
        self._apply_settings()

    # ------------------------------------------------------------- ajustes
    def _apply_settings(self) -> None:
        settings = self.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, bool(self.config.get("javascript")))
        settings.setAttribute(QWebEngineSettings.WebAttribute.AutoLoadImages, bool(self.config.get("images")))
        settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, bool(self.config.get("webgl")))
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, bool(self.config.get("plugins")))
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture,
            not bool(self.config.get("autoplay")),
        )
        settings.setAttribute(QWebEngineSettings.WebAttribute.AllowRunningInsecureContent, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ShowScrollBars, True)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        try:
            size = int(self.config.get("font_size") or 16)
            settings.setFontSize(QWebEngineSettings.FontSize.DefaultFontSize, size)
            settings.setFontSize(QWebEngineSettings.FontSize.DefaultFixedFontSize, size)
        except (TypeError, ValueError):
            pass

    def reload_settings(self) -> None:
        self._apply_settings()

    # ---------------------------------------------------------- navegacion
    def createWindow(self, window_type):  # noqa: N802
        tab = self.main_window.add_new_tab(
            "about:blank", background=True, incognito=self.incognito, opener=self
        )
        return tab.page if tab else None

    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:  # noqa: N802
        if url.scheme() == "tigo":
            if is_main_frame:
                self.main_window.handle_tigo_command(self, url)
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)

    # ------------------------------------------------------------- permisos
    def featurePermissionRequested(self, origin: QUrl, feature) -> None:  # noqa: N802
        host = origin.host() or origin.toString()
        feature_name = FEATURE_NAMES.get(feature, "recurso")
        state = self.config.permission_state(host, feature_name)
        if state is None:
            state = self.main_window.ask_permission(self, host, feature_name)
        granted = QWebEnginePage.PermissionPolicy.PermissionGrantedByUser
        denied = QWebEnginePage.PermissionPolicy.PermissionDeniedByUser
        self.setFeaturePermission(origin, feature, granted if state else denied)

    # -------------------------------------------------------- certificados
    def certificateError(self, error) -> bool:  # noqa: N802
        if self.incognito:
            return False
        if self.config.get("ignore_cert_errors"):
            error.acceptCertificate()
            return True
        self.certificate_warning.emit(error.url().host())
        return False

    # --------------------------------------------------------- multimedia
    def javaScriptConsoleMessage(self, level, message: str, line: int, source: str) -> None:  # noqa: N802
        # Solo se registra en stderr para depuracion; no se envia a Internet.
        if "tigoInit" in message or "bridge" in message.lower() or "ReferenceError" in message:
            print(f"[js] {message} ({source}:{line})")

    def fullScreenRequested(self, request) -> None:  # noqa: N802
        request.accept()
        self.main_window.set_web_fullscreen(request.toggleOn())


def build_interceptor(config: Config) -> QWebEngineUrlRequestInterceptor:
    from .adblock import RequestInterceptor

    return RequestInterceptor(config)
