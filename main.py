"""Punto de entrada principal de la aplicación de escritorio GRACI."""

import sys

from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QApplication

from datos.bd import asegurar_env_plantilla
from datos.modelos import NOMBRE_SISTEMA, Usuario
from datos.repositorios_memoria import AlmacenMemoria
from datos.repositorios_postgres import (
    RepositorioAsistenciaPostgres,
    RepositorioAutenticacionPostgres,
    RepositorioComunicacionPostgres,
    RepositorioEscolarPostgres,
    RepositorioIncidenciasPostgres,
    RepositorioPanelPostgres,
    RepositorioReportesPostgres,
    RepositorioUsuariosPostgres,
)
from datos.rutas import ruta_recurso
from ui.vistas.login_vista import LoginVista
from ui.vistas.ventana_principal import VentanaPrincipal


def cargar_tema(app: QApplication) -> None:
    """Carga la hoja de estilos única desde desarrollo o desde el paquete .exe."""
    ruta_tema = ruta_recurso("ui", "tema.qss")
    if ruta_tema.exists():
        app.setStyleSheet(ruta_tema.read_text(encoding="utf-8"))


class ControladorAplicacion:
    """Coordina el ciclo entre inicio de sesión (PostgreSQL) y ventana principal."""

    def __init__(self, app: QApplication) -> None:
        self._app = app
        asegurar_env_plantilla()
        self._almacen = AlmacenMemoria()
        self._repo_auth = RepositorioAutenticacionPostgres()
        self._repo_usuarios = RepositorioUsuariosPostgres()
        self._repo_escolar = RepositorioEscolarPostgres()
        self._repo_incidencias = RepositorioIncidenciasPostgres()
        self._repo_asistencia = RepositorioAsistenciaPostgres()
        self._repo_comunicacion = RepositorioComunicacionPostgres()
        self._repo_panel = RepositorioPanelPostgres(self._repo_incidencias)
        self._repo_reportes = RepositorioReportesPostgres()
        self._login = LoginVista(self._repo_auth)
        self._principal: VentanaPrincipal | None = None

        self._login.sesion_iniciada.connect(self._abrir_ventana_principal)

    def iniciar(self) -> None:
        """Muestra la pantalla de inicio de sesión."""
        self._login.show()

    def _abrir_ventana_principal(self, usuario: Usuario) -> None:
        self._principal = VentanaPrincipal(
            usuario,
            almacen=self._almacen,
            repositorio_usuarios=self._repo_usuarios,
            repositorio_escolar=self._repo_escolar,
            repositorio_incidencias=self._repo_incidencias,
            repositorio_asistencia=self._repo_asistencia,
            repositorio_comunicacion=self._repo_comunicacion,
            repositorio_panel=self._repo_panel,
            repositorio_reportes=self._repo_reportes,
        )
        self._principal.cerrar_sesion_solicitado.connect(self._volver_a_login)
        self._login.hide()
        self._principal.show()

    def _volver_a_login(self) -> None:
        if self._principal is not None:
            self._principal.close()
            self._principal.deleteLater()
            self._principal = None
        self._login.limpiar_formulario()
        self._login.show()


def main() -> int:
    """Inicializa Qt, aplica el tema, el icono oficial y arranca el ciclo de eventos."""
    app = QApplication(sys.argv)
    app.setApplicationName(NOMBRE_SISTEMA)
    app.setOrganizationName("ColegioLuisaCaceres")
    app.setFont(QFont("Segoe UI", 10))
    icono_path = ruta_recurso("assets", "graci.ico")
    if icono_path.exists():
        app.setWindowIcon(QIcon(str(icono_path)))
    cargar_tema(app)

    controlador = ControladorAplicacion(app)
    controlador.iniciar()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
