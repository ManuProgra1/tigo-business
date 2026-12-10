"""Dialogos de TIGO BUSINESS: marcadores, historial, contrasenas, cookies, ajustes."""

from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QDateTime, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import theme as theme_mod
from .config import SEARCH_ENGINES, Config


# --------------------------------------------------------------------------
# Marcadores
# --------------------------------------------------------------------------
class BookmarkEditDialog(QDialog):
    def __init__(self, parent=None, title: str = "", url: str = "", folder: str = "", folders=None):
        super().__init__(parent)
        self.setWindowTitle("Marcador")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)
        self.title_edit = QLineEdit(title)
        self.url_edit = QLineEdit(url)
        self.folder_combo = QComboBox()
        self.folder_combo.setEditable(True)
        self.folder_combo.addItem("")
        for name in folders or []:
            self.folder_combo.addItem(name)
        self.folder_combo.setCurrentText(folder)
        layout.addRow("Nombre", self.title_edit)
        layout.addRow("Direccion", self.url_edit)
        layout.addRow("Carpeta", self.folder_combo)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _accept(self) -> None:
        url = self.url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "TIGO BUSINESS", "Escribe una direccion.")
            return
        if not url.startswith(("http://", "https://", "file://")):
            url = "https://" + url
            self.url_edit.setText(url)
        if not self.title_edit.text().strip():
            self.title_edit.setText(url)
        self.accept()

    def values(self):
        return (
            self.title_edit.text().strip(),
            self.url_edit.text().strip(),
            self.folder_combo.currentText().strip(),
        )


class BookmarksDialog(QDialog):
    def __init__(self, bookmarks, on_change, open_url, parent=None):
        super().__init__(parent)
        self.bookmarks = bookmarks
        self.on_change = on_change
        self.open_url = open_url
        self.setWindowTitle("Marcadores - TIGO BUSINESS")
        self.resize(760, 500)

        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("Marcadores")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar marcador...")
        self.search.setMaximumWidth(240)
        self.search.textChanged.connect(self.refresh)
        header.addWidget(self.search)
        layout.addLayout(header)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Nombre", "Direccion", "Carpeta"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(lambda item, _col: self._open())
        layout.addWidget(self.tree, 1)

        row = QHBoxLayout()
        add_button = QPushButton("Nuevo marcador")
        add_button.setObjectName("primary")
        add_button.clicked.connect(self._add)
        edit_button = QPushButton("Editar")
        edit_button.clicked.connect(self._edit)
        open_button = QPushButton("Abrir")
        open_button.clicked.connect(self._open)
        remove_button = QPushButton("Eliminar")
        remove_button.clicked.connect(self._remove)
        for button in (add_button, edit_button, open_button):
            row.addWidget(button)
        row.addStretch(1)
        row.addWidget(remove_button)
        layout.addLayout(row)
        self.refresh()

    def refresh(self) -> None:
        query = self.search.text().strip().lower()
        self.tree.clear()
        for item in self.bookmarks.all():
            if query and query not in item.get("title", "").lower() and query not in item["url"].lower():
                continue
            node = QTreeWidgetItem([item.get("title", item["url"]), item["url"], item.get("folder", "")])
            node.setData(0, Qt.UserRole, item["id"])
            node.setToolTip(1, item["url"])
            self.tree.addTopLevelItem(node)

    def _selected(self) -> dict | None:
        node = self.tree.currentItem()
        if not node:
            return None
        item_id = node.data(0, Qt.UserRole)
        return next((i for i in self.bookmarks.items if i["id"] == item_id), None)

    def _add(self) -> None:
        dialog = BookmarkEditDialog(self, folders=self.bookmarks.folders())
        if dialog.exec() == QDialog.Accepted:
            title, url, folder = dialog.values()
            self.bookmarks.add(title, url, folder)
            self.refresh()
            self.on_change()

    def _edit(self) -> None:
        item = self._selected()
        if not item:
            return
        dialog = BookmarkEditDialog(
            self, item.get("title", ""), item["url"], item.get("folder", ""), self.bookmarks.folders()
        )
        if dialog.exec() == QDialog.Accepted:
            title, url, folder = dialog.values()
            self.bookmarks.update(item["id"], title, url, folder)
            self.refresh()
            self.on_change()

    def _remove(self) -> None:
        item = self._selected()
        if not item:
            return
        self.bookmarks.remove(item["id"])
        self.refresh()
        self.on_change()

    def _open(self) -> None:
        item = self._selected()
        if item:
            self.open_url(item["url"])


