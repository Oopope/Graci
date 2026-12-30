"""Pantalla 2: Ventana principal rediseñada (marco oscuro + superficie blanca redondeada)."""

import qtawesome as qta
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import MODULOS_ORDENADOS, NOMBRE_INSTITUCION, NOMBRE_SISTEMA, Usuario
from datos.repositorio_base import (
    RepositorioAsistenciaBase,
    RepositorioComunicacionBase,
    RepositorioEscolarBase,
    RepositorioIncidenciasBase,
    RepositorioPanelBase,
    RepositorioReportesBase,
    RepositorioUsuariosBase,
)
from datos.repositorios_memoria import (
    AlmacenMemoria,
    RepositorioAsistenciaMemoria,
    RepositorioComunicacionMemoria,
    RepositorioEscolarMemoria,
    RepositorioIncidenciasMemoria,
    RepositorioPanelMemoria,
    RepositorioReportesMemoria,
    RepositorioUsuariosMemoria,
)
from datos.repositorios_postgres import (
    RepositorioAsistenciaPostgres,
    RepositorioComunicacionPostgres,
    RepositorioEscolarPostgres,
    RepositorioIncidenciasPostgres,
    RepositorioPanelPostgres,
    RepositorioReportesPostgres,
    RepositorioUsuariosPostgres,
)
from datos.rutas import ruta_recurso
from ia.clasificador import ClasificadorIncidenciasModelo
from ui.animaciones import animar_transicion_vista
from ui.componentes.barra_lateral import BarraLateral
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase
from ui.vistas.asistencia_vista import AsistenciaVista
from ui.vistas.comunicacion_vista import ComunicacionVista
from ui.vistas.datos_escolares_vista import DatosEscolaresVista
from ui.vistas.incidencias_vista import IncidenciasVista
from ui.vistas.panel_vista import PanelVista
from ui.vistas.reportes_vista import ReportesVista
from ui.vistas.usuarios_vista import UsuariosVista


