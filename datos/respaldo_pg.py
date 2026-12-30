"""Respaldo y restauración real de PostgreSQL con pg_dump y pg_restore."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from datos.bd import obtener_configuracion_bd
from datos.rutas import ruta_datos_usuario


def _clave_version(ruta: Path) -> tuple[int, ...]:
    partes = re.findall(r"\d+", ruta.parent.parent.name)
    return tuple(int(p) for p in partes) if partes else (0,)


def localizar_herramienta_pg(nombre: str) -> Path | None:
    """Localiza pg_dump o pg_restore en PATH o en la instalación de PostgreSQL."""
    candidatos_nombre = [f"{nombre}.exe", nombre] if sys.platform == "win32" else [nombre]
    for cmd in candidatos_nombre:
        encontrado = shutil.which(cmd)
        if encontrado:
            return Path(encontrado)

    rutas_bin: list[Path] = []
    for var in ("PGBIN", "PGHOME"):
        valor = os.getenv(var, "").strip()
        if valor:
            base = Path(valor)
            rutas_bin.append(base if base.name.lower() == "bin" else base / "bin")

    if sys.platform == "win32":
        raices = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "PostgreSQL",
        ]
        encontrados: list[Path] = []
        for raiz in raices:
            if not raiz.exists():
                continue
            for carpeta in raiz.iterdir():
                if not carpeta.is_dir():
                    continue
                exe = carpeta / "bin" / f"{nombre}.exe"
                if exe.is_file():
                    encontrados.append(exe)
        if encontrados:
            encontrados.sort(key=_clave_version, reverse=True)
            return encontrados[0]

    for directorio in rutas_bin:
        for cmd in candidatos_nombre:
            exe = directorio / cmd
            if exe.is_file():
                return exe

    return None


def _limpiar_secreto(texto: str, password: str) -> str:
    limpio = (texto or "").strip()
    if password:
        limpio = limpio.replace(password, "***")
    return limpio


def _entorno_pg(password: str) -> dict[str, str]:
    env = os.environ.copy()
    if password:
        env["PGPASSWORD"] = password
    return env


def _flags_subprocess() -> int:
    if sys.platform == "win32":
        return getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return 0


def carpeta_respaldos() -> Path:
    """Carpeta de usuario para almacenar respaldos sin escribir junto al ejecutable."""
    return ruta_datos_usuario("respaldos")


def nombre_archivo_respaldo_sugerido() -> str:
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"graci_respaldo_{marca}.backup"


def ejecutar_respaldo_pg(ruta_destino: str) -> tuple[bool, str]:
    """Crea un respaldo en formato custom (.backup) usando pg_dump."""
    exe = localizar_herramienta_pg("pg_dump")
    if exe is None:
        return (
            False,
            "No se encontró pg_dump en la instalación de PostgreSQL ni en el PATH del sistema.",
        )

    destino = Path(ruta_destino)
    destino.parent.mkdir(parents=True, exist_ok=True)

    cfg = obtener_configuracion_bd()
    comando = [
        str(exe),
        "-h",
        cfg["host"],
        "-p",
        cfg["port"],
        "-U",
        cfg["user"],
        "-d",
        cfg["dbname"],
        "-F",
        "c",
        "-b",
        "-f",
        str(destino),
    ]

    try:
        resultado = subprocess.run(
            comando,
            env=_entorno_pg(cfg["password"]),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            creationflags=_flags_subprocess(),
        )
    except subprocess.TimeoutExpired:
        return False, "El respaldo superó el tiempo máximo de espera (120 s)."
    except OSError as exc:
        return False, _limpiar_secreto(f"No se pudo ejecutar pg_dump: {exc}", cfg["password"])

    if resultado.returncode != 0:
        detalle = _limpiar_secreto(resultado.stderr or resultado.stdout, cfg["password"])
        return False, detalle or "pg_dump finalizó con un error al crear el respaldo."

    if not destino.is_file() or destino.stat().st_size == 0:
        return False, "pg_dump no generó un archivo de respaldo válido."

    return True, f"Respaldo guardado en {destino}."


def ejecutar_restauracion_pg(ruta_origen: str) -> tuple[bool, str]:
    """Restaura un respaldo (.backup) sobre la base configurada usando pg_restore."""
    origen = Path(ruta_origen)
    if not origen.is_file():
        return False, "El archivo de respaldo seleccionado no existe."

    exe = localizar_herramienta_pg("pg_restore")
    if exe is None:
        return (
            False,
            "No se encontró pg_restore en la instalación de PostgreSQL ni en el PATH del sistema.",
        )

    cfg = obtener_configuracion_bd()
    comando = [
        str(exe),
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-privileges",
        "-h",
        cfg["host"],
        "-p",
        cfg["port"],
        "-U",
        cfg["user"],
        "-d",
        cfg["dbname"],
        str(origen),
    ]

    try:
        resultado = subprocess.run(
            comando,
            env=_entorno_pg(cfg["password"]),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            creationflags=_flags_subprocess(),
        )
    except subprocess.TimeoutExpired:
        return False, "La restauración superó el tiempo máximo de espera (180 s)."
    except OSError as exc:
        return False, _limpiar_secreto(f"No se pudo ejecutar pg_restore: {exc}", cfg["password"])

    if resultado.returncode != 0:
        detalle = _limpiar_secreto(resultado.stderr or resultado.stdout, cfg["password"])
        return False, detalle or "pg_restore finalizó con un error durante la restauración."

    return True, f"Base de datos restaurada correctamente desde {origen.name}."
