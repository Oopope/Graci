"""Resolución de rutas de recursos y directorios de datos del usuario."""

import os
from pathlib import Path
import sys

from PyQt6.QtCore import QStandardPaths

RUTA_RAIZ_DESARROLLO = Path(__file__).resolve().parent.parent


def ruta_base_recursos() -> Path:
    """Devuelve la raíz donde viven los recursos en desarrollo o dentro del .exe."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return RUTA_RAIZ_DESARROLLO


def ruta_recurso(*partes: str) -> Path:
    """Resuelve una ruta relativa a los recursos empaquetados (assets, ui/tema.qss, etc.)."""
    return ruta_base_recursos().joinpath(*partes)


def ruta_datos_usuario(*partes: str) -> Path:
    """Retorna una ruta escribible en %LOCALAPPDATA%\\GRACI (fuera de la carpeta del programa)."""
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        carpeta = Path(local_app_data) / "GRACI"
    else:
        base = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
        carpeta = Path(base) if base else Path.home() / "AppData" / "Local" / "GRACI"
        if carpeta.name.lower() != "graci":
            carpeta = carpeta / "GRACI"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta.joinpath(*partes) if partes else carpeta
