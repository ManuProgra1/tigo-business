"""Punto de entrada de TIGO BUSINESS."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from tigo.config import Config
from tigo.main_window import TigoBrowser


def main() -> int:
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    app.setApplicationName("TIGO BUSINESS")
    app.setApplicationDisplayName("TIGO BUSINESS")
    app.setOrganizationName("Tigo Business")
    app.setDesktopFileName("tigo-business")

    from tigo import theme

    app.setWindowIcon(theme.logo_icon())

    config = Config()

    # La ventana configura el perfil persistente (cookies, sesiones, cache) antes
    # de crear la primera pagina del motor Chromium.
    window = TigoBrowser(config)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