# --------------------------------------------------------------------------
# Historial
# --------------------------------------------------------------------------
class HistoryDialog(QDialog):
    def __init__(self, history, open_url, on_clear, parent=None):
        super().__init__(parent)
        self.history = history
        self.open_url = open_url
        self.on_clear = on_clear
        self.setWindowTitle("Historial - TIGO BUSINESS")
        self.resize(820, 520)

        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("Historial")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar en el historial...")
        self.search.setMaximumWidth(300)
        self.search.textChanged.connect(self.refresh)
        header.addWidget(self.search)
        layout.addLayout(header)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Pagina", "Direccion", "Fecha"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(lambda item, _col: self._open())
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.tree, 1)

        row = QHBoxLayout()
        open_button = QPushButton("Abrir")
        open_button.clicked.connect(self._open)
        delete_button = QPushButton("Eliminar seleccionado")
        delete_button.clicked.connect(self._delete)
        clear_button = QPushButton("Borrar todo el historial")
        clear_button.clicked.connect(self._clear)
        row.addWidget(open_button)
        row.addWidget(delete_button)
        row.addStretch(1)
        row.addWidget(clear_button)
        layout.addLayout(row)
        self.refresh()

    def refresh(self) -> None:
        self.tree.clear()
        for row_id, url, title, ts in self.history.search(self.search.text().strip(), 800):
            stamp = QDateTime.fromSecsSinceEpoch(int(ts)).toString("dd/MM/yyyy HH:mm")
            node = QTreeWidgetItem([title or url, url, stamp])
            node.setData(0, Qt.UserRole, row_id)
            node.setToolTip(1, url)
            self.tree.addTopLevelItem(node)

    def _open(self) -> None:
        node = self.tree.currentItem()
        if node:
            self.open_url(node.text(1))

    def _delete(self) -> None:
        for node in self.tree.selectedItems():
            self.history.delete(int(node.data(0, Qt.UserRole)))
        self.refresh()

    def _clear(self) -> None:
        answer = QMessageBox.question(
            self,
            "Borrar historial",
            "Se eliminaran todas las paginas registradas. Continuar?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.history.clear()
            self.refresh()
            self.on_clear()


# --------------------------------------------------------------------------
# Contrasenas
# --------------------------------------------------------------------------
class PasswordDialog(QDialog):
    def __init__(self, parent=None, site: str = "", username: str = "", password: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Entrada de contrasena")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)
        self.site = QLineEdit(site)
        self.site.setPlaceholderText("https://sitio.com")
        self.username = QLineEdit(username)
        self.password = QLineEdit(password)
        self.password.setEchoMode(QLineEdit.Password)
        show = QCheckBox("Mostrar contrasena")
        show.toggled.connect(
            lambda checked: self.password.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)
        )
        layout.addRow("Sitio", self.site)
        layout.addRow("Usuario", self.username)
        layout.addRow("Contrasena", self.password)
        layout.addRow("", show)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _accept(self) -> None:
        if not self.site.text().strip() or not self.password.text():
            QMessageBox.warning(self, "TIGO BUSINESS", "Sitio y contrasena son obligatorios.")
            return
        self.accept()

    def values(self):
        site = self.site.text().strip()
        if not site.startswith(("http://", "https://")):
            site = "https://" + site
        return site, self.username.text().strip(), self.password.text()


class PasswordsDialog(QDialog):
    def __init__(self, vault, fill_callback, parent=None):
        super().__init__(parent)
        self.vault = vault
        self.fill_callback = fill_callback
        self.setWindowTitle("Contrasenas - TIGO BUSINESS")
        self.resize(640, 460)

        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("Contrasenas guardadas")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        from .vault import DPAPI_AVAILABLE

        badge = QLabel(
            "Cifrado con Windows DPAPI" if DPAPI_AVAILABLE else "Aviso: cifrado debil (DPAPI no disponible)"
        )
        badge.setObjectName("hint")
        header.addWidget(badge)
        layout.addLayout(header)

        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _item: self._fill())
        layout.addWidget(self.list, 1)

        row = QHBoxLayout()
        add_button = QPushButton("Agregar")
        add_button.setObjectName("primary")
        add_button.clicked.connect(self._add)
        fill_button = QPushButton("Rellenar en la pagina activa")
        fill_button.clicked.connect(self._fill)
        reveal_button = QPushButton("Ver / copiar")
        reveal_button.clicked.connect(self._reveal)
        edit_button = QPushButton("Editar")
        edit_button.clicked.connect(self._edit)
        delete_button = QPushButton("Eliminar")
        delete_button.clicked.connect(self._delete)
        for button in (add_button, fill_button, reveal_button, edit_button):
            row.addWidget(button)
        row.addStretch(1)
        row.addWidget(delete_button)
        layout.addLayout(row)
        self.refresh()

    def refresh(self) -> None:
        self.list.clear()
        for entry in self.vault.entries:
            text = f"{entry.get('site', '')}  -  {entry.get('username', '')}"
            node = QListWidgetItem(text)
            node.setData(Qt.UserRole, entry["id"])
            self.list.addItem(node)
        if not self.vault.entries:
            self.list.addItem("No hay contrasenas guardadas.")

    def _selected(self) -> dict | None:
        node = self.list.currentItem()
        if not node:
            return None
        item_id = node.data(Qt.UserRole)
        return next((e for e in self.vault.entries if e["id"] == item_id), None)

    def _add(self) -> None:
        dialog = PasswordDialog(self)
        if dialog.exec() == QDialog.Accepted:
            site, username, password = dialog.values()
            self.vault.add(site, username, password)
            self.refresh()

    def _edit(self) -> None:
        entry = self._selected()
        if not entry:
            return
        dialog = PasswordDialog(
            self, entry.get("site", ""), entry.get("username", ""), self.vault.password_of(entry)
        )
        if dialog.exec() == QDialog.Accepted:
            site, username, password = dialog.values()
            self.vault.update(entry["id"], site, username, password)
            self.refresh()

    def _reveal(self) -> None:
        entry = self._selected()
        if not entry:
            return
        from PySide6.QtWidgets import QApplication

        password = self.vault.password_of(entry)
        QApplication.clipboard().setText(password)
        QMessageBox.information(
            self,
            "TIGO BUSINESS",
            f"Usuario: {entry.get('username', '')}\nContrasena copiada al portapapeles.",
        )

    def _fill(self) -> None:
        entry = self._selected()
        if not entry:
            return
        self.fill_callback(self.vault.password_of(entry), entry.get("username", ""))

    def _delete(self) -> None:
        entry = self._selected()
        if not entry:
            return
        if QMessageBox.question(self, "Eliminar", "Eliminar esta contrasena?") == QMessageBox.Yes:
            self.vault.remove(entry["id"])
            self.refresh()


