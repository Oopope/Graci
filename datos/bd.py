"""Configuración (.env en %LOCALAPPDATA%\\GRACI) y conexión PostgreSQL con psycopg."""

from datetime import datetime
import os
from pathlib import Path
import re

from dotenv import dotenv_values
import psycopg

from datos.rutas import ruta_datos_usuario

PLANTILLA_ENV = (
    "# Configuracion local de conexion PostgreSQL para GRACI\n"
    "DB_HOST=localhost\n"
    "DB_PORT=5432\n"
    "DB_NAME=graci_app\n"
    "DB_USER=postgres\n"
    "DB_PASSWORD=\n"
)

_PATRON_CLAVE_LOG = re.compile(r"(password|pgpassword)\s*=\s*\S+", re.IGNORECASE)


def ruta_archivo_env() -> Path:
    """Devuelve la ruta de %LOCALAPPDATA%\\GRACI\\.env."""
    return ruta_datos_usuario(".env")


def ruta_log_bd() -> Path:
    """Devuelve la ruta del archivo de registro de errores de PostgreSQL."""
    return ruta_datos_usuario("logs", "graci_bd.log")


def asegurar_env_plantilla() -> Path:
    """Crea la plantilla .env con contraseña vacía solo si aún no existe."""
    ruta = ruta_archivo_env()
    if not ruta.exists():
        ruta.write_text(PLANTILLA_ENV, encoding="utf-8")
    return ruta


def obtener_configuracion_bd() -> dict[str, str]:
    """Lee la configuración de PostgreSQL desde .env o variables de entorno."""
    ruta = asegurar_env_plantilla()
    valores = dotenv_values(ruta)
    return {
        "host": str(valores.get("DB_HOST") or os.getenv("DB_HOST") or "localhost"),
        "port": str(valores.get("DB_PORT") or os.getenv("DB_PORT") or "5432"),
        "dbname": str(
            os.getenv("GRACI_DB_NAME")
            or valores.get("DB_NAME")
            or os.getenv("DB_NAME")
            or "graci_app"
        ),
        "user": str(valores.get("DB_USER") or os.getenv("DB_USER") or "postgres"),
        "password": str(
            valores.get("DB_PASSWORD")
            if valores.get("DB_PASSWORD") is not None
            else os.getenv("DB_PASSWORD", "")
        ),
    }


def conectar_postgres() -> psycopg.Connection:
    """Abre una conexión PostgreSQL con tiempo de espera corto."""
    cfg = obtener_configuracion_bd()
    timeout = max(1, int(os.getenv("GRACI_DB_TIMEOUT", "4")))
    return psycopg.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
        connect_timeout=timeout,
    )


def _sanear_mensaje_log(texto: str) -> str:
    limpio = (texto or "").strip()
    try:
        clave = obtener_configuracion_bd().get("password", "")
    except Exception:
        clave = ""
    if clave:
        limpio = limpio.replace(clave, "***")
    limpio = _PATRON_CLAVE_LOG.sub(r"\1=***", limpio)
    return limpio


def _registrar_error_bd(exc: Exception) -> Path | None:
    """Guarda el detalle técnico de la excepción en %LOCALAPPDATA%\\GRACI\\logs sin contraseñas."""
    try:
        ruta = ruta_log_bd()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        sqlstate = getattr(exc, "sqlstate", None) or "-"
        detalle = _sanear_mensaje_log(str(exc))
        marca = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linea = f"[{marca}] {type(exc).__name__} (SQLSTATE={sqlstate}): {detalle}\n"
        with ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(linea)
        return ruta
    except OSError:
        return None


def mensaje_error_conexion(exc: Exception) -> str:
    """Clasifica errores de psycopg: conexión/autenticación vs errores SQL/datos."""
    ruta_env = ruta_archivo_env()
    ruta_log = _registrar_error_bd(exc) or ruta_log_bd()
    detalle = str(exc).lower()
    sqlstate = str(getattr(exc, "sqlstate", "") or "")

    if (
        "password" in detalle
        or "fe_sendauth" in detalle
        or "authentication" in detalle
        or sqlstate in ("28P01", "28000")
    ):
        return (
            f"No se pudo autenticar en PostgreSQL (graci_app). "
            f"Configura DB_PASSWORD en {ruta_env}."
        )
    if (
        "does not exist" in detalle
        or "no existe la base de datos" in detalle
        or sqlstate == "3D000"
    ):
        return (
            "La base de datos 'graci_app' no existe en PostgreSQL. "
            "Verifica el nombre en la configuración local."
        )
    if isinstance(exc, psycopg.OperationalError) or sqlstate.startswith(("08", "57")):
        return (
            "No hay conexión con PostgreSQL (graci_app). "
            f"Verifica que el servicio esté activo y revisa {ruta_env}."
        )

    if isinstance(exc, psycopg.errors.UniqueViolation) or sqlstate == "23505":
        return "Ya existe un registro con esos datos en la base de datos."
    if isinstance(exc, psycopg.errors.ForeignKeyViolation) or sqlstate == "23503":
        return (
            "No se puede completar la operación porque hace referencia a un registro "
            "inexistente o en uso."
        )
    if isinstance(exc, psycopg.errors.CheckViolation) or sqlstate == "23514":
        return (
            "Alguno de los valores ingresados no cumple con las reglas de validación "
            f"de la base de datos (detalle en {ruta_log})."
        )
    if isinstance(exc, psycopg.errors.NotNullViolation) or sqlstate == "23502":
        return "Falta completar un campo obligatorio requerido por la base de datos."
    if isinstance(exc, psycopg.errors.DataError) or sqlstate.startswith("22"):
        return "Uno de los datos ingresados tiene un formato o longitud no válida."
    if isinstance(exc, psycopg.errors.InsufficientPrivilege) or sqlstate == "42501":
        return "El usuario de PostgreSQL no tiene permisos suficientes para esta operación."

    return (
        "Ocurrió un error al guardar o consultar datos en PostgreSQL "
        f"(detalle en {ruta_log})."
    )