class VentanaPrincipal(QMainWindow):
    """Contenedor principal rediseñado, usable en 1366x768 y redimensionable."""

    cerrar_sesion_solicitado = pyqtSignal()

    def __init__(
        self,
        usuario: Usuario,
        almacen: AlmacenMemoria | None = None,
        repositorio_usuarios: RepositorioUsuariosBase | None = None,
        repositorio_escolar: RepositorioEscolarBase | None = None,
        repositorio_incidencias: RepositorioIncidenciasBase | None = None,
        repositorio_asistencia: RepositorioAsistenciaBase | None = None,
        repositorio_comunicacion: RepositorioComunicacionBase | None = None,
        repositorio_panel: RepositorioPanelBase | None = None,
        repositorio_reportes: RepositorioReportesBase | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._almacen = almacen or AlmacenMemoria()
        self._repo_usuarios = repositorio_usuarios or RepositorioUsuariosMemoria(self._almacen)
        self._repo_escolar = repositorio_escolar or RepositorioEscolarMemoria(self._almacen)
        self._repo_incidencias = repositorio_incidencias or RepositorioIncidenciasMemoria(
            self._almacen
        )
        self._repo_asistencia = repositorio_asistencia or RepositorioAsistenciaMemoria(
            self._almacen
        )
        self._repo_comunicacion = repositorio_comunicacion or RepositorioComunicacionMemoria(
            self._almacen
        )
        self._repo_panel = repositorio_panel or RepositorioPanelMemoria(
            self._almacen,
            repo_incidencias=self._repo_incidencias,
        )
        self._repo_reportes = repositorio_reportes or RepositorioReportesMemoria(
            self._almacen,
            repo_incidencias=self._repo_incidencias,
            repo_escolar=self._repo_escolar,
        )
        self._modulos_en_bd: set[str] = set()
        if isinstance(self._repo_panel, RepositorioPanelPostgres):
            self._modulos_en_bd.add("panel")
        if isinstance(self._repo_usuarios, RepositorioUsuariosPostgres):
            self._modulos_en_bd.add("usuarios")
        if isinstance(self._repo_escolar, RepositorioEscolarPostgres):
            self._modulos_en_bd.add("datos_escolares")
        if isinstance(self._repo_asistencia, RepositorioAsistenciaPostgres):
            self._modulos_en_bd.add("asistencia")
        if isinstance(self._repo_comunicacion, RepositorioComunicacionPostgres):
            self._modulos_en_bd.add("comunicacion")
        if isinstance(self._repo_incidencias, RepositorioIncidenciasPostgres):
            self._modulos_en_bd.add("incidencias")
        if isinstance(self._repo_reportes, RepositorioReportesPostgres):
            self._modulos_en_bd.add("reportes")
        self._indices_modulo: dict[str, int] = {}
        self._vistas_modulo: dict[str, QWidget] = {}
        self._titulos_modulo: dict[str, str] = {
            clave: titulo for clave, titulo, _ in MODULOS_ORDENADOS
        }

        self.setObjectName("fondoApp")
        self.setWindowTitle(f"{NOMBRE_SISTEMA} — {NOMBRE_INSTITUCION}")
        icono_path = ruta_recurso("assets", "graci.ico")
        if icono_path.exists():
            self.setWindowIcon(QIcon(str(icono_path)))
        self.setMinimumSize(1080, 680)
        self.resize(1366, 768)

        self._construir_ui()
        self._cargar_paginas()
        self.navegar_a("panel")

    def _construir_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("fondoApp")
        self.setCentralWidget(central)

        margen_externo = QHBoxLayout(central)
        margen_externo.setContentsMargins(12, 10, 12, 10)

        marco = QFrame(central)
        marco.setObjectName("marcoVentana")
        layout_marco = QHBoxLayout(marco)
        layout_marco.setContentsMargins(0, 0, 0, 0)
        layout_marco.setSpacing(0)

        self._barra_lateral = BarraLateral(self._usuario.permisos.modulos_visibles, marco)
        self._barra_lateral.modulo_seleccionado.connect(self.navegar_a)
        self._barra_lateral.cerrar_sesion_solicitado.connect(self.cerrar_sesion_solicitado.emit)
        layout_marco.addWidget(self._barra_lateral)

        # Área blanca con esquinas redondeadas
        superficie = QFrame(marco)
        superficie.setObjectName("superficieBlanca")
        layout_sup_blanca = QVBoxLayout(superficie)
        layout_sup_blanca.setContentsMargins(0, 0, 0, 0)
        layout_sup_blanca.setSpacing(0)

        # Barra superior limpia dentro del área blanca
        barra_superior = QFrame(superficie)
        barra_superior.setObjectName("barraSuperior")
        barra_superior.setFixedHeight(68)
        layout_sup = QHBoxLayout(barra_superior)
        layout_sup.setContentsMargins(22, 10, 22, 10)
        layout_sup.setSpacing(10)

        col_titulo = QVBoxLayout()
        col_titulo.setSpacing(1)
        self._lbl_titulo_pagina = QLabel("Panel", barra_superior)
        self._lbl_titulo_pagina.setObjectName("tituloPagina")
        lbl_inst = QLabel(NOMBRE_INSTITUCION, barra_superior)
        lbl_inst.setObjectName("subtituloPagina")
        col_titulo.addWidget(self._lbl_titulo_pagina)
        col_titulo.addWidget(lbl_inst)

        # Buscador rápido funcional (oculta/enfoca desde el botón lupa)
        self._input_busqueda_rapida = QLineEdit(barra_superior)
        self._input_busqueda_rapida.setObjectName("buscadorPildora")
        self._input_busqueda_rapida.setPlaceholderText("Buscar en la vista actual...")
        self._input_busqueda_rapida.setClearButtonEnabled(True)
        self._input_busqueda_rapida.setMaximumWidth(230)
        self._input_busqueda_rapida.setVisible(False)
        self._input_busqueda_rapida.textChanged.connect(self._filtrar_vista_actual)

        self._boton_buscar = QToolButton(barra_superior)
        self._boton_buscar.setObjectName("botonCircularSuperior")
        self._boton_buscar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_buscar.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._boton_buscar.setToolTip("Buscar en la pantalla actual")
        self._boton_buscar.setIcon(qta.icon("fa5s.search", color="#103058"))
        self._boton_buscar.setIconSize(QSize(15, 15))
        self._boton_buscar.clicked.connect(self._alternar_busqueda_rapida)

        # Botón funcional de resumen de pendientes / actividad institucional
        self._boton_resumen = QToolButton(barra_superior)
        self._boton_resumen.setObjectName("botonCircularSuperior")
        self._boton_resumen.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_resumen.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._boton_resumen.setToolTip("Ver pendientes del plantel")
        self._boton_resumen.setIcon(qta.icon("fa5s.bell", color="#103058"))
        self._boton_resumen.setIconSize(QSize(15, 15))
        self._boton_resumen.clicked.connect(self._mostrar_resumen_pendientes)

        self._insignia_origen = QLabel("Datos en memoria", barra_superior)
        self._insignia_origen.setObjectName("insigniaDemo")
        self._insignia_origen.setProperty("origen", "memoria")

        # Píldora de usuario con iniciales (sin foto) + menú de sesión
        pildora_usuario = QFrame(barra_superior)
        pildora_usuario.setObjectName("pildoraUsuario")
        layout_usr = QHBoxLayout(pildora_usuario)
        layout_usr.setContentsMargins(6, 4, 10, 4)
        layout_usr.setSpacing(8)

        lbl_avatar = QLabel(self._usuario.iniciales, pildora_usuario)
        lbl_avatar.setObjectName("avatarIniciales")
        lbl_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        col_usr = QVBoxLayout()
        col_usr.setSpacing(0)
        lbl_nombre = QLabel(self._usuario.nombre, pildora_usuario)
        lbl_nombre.setObjectName("nombreUsuarioSuperior")
        lbl_rol = QLabel(self._usuario.rol, pildora_usuario)
        lbl_rol.setObjectName("rolUsuarioSuperior")
        col_usr.addWidget(lbl_nombre)
        col_usr.addWidget(lbl_rol)

        btn_salir = QToolButton(pildora_usuario)
        btn_salir.setObjectName("botonOjoPassword")
        btn_salir.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_salir.setToolTip("Cerrar sesión")
        btn_salir.setIcon(qta.icon("fa5s.sign-out-alt", color="#103058"))
        btn_salir.clicked.connect(self.cerrar_sesion_solicitado.emit)

        layout_usr.addWidget(lbl_avatar)
        layout_usr.addLayout(col_usr)
        layout_usr.addWidget(btn_salir)

        layout_sup.addLayout(col_titulo)
        layout_sup.addStretch(1)
        layout_sup.addWidget(self._input_busqueda_rapida)
        layout_sup.addWidget(self._boton_buscar)
        layout_sup.addWidget(self._boton_resumen)
        layout_sup.addWidget(self._insignia_origen)
        layout_sup.addWidget(pildora_usuario)

        self._stack = QStackedWidget(superficie)

        layout_sup_blanca.addWidget(barra_superior)
        layout_sup_blanca.addWidget(self._stack, 1)

        layout_marco.addWidget(superficie, 1)
        margen_externo.addWidget(marco)

    def _cargar_paginas(self) -> None:
        permisos = self._usuario.permisos
        repo_panel = self._repo_panel
        repo_usuarios = self._repo_usuarios
        repo_escolar = self._repo_escolar
        repo_asistencia = self._repo_asistencia
        repo_comunicacion = self._repo_comunicacion
        repo_incidencias = self._repo_incidencias
        repo_reportes = self._repo_reportes
        clasificador = ClasificadorIncidenciasModelo()

        for clave, _titulo, _icono in MODULOS_ORDENADOS:
            if clave not in permisos.modulos_visibles:
                continue

            pagina: QWidget
            if clave == "panel":
                panel = PanelVista(self._usuario, repo_panel, parent=self._stack)
                panel.solicitar_navegacion.connect(self._navegar_desde_panel)
                panel.solicitar_incidencia.connect(self._abrir_incidencia_desde_panel)
                pagina = panel
            elif clave == "usuarios":
                pagina = UsuariosVista(self._usuario, repo_usuarios, parent=self._stack)
            elif clave == "datos_escolares":
                pagina = DatosEscolaresVista(self._usuario, repo_escolar, parent=self._stack)
            elif clave == "asistencia":
                pagina = AsistenciaVista(self._usuario, repo_asistencia, parent=self._stack)
            elif clave == "comunicacion":
                pagina = ComunicacionVista(self._usuario, repo_comunicacion, parent=self._stack)
            elif clave == "incidencias":
                pagina = IncidenciasVista(
                    self._usuario,
                    repo_incidencias,
                    clasificador=clasificador,
                    parent=self._stack,
                )
            elif clave == "reportes":
                pagina = ReportesVista(self._usuario, repo_reportes, parent=self._stack)
            else:
                continue

            indice = self._stack.addWidget(pagina)
            self._indices_modulo[clave] = indice
            self._vistas_modulo[clave] = pagina

    def _navegar_desde_panel(self, clave: str) -> None:
        self.navegar_a(clave)
        if clave == "comunicacion":
            vista = self._vistas_modulo.get("comunicacion")
            if isinstance(vista, ComunicacionVista):
                vista.ir_a_whatsapp()

    def _abrir_incidencia_desde_panel(self, id_incidencia: int) -> None:
        self.navegar_a("incidencias")
        vista = self._vistas_modulo.get("incidencias")
        if isinstance(vista, IncidenciasVista):
            vista.seleccionar_incidencia(id_incidencia)

    def _alternar_busqueda_rapida(self) -> None:
        visible = not self._input_busqueda_rapida.isVisible()
        self._input_busqueda_rapida.setVisible(visible)
        if visible:
            self._input_busqueda_rapida.setFocus()
        else:
            self._input_busqueda_rapida.clear()

    def _filtrar_vista_actual(self, texto: str) -> None:
        actual = self._stack.currentWidget()
        if actual is None:
            return
        if isinstance(actual, PanelVista):
            actual.aplicar_busqueda_rapida(texto)
            return
        tablas = actual.findChildren(TablaBase)
        if tablas:
            tablas[0].aplicar_busqueda_externa(texto)

    def _mostrar_resumen_pendientes(self) -> None:
        menu = QMenu(self)
        pendientes_registro = sum(
            1 for u in self._repo_usuarios.listar_usuarios() if u.estado_cuenta == "Pendiente"
        )
        inc_pendientes = sum(
            1
            for i in self._repo_incidencias.listar_incidencias()
            if i.get("estado_seguimiento") in ("Abierta", "En revisión")
        )
        avisos_pub = sum(
            1
            for a in self._repo_comunicacion.listar_avisos()
            if a.get("estado_compartir") == "Publicado"
        )

        if "usuarios" in self._indices_modulo:
            acc_reg = QAction(
                qta.icon("fa5s.user-clock", color="#B45309"),
                f"Solicitudes de registro pendientes: {pendientes_registro}",
                menu,
            )
            acc_reg.triggered.connect(lambda: self.navegar_a("usuarios"))
            menu.addAction(acc_reg)

        acc_inc = QAction(
            qta.icon("fa5s.tools", color="#B91C1C"),
            f"Incidencias por atender: {inc_pendientes}",
            menu,
        )
        acc_inc.triggered.connect(lambda: self.navegar_a("incidencias"))
        menu.addAction(acc_inc)

        acc_av = QAction(
            qta.icon("fa5s.bullhorn", color="#0E7888"),
            f"Avisos publicados para copiar: {avisos_pub}",
            menu,
        )
        acc_av.triggered.connect(lambda: self._navegar_desde_panel("comunicacion"))
        menu.addAction(acc_av)

        pos = self._boton_resumen.mapToGlobal(self._boton_resumen.rect().bottomLeft())
        menu.exec(pos)

    def _alternar_menu(self) -> None:
        self._barra_lateral.alternar_plegado()

    def navegar_a(self, clave: str) -> None:
        """Cambia la pantalla activa verificando permisos del usuario."""
        if clave not in self._indices_modulo:
            mostrar_toast(
                self,
                "No tienes permisos para acceder a este módulo.",
                nivel="alerta",
            )
            return
        vista = self._vistas_modulo.get(clave)
        refrescar = getattr(vista, "refrescar", None)
        if callable(refrescar):
            refrescar()
        self._barra_lateral.seleccionar_modulo(clave)
        self._lbl_titulo_pagina.setText(self._titulos_modulo[clave])
        self._insignia_origen.setVisible(clave not in self._modulos_en_bd)
        animar_transicion_vista(self._stack, self._indices_modulo[clave])

    def obtener_vista(self, clave: str) -> QWidget | None:
        """Devuelve la instancia de vista asociada a un módulo."""
        return self._vistas_modulo.get(clave)

    @property
    def modulos_visibles(self) -> tuple[str, ...]:
        """Devuelve las claves de módulos habilitados en el menú."""
        return tuple(self._indices_modulo.keys())

    @property
    def barra_lateral(self) -> BarraLateral:
        """Expone la barra lateral para pruebas de interfaz."""
        return self._barra_lateral