# --------------------------------------------------------------------------
# Cookies
# --------------------------------------------------------------------------
class CookiesDialog(QDialog):
    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.cookies: list[tuple[str, str, str]] = []
        self.setWindowTitle("Cookies - TIGO BUSINESS")
        self.resize(680, 460)
        layout = QVBoxLayout(self)
        title = QLabel("Cookies almacenadas")
        title.setObjectName("title")
        layout.addWidget(title)
        hint = QLabel("Las cookies guardan sesiones. Eliminarlas cierra la sesion en los sitios abiertos.")
        hint.setObjectName("hint")
        layout.addWidget(hint)
        self.list = QListWidget()
        layout.addWidget(self.list, 1)
        row = QHBoxLayout()
        reload_button = QPushButton("Actualizar")
        reload_button.clicked.connect(self._load)
        clear_button = QPushButton("Eliminar todas")
        clear_button.clicked.connect(self._clear)
        row.addWidget(reload_button)
        row.addStretch(1)
        row.addWidget(clear_button)
        layout.addLayout(row)
        self._loaded = False
        self._load()

    def _load(self) -> None:
        self.cookies.clear()
        self.list.clear()
        store = self.profile.cookieStore()
        if not self._loaded:
            store.cookieAdded.connect(self._on_cookie)
            self._loaded = True
        store.loadAllCookies()

    def _on_cookie(self, cookie) -> None:
        domain = cookie.domain()
        name = bytes(cookie.name()).decode("utf-8", "replace")
        value = bytes(cookie.value()).decode("utf-8", "replace")
        self.cookies.append((domain, name, value))
        preview = value if len(value) < 40 else value[:40] + "..."
        self.list.addItem(f"{domain}  |  {name} = {preview}")

    def _clear(self) -> None:
        if QMessageBox.question(self, "Cookies", "Eliminar todas las cookies?") != QMessageBox.Yes:
            return
        self.profile.cookieStore().deleteAllCookies()
        self.cookies.clear()
        self.list.clear()


