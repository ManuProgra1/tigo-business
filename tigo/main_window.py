"""Ventana principal de TIGO BUSINESS."""

from __future__ import annotations

import json
import time
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QGuiApplication, QKeySequence
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWidgets import (
    QCompleter,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QSizePolicy,
    QTabBar,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import theme as theme_mod
from .adblock import RequestInterceptor
from .bookmarks import Bookmarks
from .config import Config, DATA_DIR, guess_input
from .dialogs import (
    BookmarksDialog,
    CookiesDialog,
    HistoryDialog,
    PasswordsDialog,
    PermissionDialog,
    SettingsDialog,
)
from .downloads import DownloadManager, DownloadsDialog
from .history import History
from .tab import BrowserTab
from .vault import Vault

SESSION_FILE = DATA_DIR / "session.json"


class ClickableLabel(QLabel):
    """Etiqueta con pixmap que emite clicked (logotipo de la barra)."""

    clicked = Signal()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class TigoBrowser(QMainWindow):
    def __init__(
        self,
        config: Config | None = None,
        profile: QWebEngineProfile | None = None,
        incognito_profile: QWebEngineProfile | None = None,
        interceptor=None,
    ) -> None:
        super().__init__()
        self.config = config or Config()
        self.history = History(DATA_DIR / "history.db")
        self.bookmarks = Bookmarks(DATA_DIR / "bookmarks.json")
        self.vault = Vault(DATA_DIR / "vault.json")
        self.downloads = DownloadManager(self.config, self)
        self.closed_tabs: list[dict] = []
        self._cert_warned: set[str] = set()
        self._loading = False

        self.setWindowTitle("TIGO BUSINESS")
        self.setWindowIcon(theme_mod.logo_icon())
        self.resize(1360, 880)
        self.setMinimumSize(900, 600)

        # --------------------------------------------------------- perfiles
        if profile is None:
            self.profile = QWebEngineProfile.defaultProfile()
            profile = self.profile
            profile.setPersistentStoragePath(str(DATA_DIR / "profile"))
            profile.setCachePath(str(DATA_DIR / "cache"))
            profile.setPersistentCookiesPolicy(
                QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
            )
            self.incognito_profile = QWebEngineProfile(self)
            self.incognito_profile.setPersistentCookiesPolicy(
                QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies
            )
            self.interceptor = RequestInterceptor(self.config, self)
            profile.setUrlRequestInterceptor(self.interceptor)
            self.incognito_profile.setUrlRequestInterceptor(self.interceptor)
            self.interceptor.blocked_count_changed.connect(self._on_blocked)
            profile.downloadRequested.connect(self.downloads.handle)
            self.incognito_profile.downloadRequested.connect(self.downloads.handle)
        else:
            self.profile = profile
            self.incognito_profile = incognito_profile
            self.interceptor = interceptor
        self.profile.setHttpAcceptLanguage(str(self.config.get("page_language") or "es-ES"))

        # ------------------------------------------------------------- UI
        self._build_actions()
        self._build_ui()
        self.apply_theme()
        self._connect_shortcuts()
        self._restore_session()

    # =================================================================== UI
    def _build_actions(self) -> None:
        def action(text, shortcut, slot, icon_name=None):
            act = QAction(text, self)
            if shortcut:
                act.setShortcut(QKeySequence(shortcut))
            act.triggered.connect(slot)
            if icon_name:
                act.setData(icon_name)
            return act

        self.back_action = action("Atras", "Alt+Left", lambda: self._go_back())
        self.forward_action = action("Adelante", "Alt+Right", lambda: self._go_forward())
        self.reload_action = action("Recargar", "F5", lambda: self._reload())
        self.hard_reload_action = action("Recargar sin cache", "Ctrl+Shift+R", lambda: self._reload(hard=True))
        self.stop_action = action("Detener", "Esc", lambda: self._stop())
        self.home_action = action("Inicio", "Alt+Home", lambda: self._go_home())
        self.new_tab_action = action("Nueva pestana", "Ctrl+T", lambda: self.add_new_tab("tigo://newtab"))
        self.new_window_action = action("Nueva ventana", "Ctrl+N", self.new_window)
        self.incognito_action = action("Nueva pestana incognito", "Ctrl+Shift+N", self.new_incognito_tab)
        self.close_tab_action = action("Cerrar pestana", "Ctrl+W", lambda: self.close_current_tab())
        self.reopen_tab_action = action("Reabrir pestana cerrada", "Ctrl+Shift+T", self.reopen_tab)
        self.bookmark_action = action("Marcar esta pagina", "Ctrl+D", self.toggle_bookmark)
        self.history_action = action("Historial", "Ctrl+H", lambda: self.run_action("history"))
        self.downloads_action = action("Descargas", "Ctrl+J", lambda: self.run_action("downloads"))
        self.bookmarks_action = action("Marcadores", "Ctrl+Shift+O", lambda: self.run_action("bookmarks"))
        self.passwords_action = action("Contrasenas", "Ctrl+Shift+P", lambda: self.run_action("passwords"))
        self.settings_action = action("Configuracion", "Ctrl+,", lambda: self.run_action("settings"))
        self.find_action = action("Buscar en la pagina", "Ctrl+F", self._focus_address)
        self.zoom_in_action = action("Acercar", "Ctrl+=", lambda: self.zoom_by(0.1))
        self.zoom_out_action = action("Alejar", "Ctrl+-", lambda: self.zoom_by(-0.1))
        self.zoom_reset_action = action("Zoom normal", "Ctrl+0", lambda: self.zoom_reset())
        self.fullscreen_action = action("Pantalla completa", "F11", self.toggle_fullscreen)
        self.print_action = action("Imprimir", "Ctrl+P", self._print_page)
        self.focus_bar_action = action("Barra de direcciones", "Ctrl+L", self._focus_address)
        self.mute_action = action("Silenciar pestana", None, self._toggle_mute)

        # atajos adicionales sin entrada de menu
        for key, slot in (
            ("Ctrl+Tab", lambda: self._cycle_tab(1)),
            ("Ctrl+Shift+Tab", lambda: self._cycle_tab(-1)),
            ("Ctrl+1", lambda: self._goto_tab(0)),
            ("Ctrl+2", lambda: self._goto_tab(1)),
            ("Ctrl+3", lambda: self._goto_tab(2)),
            ("Ctrl+4", lambda: self._goto_tab(3)),
            ("Ctrl+5", lambda: self._goto_tab(4)),
            ("Ctrl+6", lambda: self._goto_tab(5)),
            ("Ctrl+7", lambda: self._goto_tab(6)),
            ("Ctrl+8", lambda: self._goto_tab(7)),
            ("Ctrl+9", lambda: self._goto_tab(-1)),
            ("Ctrl+R", lambda: self._reload()),
            ("Alt+D", self._focus_address),
        ):
            act = QAction(self)
            act.setShortcut(QKeySequence(key))
            act.triggered.connect(slot)
            self.addAction(act)

    def _build_ui(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ------------------------------------------------------- barra sup.
        self.toolbar = QToolBar("Principal")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(18, 18))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonIconOnly)
        self.addToolBar(Qt.TopToolBarArea, self.toolbar)

        self.logo_button = ClickableLabel()
        self.logo_button.setPixmap(theme_mod.logo_pixmap_scaled(150))
        self.logo_button.setFixedSize(158, 34)
        self.logo_button.setAlignment(Qt.AlignCenter)
        self.logo_button.setToolTip("Acerca de TIGO BUSINESS")
        self.logo_button.setCursor(Qt.PointingHandCursor)
        self.logo_button.setStyleSheet("background: transparent;")
        self.logo_button.clicked.connect(lambda: self.run_action("about"))
        self.toolbar.addWidget(self.logo_button)

        self.back_button = self._tool_button("back", "Atras (Alt+Izquierda)", self._go_back)
        self.forward_button = self._tool_button("forward", "Adelante (Alt+Derecha)", self._go_forward)
        self.reload_button = self._tool_button("reload", "Recargar (F5)", self._reload_or_stop)
        self.home_button = self._tool_button("home", "Inicio (Alt+Inicio)", self._go_home)
        for button in (self.back_button, self.forward_button, self.reload_button, self.home_button):
            self.toolbar.addWidget(button)

        self.security_button = QToolButton()
        self.security_button.setCursor(Qt.ArrowCursor)
        self.security_button.setToolTip("Conexion segura")
        self.security_button.clicked.connect(self._show_security_info)
        self.toolbar.addWidget(self.security_button)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Busca en Google o escribe una direccion web")
        self.url_edit.setClearButtonEnabled(True)
        self.url_edit.returnPressed.connect(self._navigate_from_bar)
        self.url_edit.textEdited.connect(self._update_completer)
        self.url_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.url_edit.setMinimumHeight(34)
        self.completer = QCompleter(self, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setMaxVisibleItems(10)
        self.completer.setFilterMode(Qt.MatchContains)
        self.completer.activated.connect(self._completer_activated)
        self.url_edit.setCompleter(self.completer)
        self.toolbar.addWidget(self.url_edit)

        self.star_button = self._tool_button("star", "Marcar esta pagina (Ctrl+D)", self.toggle_bookmark, checkable=True)
        self.download_button = self._tool_button("download", "Descargas (Ctrl+J)", lambda: self.run_action("downloads"))
        self.menu_button = self._tool_button("menu", "Menu de TIGO BUSINESS", self._show_menu)
        for button in (self.star_button, self.download_button, self.menu_button):
            self.toolbar.addWidget(button)

        # ---------------------------------------------------- barra marcadores
        self.bookmark_bar = QFrame()
        self.bookmark_bar.setObjectName("bookbar")
        self.bookmark_bar.setFixedHeight(34)
        self.bookmark_layout = QHBoxLayout(self.bookmark_bar)
        self.bookmark_layout.setContentsMargins(10, 2, 10, 2)
        self.bookmark_layout.setSpacing(2)
        layout.addWidget(self.bookmark_bar)

        # ------------------------------------------------------------ pestanas
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        self.tabs.setMovable(True)
        self.tabs.setElideMode(Qt.ElideRight)
        self.tabs.setDocumentMode(True)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.tabBar().setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabs.tabBar().customContextMenuRequested.connect(self._tab_context_menu)
        self.tabs.tabBar().installEventFilter(self)

        self.new_tab_button = QToolButton()
        self.new_tab_button.setIcon(theme_mod.icon("plus", "#8FA3B8", 20))
        self.new_tab_button.setToolTip("Nueva pestana (Ctrl+T)")
        self.new_tab_button.setCursor(Qt.PointingHandCursor)
        self.new_tab_button.clicked.connect(lambda: self.add_new_tab("tigo://newtab"))
        self.tabs.setCornerWidget(self.new_tab_button, Qt.TopRightCorner)

        layout.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

        # -------------------------------------------------------------- estado
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(160)
        self.progress.setMaximumHeight(6)
        self.progress.setTextVisible(False)
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress)

        self.status_label = QLabel("Listo")
        self.status_label.setObjectName("hint")
        self.statusBar().addWidget(self.status_label, 1)

        self.blocked_label = QLabel("0 bloqueados")
        self.blocked_label.setObjectName("hint")
        self.blocked_label.setToolTip("Anuncios y rastreadores bloqueados")
        self.statusBar().addPermanentWidget(self.blocked_label)

        self.zoom_label = QLabel("100 %")
        self.zoom_label.setObjectName("hint")
        self.statusBar().addPermanentWidget(self.zoom_label)

        self.downloads.changed.connect(self._on_downloads_changed)

    def _tool_button(self, icon_name: str, tooltip: str, slot, checkable: bool = False) -> QToolButton:
        button = QToolButton()
        button.setToolTip(tooltip)
        button.setCheckable(checkable)
        button.setCursor(Qt.PointingHandCursor)
        button.setAutoRaise(True)
        button.clicked.connect(slot)
        button.setProperty("iconName", icon_name)
        return button

    def _connect_shortcuts(self) -> None:
        for act in (
            self.back_action,
            self.forward_action,
            self.reload_action,
            self.hard_reload_action,
            self.home_action,
            self.new_tab_action,
            self.new_window_action,
            self.incognito_action,
            self.close_tab_action,
            self.reopen_tab_action,
            self.bookmark_action,
            self.history_action,
            self.downloads_action,
            self.bookmarks_action,
            self.passwords_action,
            self.settings_action,
            self.zoom_in_action,
            self.zoom_out_action,
            self.zoom_reset_action,
            self.fullscreen_action,
            self.print_action,
        ):
            self.addAction(act)

    # ============================================================== apariencia
    def apply_theme(self) -> None:
        theme = self.config.get("theme")
        colors = theme_mod.palette(theme)
        self.setStyleSheet(theme_mod.stylesheet(theme))
        for button in self.findChildren(QToolButton):
            name = button.property("iconName")
            if name:
                button.setIcon(theme_mod.icon(name, colors["text"], 20))
        self.new_tab_button.setIcon(theme_mod.icon("plus", colors["muted"], 18))
        self.star_button.setIcon(
            theme_mod.icon(
                "star",
                theme_mod.TIGO_ORANGE if self.star_button.isChecked() else colors["text"],
                20,
            )
        )
        self.security_button.setIcon(theme_mod.icon("lock", colors["muted"], 16))
        self.logo_button.setPixmap(theme_mod.logo_pixmap_scaled(150))
        self._rebuild_bookmark_bar()
        self._on_tab_changed(self.tabs.currentIndex())

    def _set_star_state(self, active: bool) -> None:
        colors = theme_mod.palette(self.config.get("theme"))
        self.star_button.setChecked(active)
        self.star_button.setIcon(
            theme_mod.icon(
                "star", theme_mod.TIGO_ORANGE if active else colors["text"], 20
            )
        )

    # ================================================================ pestanas
    def current_tab(self) -> BrowserTab | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, BrowserTab) else None

    def add_new_tab(
        self,
        url: str = "tigo://newtab",
        background: bool = False,
        incognito: bool = False,
        opener=None,
    ) -> BrowserTab | None:
        profile = self.incognito_profile if incognito else self.profile
        tab = BrowserTab(self, profile, self.config, incognito)
        tab.set_zoom(float(self.config.get("default_zoom") or 100) / 100.0)
        index = self.tabs.addTab(tab, "Nueva pestana")
        self.tabs.setTabIcon(index, theme_mod.logo_icon())
        self._attach_close_button(index, tab)

        tab.title_changed.connect(self._on_tab_title)
        tab.icon_changed.connect(self._on_tab_icon)
        tab.url_changed.connect(self._on_tab_url)
        tab.load_started.connect(self._on_load_started)
        tab.load_progress.connect(self._on_load_progress)
        tab.load_finished.connect(self._on_load_finished)
        tab.audio_changed.connect(self._on_audio_changed)

        if url == "about:blank":
            tab.load_newtab()
        else:
            tab.load_url(url)

        if not background or self.tabs.count() == 1:
            self.tabs.setCurrentWidget(tab)
        self._on_tab_changed(self.tabs.currentIndex())
        if background:
            self.status_label.setText("Pestana abierta en segundo plano")
        return tab

    def _attach_close_button(self, index: int, tab: BrowserTab) -> None:
        button = QToolButton()
        colors = theme_mod.palette(self.config.get("theme"))
        button.setProperty("iconName", "close")
        button.setIcon(theme_mod.icon("close", colors["muted"], 14))
        button.setToolTip("Cerrar pestana")
        button.setAutoRaise(True)
        button.setCursor(Qt.PointingHandCursor)
        button.setFixedSize(20, 20)
        button.setStyleSheet("QToolButton{padding:0;border:none;background:transparent;}")
        button.clicked.connect(lambda: self.close_tab(tab))
        self.tabs.tabBar().setTabButton(index, QTabBar.RightSide, button)

    def close_tab(self, tab: BrowserTab) -> None:
        index = self.tabs.indexOf(tab)
        if index < 0:
            return
        if not tab.incognito and not tab.is_newtab():
            self.closed_tabs.append({"url": tab.current_url(), "title": tab.title()})
            self.closed_tabs = self.closed_tabs[-25:]
        self.tabs.removeTab(index)
        tab.page.deleteLater()
        tab.deleteLater()
        if self.tabs.count() == 0:
            self.add_new_tab("tigo://newtab")
        self._on_tab_changed(self.tabs.currentIndex())

    def close_current_tab(self) -> None:
        tab = self.current_tab()
        if tab:
            self.close_tab(tab)

    def reopen_tab(self) -> None:
        if not self.closed_tabs:
            return
        entry = self.closed_tabs.pop()
        self.add_new_tab(entry["url"])

    def duplicate_tab(self, tab: BrowserTab | None = None) -> None:
        tab = tab or self.current_tab()
        if not tab:
            return
        self.add_new_tab(tab.current_url(), incognito=tab.incognito, background=True)

    def new_incognito_tab(self) -> None:
        self.add_new_tab("tigo://newtab", incognito=True)
        self.status_label.setText("Modo incognito: esta pestana no guarda historial ni cookies")

    def new_window(self) -> None:
        window = TigoBrowser(
            self.config, self.profile, self.incognito_profile, self.interceptor
        )
        window.setAttribute(Qt.WA_DeleteOnClose, True)
        window.show()

    def _cycle_tab(self, step: int) -> None:
        count = self.tabs.count()
        if count:
            self.tabs.setCurrentIndex((self.tabs.currentIndex() + step) % count)

    def _goto_tab(self, index: int) -> None:
        if index == -1:
            self.tabs.setCurrentIndex(self.tabs.count() - 1)
        elif index < self.tabs.count():
            self.tabs.setCurrentIndex(index)

    def _tab_context_menu(self, pos) -> None:
        tab_bar = self.tabs.tabBar()
        index = tab_bar.tabAt(pos)
        if index < 0:
            return
        tab = self.tabs.widget(index)
        if not isinstance(tab, BrowserTab):
            return
        menu = QMenu(self)
        menu.addAction("Duplicar pestana", lambda: self.duplicate_tab(tab))
        menu.addAction("Recargar", tab.view.reload)
        mute_label = "Activar sonido" if tab.is_muted() else "Silenciar pestana"
        menu.addAction(mute_label, lambda: tab.set_muted(not tab.is_muted()))
        menu.addSeparator()
        menu.addAction("Cerrar pestana", lambda: self.close_tab(tab))
        menu.addAction(
            "Cerrar las demas",
            lambda: [self.close_tab(t) for t in list(self._all_tabs()) if t is not tab],
        )
        menu.exec(tab_bar.mapToGlobal(pos))

    def _all_tabs(self) -> list[BrowserTab]:
        return [
            self.tabs.widget(i)
            for i in range(self.tabs.count())
            if isinstance(self.tabs.widget(i), BrowserTab)
        ]

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.tabs.tabBar() and event.type() == event.Type.MouseButtonRelease:
            if event.button() == Qt.MiddleButton:
                index = self.tabs.tabBar().tabAt(event.position().toPoint())
                if index >= 0:
                    tab = self.tabs.widget(index)
                    if isinstance(tab, BrowserTab):
                        self.close_tab(tab)
                        return True
        return super().eventFilter(obj, event)

    # ============================================================== barra dir.
    def _navigate_from_bar(self) -> None:
        tab = self.current_tab()
        if not tab:
            tab = self.add_new_tab("tigo://newtab")
        if not tab:
            return
        target = guess_input(self.url_edit.text(), self.config)
        self._navigate_tab(tab, target)
        tab.view.setFocus()

    def _navigate_tab(self, tab: BrowserTab, target: str) -> None:
        if target == "tigo://newtab":
            tab.load_newtab()
        else:
            tab.load_url(target)

    def _completer_activated(self, text: str) -> None:
        tab = self.current_tab()
        if tab:
            self._navigate_tab(tab, text)
            tab.view.setFocus()

    def _focus_address(self) -> None:
        self.url_edit.setFocus()
        self.url_edit.selectAll()

    def _update_completer(self, text: str) -> None:
        from PySide6.QtCore import QStringListModel

        seen: list[str] = []
        for candidate in self.history.suggestions(text, 8) + self.bookmarks.suggestions(text, 6):
            if candidate not in seen and candidate != text:
                seen.append(candidate)
        model = self.completer.model()
        if isinstance(model, QStringListModel):
            model.setStringList(seen)
        else:
            self.completer.setModel(QStringListModel(seen, self))

    # ================================================================ navegar
    def _go_back(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.view.back()

    def _go_forward(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.view.forward()

    def _reload_or_stop(self) -> None:
        if self._loading:
            self._stop()
        else:
            self._reload()

    def _reload(self, hard: bool = False) -> None:
        tab = self.current_tab()
        if not tab:
            return
        if tab.is_newtab():
            tab.load_newtab()
        elif hard:
            tab.page.triggerAction(tab.page.WebAction.ReloadAndBypassCache)
        else:
            tab.view.reload()

    def _stop(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.view.stop()

    def _go_home(self) -> None:
        tab = self.current_tab() or self.add_new_tab("tigo://newtab")
        if tab:
            self._navigate_tab(tab, str(self.config.get("homepage")))

    def open_url(self, url: str) -> None:
        self.add_new_tab(url)

    def submit_from_newtab(self, tab: BrowserTab, text: str) -> None:
        if not text.strip():
            return
        target = guess_input(text, self.config)
        self._navigate_tab(tab, target)

    def navigate_tab_for_page(self, page, url: str) -> None:
        for tab in self._all_tabs():
            if tab.page is page:
                self._navigate_tab(tab, url)
                return
        self.add_new_tab(url)

    def tab_for_page(self, page) -> BrowserTab | None:
        for tab in self._all_tabs():
            if tab.page is page:
                return tab
        return None

    def handle_tigo_command(self, page, url) -> None:
        """Comandos de la pagina de inicio: tigo://<comando>?parametros."""
        from .newtab import parse_command

        command, params = parse_command(url)
        tab = self.tab_for_page(page) or self.current_tab()
        if command == "open" and params.get("url"):
            self.open_url(params["url"])
        elif command == "search" and tab is not None:
            self.submit_from_newtab(tab, params.get("q", ""))
        elif command == "action":
            self.run_action(params.get("name", ""))
        elif command == "addshortcut":
            self.add_shortcut(params.get("name", ""), params.get("url", ""))
        elif command == "removeshortcut":
            self.remove_shortcut(params.get("url", ""))
        elif command == "newtab":
            self.add_new_tab("tigo://newtab")

    # =============================================================== eventos
    def _on_tab_changed(self, index: int) -> None:
        tab = self.tabs.widget(index)
        if not isinstance(tab, BrowserTab):
            return
        if self.url_edit.text() != tab.display_url():
            self.url_edit.setText(tab.display_url())
        self.setWindowTitle(f"{tab.title()} - TIGO BUSINESS")
        self._set_star_state(self.bookmarks.find_by_url(tab.current_url()) is not None)
        self.back_button.setEnabled(tab.view.history().canGoBack())
        self.forward_button.setEnabled(tab.view.history().canGoForward())
        self.zoom_label.setText(f"{int(round(tab.zoom() * 100))} %")
        self._update_security_icon(tab)
        if tab.is_newtab():
            tab.refresh_newtab()
        incognito = " [Incognito]" if tab.incognito else ""
        if tab.incognito:
            self.status_label.setText("Navegacion privada" + incognito)
        self.tabs.setTabIcon(index, tab.favicon() if not tab.is_newtab() else theme_mod.logo_icon())

    def _on_tab_title(self, tab: BrowserTab) -> None:
        index = self.tabs.indexOf(tab)
        if index >= 0:
            self.tabs.setTabText(index, tab.title()[:32])
            self.tabs.setTabToolTip(index, tab.title())
        if tab is self.current_tab():
            self.setWindowTitle(f"{tab.title()} - TIGO BUSINESS")
        if not tab.incognito and not tab.is_newtab():
            self.history.add(tab.current_url(), tab.title())

    def _on_tab_icon(self, tab: BrowserTab) -> None:
        index = self.tabs.indexOf(tab)
        if index >= 0:
            icon = tab.favicon()
            if not icon.isNull():
                self.tabs.setTabIcon(index, icon)

    def _on_tab_url(self, tab: BrowserTab) -> None:
        if tab is not self.current_tab():
            return
        self.url_edit.setText(tab.display_url())
        self._update_security_icon(tab)
        self._set_star_state(self.bookmarks.find_by_url(tab.current_url()) is not None)
        if not tab.incognito and not tab.is_newtab():
            self.history.add(tab.current_url(), tab.title())

    def _on_load_started(self, tab: BrowserTab) -> None:
        if tab is not self.current_tab():
            return
        self._loading = True
        self.progress.show()
        self.progress.setRange(0, 100)
        self.progress.setValue(5)
        self.reload_button.setIcon(
            theme_mod.icon("stop", theme_mod.palette(self.config.get("theme"))["text"], 20)
        )
        self.reload_button.setToolTip("Detener (Esc)")
        self.status_label.setText("Cargando...")
        self._update_security_icon(tab)

    def _on_load_progress(self, tab: BrowserTab, value: int) -> None:
        if tab is not self.current_tab():
            return
        self.progress.setValue(value)
        if value >= 100:
            QTimer.singleShot(400, self.progress.hide)

    def _on_load_finished(self, tab: BrowserTab, ok: bool) -> None:
        if tab is not self.current_tab():
            return
        self._loading = False
        self.progress.hide()
        self.reload_button.setIcon(
            theme_mod.icon("reload", theme_mod.palette(self.config.get("theme"))["text"], 20)
        )
        self.reload_button.setToolTip("Recargar (F5)")
        self.back_button.setEnabled(tab.view.history().canGoBack())
        self.forward_button.setEnabled(tab.view.history().canGoForward())
        self._update_security_icon(tab)
        self.status_label.setText("Listo" if ok else "No se pudo cargar la pagina")
        if ok and not tab.incognito and not tab.is_newtab():
            self.history.add(tab.current_url(), tab.title())

    def _on_audio_changed(self, tab: BrowserTab, audible: bool) -> None:
        index = self.tabs.indexOf(tab)
        if index < 0:
            return
        if audible:
            self.tabs.setTabText(index, "♪ " + tab.title()[:30])
        else:
            self.tabs.setTabText(index, tab.title()[:32])

    def _on_blocked(self, count: int) -> None:
        self.blocked_label.setText(f"{count} bloqueados")

    def _on_downloads_changed(self) -> None:
        active = self.downloads.active()
        self.download_button.setToolTip(
            f"Descargas ({active} activas)" if active else "Descargas (Ctrl+J)"
        )

    # =============================================================== seguridad
    def _update_security_icon(self, tab: BrowserTab) -> None:
        colors = theme_mod.palette(self.config.get("theme"))
        url = tab.current_url()
        if tab.is_newtab():
            self.security_button.setIcon(theme_mod.icon("globe", colors["muted"], 16))
            self.security_button.setToolTip("Pagina de inicio de TIGO BUSINESS")
            return
        if url.startswith("https://"):
            self.security_button.setIcon(theme_mod.icon("lock", colors["success"], 16))
            self.security_button.setToolTip("Conexion segura (HTTPS)")
        elif url.startswith("http://"):
            self.security_button.setIcon(theme_mod.icon("shield", colors["danger"], 16))
            self.security_button.setToolTip("Conexion no segura (HTTP)")
        else:
            self.security_button.setIcon(theme_mod.icon("globe", colors["muted"], 16))
            self.security_button.setToolTip(url)

    def _show_security_info(self) -> None:
        tab = self.current_tab()
        if not tab:
            return
        url = tab.current_url()
        if url.startswith("https://"):
            message = "Conexion cifrada con HTTPS.\nEl certificado del sitio fue validado por Chromium."
        elif url.startswith("http://"):
            message = "Este sitio no usa HTTPS. La informacion viaja sin cifrar."
        elif tab.is_newtab():
            message = "Pagina local de TIGO BUSINESS. No se envia informacion a Internet."
        else:
            message = url
        QMessageBox.information(self, "Seguridad de la conexion", message)

    def show_certificate_warning(self, host: str) -> None:
        if host in self._cert_warned:
            return
        self._cert_warned.add(host)
        self.status_label.setText(f"Certificado no valido: {host}")

    def ask_permission(self, page, host: str, feature: str) -> bool:
        dialog = PermissionDialog(host, feature, self)
        dialog.exec()
        allowed = dialog.allowed()
        origin = host
        self.config.set_permission(origin, feature, allowed)
        return allowed

    def set_web_fullscreen(self, enabled: bool) -> None:
        for widget in (
            self.toolbar,
            self.bookmark_bar,
            self.tabs.tabBar(),
            self.statusBar(),
        ):
            widget.setVisible(not enabled)
        if enabled:
            self.showFullScreen()
        else:
            self.showNormal()

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _print_page(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.print_page()

    def _toggle_mute(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.set_muted(not tab.is_muted())
            self.status_label.setText("Pestana silenciada" if tab.is_muted() else "Sonido activado")

    # ================================================================== zoom
    def zoom_by(self, delta: float) -> None:
        tab = self.current_tab()
        if not tab:
            return
        factor = min(3.0, max(0.25, tab.zoom() + delta))
        tab.set_zoom(factor)
        self.zoom_label.setText(f"{int(round(factor * 100))} %")
        self.status_label.setText(f"Zoom: {int(round(factor * 100))} %")

    def zoom_reset(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.set_zoom(1.0)
            self.zoom_label.setText("100 %")

    # ============================================================= marcadores
    def toggle_bookmark(self) -> None:
        tab = self.current_tab()
        if not tab or tab.is_newtab():
            return
        saved = self.bookmarks.toggle(tab.title(), tab.current_url())
        self._set_star_state(saved)
        self._rebuild_bookmark_bar()
        self.status_label.setText("Marcador guardado" if saved else "Marcador eliminado")

    def _rebuild_bookmark_bar(self) -> None:
        while self.bookmark_layout.count():
            item = self.bookmark_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        colors = theme_mod.palette(self.config.get("theme"))
        folder_icon = theme_mod.icon("folder", colors["muted"], 16)
        for item in self.bookmarks.all():
            folder = item.get("folder", "")
            if folder:
                continue
            button = QToolButton()
            button.setText(item.get("title", item["url"])[:22])
            button.setToolTip(f"{item.get('title', '')}\n{item['url']}")
            button.setIcon(theme_mod.icon("globe", colors["muted"], 14))
            button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            button.setProperty("bookmarkUrl", item["url"])
            button.setAutoRaise(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, url=item["url"]: self.open_url(url))
            self.bookmark_layout.addWidget(button)
        for folder in self.bookmarks.folders():
            button = QToolButton()
            button.setText(folder)
            button.setIcon(folder_icon)
            button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            button.setAutoRaise(True)
            button.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(button)
            for entry in self.bookmarks.in_folder(folder):
                menu.addAction(
                    entry.get("title", entry["url"]),
                    lambda _checked=False, url=entry["url"]: self.open_url(url),
                )
            button.setMenu(menu)
            self.bookmark_layout.addWidget(button)
        self.bookmark_layout.addStretch(1)

    # ================================================================ menu
    def _show_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction(self.new_tab_action)
        menu.addAction(self.new_window_action)
        menu.addAction(self.incognito_action)
        menu.addAction(self.reopen_tab_action)
        menu.addSeparator()
        menu.addAction(self.bookmarks_action)
        menu.addAction(self.history_action)
        menu.addAction(self.downloads_action)
        menu.addAction(self.passwords_action)
        menu.addSeparator()
        zoom_menu = menu.addMenu("Zoom")
        zoom_menu.addAction(self.zoom_in_action)
        zoom_menu.addAction(self.zoom_out_action)
        zoom_menu.addAction(self.zoom_reset_action)
        menu.addAction(self.print_action)
        menu.addAction(self.fullscreen_action)
        menu.addSeparator()
        menu.addAction(self.settings_action)
        menu.addAction("Acerca de TIGO BUSINESS", lambda: self.run_action("about"))
        menu.exec(self.menu_button.mapToGlobal(self.menu_button.rect().bottomLeft()))

    def run_action(self, name: str) -> None:
        if name == "settings":
            self.open_settings()
        elif name == "bookmarks":
            self.open_bookmarks()
        elif name == "history":
            self.open_history()
        elif name == "downloads":
            self.open_downloads()
        elif name == "passwords":
            self.open_passwords()
        elif name == "newtab":
            self.add_new_tab("tigo://newtab")
        elif name == "bookmark":
            self.toggle_bookmark()
        elif name == "about":
            self.show_about()
        elif name == "incognito":
            self.new_incognito_tab()

    # ============================================================== dialogos
    def open_bookmarks(self) -> None:
        dialog = BookmarksDialog(
            self.bookmarks, self._rebuild_bookmark_bar, self.open_url, self
        )
        dialog.exec()

    def open_history(self) -> None:
        dialog = HistoryDialog(self.history, self.open_url, lambda: None, self)
        dialog.exec()

    def open_downloads(self) -> None:
        dialog = DownloadsDialog(self.downloads, self)
        dialog.exec()

    def open_passwords(self) -> None:
        def fill(password: str, username: str) -> None:
            tab = self.current_tab()
            if tab:
                tab.fill_password(username, password)
                self.status_label.setText("Credenciales rellenadas en la pagina activa")

        PasswordsDialog(self.vault, fill, self).exec()

    def open_cookies(self) -> None:
        CookiesDialog(self.profile, self).exec()

    def open_permissions(self) -> None:
        from .dialogs import PermissionsDialog

        PermissionsDialog(self.config, self).exec()

    def clear_navigation_data(self) -> None:
        answer = QMessageBox.question(
            self,
            "Borrar datos de navegacion",
            "Se borraran el historial, las cookies, la cache y los datos de sitios. Continuar?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self.history.clear()
        self.profile.cookieStore().deleteAllCookies()
        self.profile.clearHttpCache()
        for tab in self._all_tabs():
            if not tab.incognito:
                tab.view.page().runJavaScript(
                    "try{localStorage.clear();sessionStorage.clear();}catch(e){}"
                )
        self.status_label.setText("Datos de navegacion eliminados")

    def open_settings(self) -> None:
        dialog = SettingsDialog(
            self.config,
            self.clear_navigation_data,
            self.open_cookies,
            self,
            self.open_permissions,
        )
        if dialog.exec() != dialog.Accepted:
            return
        values = dialog.values()
        theme_changed = values.get("theme") != self.config.get("theme")
        self.config.update(values)
        self.config.save()
        self.apply_theme()
        self.profile.setHttpAcceptLanguage(str(self.config.get("page_language")))
        for tab in self._all_tabs():
            tab.page.reload_settings()
            tab.set_zoom(float(self.config.get("default_zoom") or 100) / 100.0)
        if theme_changed:
            self.apply_theme()
            for tab in self._all_tabs():
                if tab.is_newtab():
                    tab.refresh_newtab()
        self._rebuild_bookmark_bar()
        self._on_tab_changed(self.tabs.currentIndex())
        self.status_label.setText("Configuracion guardada")

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "Acerca de TIGO BUSINESS",
            "<h3>TIGO BUSINESS</h3>"
            "<p>Navegador de escritorio basado en el motor Chromium (Qt WebEngine).</p>"
            "<p>Version 1.0.0</p>"
            "<p>Compatible con HTML5, CSS3, JavaScript moderno, WebGL y video HTML5.<br>"
            "Cookies, sesiones, almacenamiento local y validacion HTTPS.</p>"
            "<p>Los datos se guardan solo en este equipo.</p>",
        )

    # ============================================================== newtab API
    def add_shortcut(self, name: str, url: str) -> None:
        shortcuts = list(self.config.get("shortcuts") or [])
        if any(item.get("url") == url for item in shortcuts):
            return
        shortcuts.append({"name": name.strip() or url, "url": url.strip()})
        self.config.set("shortcuts", shortcuts)
        self.config.save()
        tab = self.current_tab()
        if tab:
            tab.refresh_newtab()

    def remove_shortcut(self, url: str) -> None:
        shortcuts = [item for item in (self.config.get("shortcuts") or []) if item.get("url") != url]
        self.config.set("shortcuts", shortcuts)
        self.config.save()
        tab = self.current_tab()
        if tab:
            tab.refresh_newtab()

    # =============================================================== sesion
    def _restore_session(self) -> None:
        urls: list[str] = []
        if self.config.get("restore_session") and SESSION_FILE.exists():
            try:
                data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
                urls = [url for url in data.get("tabs", []) if isinstance(url, str)]
            except (OSError, ValueError):
                urls = []
        if not urls:
            urls = ["tigo://newtab"]
        for url in urls[:12]:
            self.add_new_tab(url, background=True)
        self.tabs.setCurrentIndex(0)
        self._on_tab_changed(0)

    def _save_session(self) -> None:
        if not self.config.get("restore_session"):
            try:
                SESSION_FILE.unlink(missing_ok=True)
            except OSError:
                pass
            return
        urls: list[str] = []
        for tab in self._all_tabs():
            if tab.incognito:
                continue
            url = tab.current_url()
            urls.append(url if url else "tigo://newtab")
        try:
            SESSION_FILE.write_text(json.dumps({"tabs": urls}, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    # ================================================================ cierre
    def closeEvent(self, event) -> None:  # noqa: N802
        self._save_session()
        self.config.save()
        try:
            self.history.close()
        except Exception:
            pass
        super().closeEvent(event)