# --------------------------------------------------------------------------
# Permisos de sitios
# --------------------------------------------------------------------------
class PermissionsDialog(QDialog):
    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Permisos de sitios - TIGO BUSINESS")
        self.resize(620, 420)
        layout = QVBoxLayout(self)
        title = QLabel("Permisos por sitio web")
        title.setObjectName("title")
        layout.addWidget(title)
        hint = QLabel(
            "Cuando un sitio pide camara, microfono, ubicacion u otro permiso, TIGO BUSINESS "
            "pregunta y recuerda la respuesta. Aqui puedes revisarla o quitarla."
        )
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        layout.addWidget(hint)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Sitio", "Permiso", "Decision"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tree.setRootIsDecorated(False)
        layout.addWidget(self.tree, 1)
        row = QHBoxLayout()
        remove_button = QPushButton("Quitar permiso")
        remove_button.clicked.connect(self._remove)
        reset_button = QPushButton("Restablecer todos")
        reset_button.clicked.connect(self._reset)
        row.addWidget(remove_button)
        row.addStretch(1)
        row.addWidget(reset_button)
        layout.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
        self.refresh()

    def refresh(self) -> None:
        self.tree.clear()
        permissions = self.config.get("permissions") or {}
        for origin, features in sorted(permissions.items()):
            for feature, allowed in sorted(features.items()):
                node = QTreeWidgetItem([origin, feature, "Permitido" if allowed else "Bloqueado"])
                node.setData(0, Qt.UserRole, (origin, feature))
                self.tree.addTopLevelItem(node)
        if not permissions:
            self.tree.addTopLevelItem(QTreeWidgetItem(["Sin permisos guardados", "", ""]))

    def _remove(self) -> None:
        node = self.tree.currentItem()
        if not node:
            return
        data = node.data(0, Qt.UserRole)
        if not data:
            return
        origin, feature = data
        permissions = self.config.get("permissions") or {}
        if origin in permissions:
            permissions[origin].pop(feature, None)
            if not permissions[origin]:
                permissions.pop(origin)
        self.config.set("permissions", permissions)
        self.config.save()
        self.refresh()

    def _reset(self) -> None:
        self.config.set("permissions", {})
        self.config.save()
        self.refresh()


# --------------------------------------------------------------------------
# Configuracion
# --------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(
        self, config: Config, clear_site_data, open_cookies, parent=None, open_permissions=None
    ):
        super().__init__(parent)
        self.config = config
        self.clear_site_data = clear_site_data
        self.open_cookies = open_cookies
        self.open_permissions = open_permissions
        self.setWindowTitle("Configuracion - TIGO BUSINESS")
        self.resize(720, 560)

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)

        # -------------------------------------------------------- general
        general = QWidget()
        form = QFormLayout(general)
        self.search_combo = QComboBox()
        for key, engine in SEARCH_ENGINES.items():
            self.search_combo.addItem(engine["name"], key)
        index = self.search_combo.findData(config.get("search_engine"))
        self.search_combo.setCurrentIndex(max(index, 0))
        form.addRow("Motor de busqueda", self.search_combo)

        self.home_edit = QLineEdit(str(config.get("homepage")))
        form.addRow("Pagina de inicio", self.home_edit)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Oscuro", "dark")
        self.theme_combo.addItem("Claro", "light")
        self.theme_combo.setCurrentIndex(max(self.theme_combo.findData(config.get("theme")), 0))
        form.addRow("Tema", self.theme_combo)

        download_row = QHBoxLayout()
        self.download_edit = QLineEdit(str(config.get("download_dir")))
        browse = QPushButton("Elegir...")
        browse.clicked.connect(self._pick_folder)
        download_row.addWidget(self.download_edit)
        download_row.addWidget(browse)
        form.addRow("Carpeta de descargas", download_row)

        self.ask_folder = QCheckBox("Preguntar donde guardar cada archivo")
        self.ask_folder.setChecked(bool(config.get("ask_download_folder")))
        form.addRow("", self.ask_folder)

        self.language_combo = QComboBox()
        for code, label in (
            ("es-ES", "Espanol (Espana)"),
            ("es-419", "Espanol (Latinoamerica)"),
            ("en-US", "Ingles (Estados Unidos)"),
            ("pt-BR", "Portugues (Brasil)"),
        ):
            self.language_combo.addItem(label, code)
        self.language_combo.setCurrentIndex(max(self.language_combo.findData(config.get("page_language")), 0))
        form.addRow("Idioma preferido de las paginas", self.language_combo)

        self.font_spin = QSpinBox()
        self.font_spin.setRange(10, 28)
        self.font_spin.setValue(int(config.get("font_size") or 16))
        form.addRow("Tamano de fuente de las paginas", self.font_spin)

        self.zoom_spin = QSpinBox()
        self.zoom_spin.setRange(50, 200)
        self.zoom_spin.setSingleStep(10)
        self.zoom_spin.setSuffix(" %")
        self.zoom_spin.setValue(int(config.get("default_zoom") or 100))
        form.addRow("Zoom predeterminado", self.zoom_spin)

        self.foreground_check = QCheckBox("Abrir las pestanas nuevas en primer plano")
        self.foreground_check.setChecked(bool(config.get("open_tabs_foreground")))
        form.addRow("", self.foreground_check)

        self.restore_check = QCheckBox("Restaurar las pestanas al iniciar")
        self.restore_check.setChecked(bool(config.get("restore_session")))
        form.addRow("", self.restore_check)
        tabs.addTab(general, "General")

        # ------------------------------------------------------ privacidad
        privacy = QWidget()
        pv = QVBoxLayout(privacy)
        security_box = QGroupBox("Proteccion")
        sb = QVBoxLayout(security_box)
        self.adblock_check = QCheckBox("Bloquear anuncios")
        self.adblock_check.setChecked(bool(config.get("adblock")))
        self.tracker_check = QCheckBox("Bloquear rastreadores")
        self.tracker_check.setChecked(bool(config.get("block_trackers")))
        self.dnt_check = QCheckBox("Enviar la senal No rastrear (DNT)")
        self.dnt_check.setChecked(bool(config.get("do_not_track")))
        for widget in (self.adblock_check, self.tracker_check, self.dnt_check):
            sb.addWidget(widget)
        pv.addWidget(security_box)

        cookies_box = QGroupBox("Cookies")
        cb = QFormLayout(cookies_box)
        self.cookie_combo = QComboBox()
        self.cookie_combo.addItem("Permitir todas", "allow_all")
        self.cookie_combo.addItem("Bloquear cookies de terceros", "block_third_party")
        self.cookie_combo.addItem("Bloquear todas", "block_all")
        self.cookie_combo.setCurrentIndex(max(self.cookie_combo.findData(config.get("cookie_policy")), 0))
        cb.addRow("Politica", self.cookie_combo)
        cookie_button = QPushButton("Ver y eliminar cookies...")
        cookie_button.clicked.connect(self.open_cookies)
        cb.addRow("", cookie_button)
        pv.addWidget(cookies_box)

        content_box = QGroupBox("Contenido")
        cv = QVBoxLayout(content_box)
        self.js_check = QCheckBox("Permitir JavaScript")
        self.js_check.setChecked(bool(config.get("javascript")))
        self.images_check = QCheckBox("Cargar imagenes automaticamente")
        self.images_check.setChecked(bool(config.get("images")))
        self.webgl_check = QCheckBox("Permitir WebGL (3D y video acelerado)")
        self.webgl_check.setChecked(bool(config.get("webgl")))
        self.autoplay_check = QCheckBox("Permitir reproduccion automatica de video y audio")
        self.autoplay_check.setChecked(bool(config.get("autoplay")))
        for widget in (self.js_check, self.images_check, self.webgl_check, self.autoplay_check):
            cv.addWidget(widget)
        pv.addWidget(content_box)

        if self.open_permissions is not None:
            permissions_button = QPushButton("Administrar permisos de sitios web...")
            permissions_button.clicked.connect(self.open_permissions)
            pv.addWidget(permissions_button)

        data_button = QPushButton("Borrar datos de navegacion (historial, cookies, cache)")
        data_button.clicked.connect(self.clear_site_data)
        pv.addWidget(data_button)
        pv.addStretch(1)
        tabs.addTab(privacy, "Privacidad")

        # -------------------------------------------------------- seguridad
        security = QWidget()
        sv = QVBoxLayout(security)
        cert_box = QGroupBox("Certificados HTTPS")
        cv2 = QVBoxLayout(cert_box)
        note = QLabel(
            "TIGO BUSINESS valida siempre los certificados HTTPS. Solo activa la opcion siguiente "
            "si confias por completo en la red en la que trabajas."
        )
        note.setWordWrap(True)
        note.setObjectName("hint")
        cv2.addWidget(note)
        self.cert_check = QCheckBox("Aceptar certificados HTTPS no validos (no recomendado)")
        self.cert_check.setChecked(bool(config.get("ignore_cert_errors")))
        cv2.addWidget(self.cert_check)
        sv.addWidget(cert_box)

        info = QLabel(
            "Los datos se guardan solo en este equipo, en la carpeta del usuario. "
            "Las contrasenas se cifran con el sistema operativo. TIGO BUSINESS no envia "
            "informacion personal a ningun servidor propio."
        )
        info.setWordWrap(True)
        info.setObjectName("hint")
        sv.addWidget(info)
        sv.addStretch(1)
        tabs.addTab(security, "Seguridad")

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de descargas", self.download_edit.text())
        if folder:
            self.download_edit.setText(folder)

    def values(self) -> dict:
        homepage = self.home_edit.text().strip() or "tigo://newtab"
        if homepage != "tigo://newtab" and not homepage.startswith(("http://", "https://", "file://")):
            homepage = "https://" + homepage
        return {
            "search_engine": self.search_combo.currentData(),
            "homepage": homepage,
            "theme": self.theme_combo.currentData(),
            "download_dir": self.download_edit.text().strip(),
            "ask_download_folder": self.ask_folder.isChecked(),
            "page_language": self.language_combo.currentData(),
            "font_size": self.font_spin.value(),
            "default_zoom": self.zoom_spin.value(),
            "open_tabs_foreground": self.foreground_check.isChecked(),
            "restore_session": self.restore_check.isChecked(),
            "adblock": self.adblock_check.isChecked(),
            "block_trackers": self.tracker_check.isChecked(),
            "do_not_track": self.dnt_check.isChecked(),
            "cookie_policy": self.cookie_combo.currentData(),
            "javascript": self.js_check.isChecked(),
            "images": self.images_check.isChecked(),
            "webgl": self.webgl_check.isChecked(),
            "autoplay": self.autoplay_check.isChecked(),
            "ignore_cert_errors": self.cert_check.isChecked(),
        }


class PermissionDialog(QMessageBox):
    def __init__(self, host: str, feature: str, parent=None):
        label = {
            "microphone": "usar el microfono",
            "camera": "usar la camara",
            "location": "conocer tu ubicacion",
            "notifications": "enviar notificaciones",
            "clipboard": "usar el portapapeles",
            "fonts": "leer las fuentes instaladas",
            "screen_share": "compartir tu pantalla",
            "mouse_lock": "bloquear el puntero",
            "midi": "usar dispositivos MIDI",
        }.get(feature, feature)
        super().__init__(parent)
        self.setWindowTitle("Permiso de sitio web")
        self.setIcon(QMessageBox.Question)
        self.setText(f"{host} quiere {label}.")
        self.setInformativeText("Puedes cambiar esta decision en Configuracion > Privacidad.")
        self.ok_button = self.addButton("Permitir", QMessageBox.AcceptRole)
        self.block_button = self.addButton("Bloquear", QMessageBox.RejectRole)
        self.setDefaultButton(self.block_button)

    def allowed(self) -> bool:
        return self.clickedButton() is self.ok_button
