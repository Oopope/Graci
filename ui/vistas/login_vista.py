"""Pantalla 1: Acceso institucional (Inicio de sesión, Registro y Recuperación offline)."""

import qtawesome as qta
from PyQt6.QtCore import QEvent, QObject, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import NOMBRE_INSTITUCION, NOMBRE_SISTEMA, UBICACION_INSTITUCION, Usuario
from datos.repositorio_base import RepositorioAutenticacionBase
from datos.rutas import ruta_recurso
from ui.animaciones import animar_aparicion_widget
from ui.componentes.campo_cedula import CampoCedula
from ui.componentes.dialogo_base import DialogoBase


class _DialogoCambioClaveObligatorio(DialogoBase):
    """Exige definir una nueva contraseña tras ingresar con una clave temporal."""

    def __init__(
        self,
        repositorio: RepositorioAutenticacionBase,
        usuario: Usuario,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            titulo="Cambio obligatorio de contraseña",
            subtitulo=(
                f"Ingresaste con una contraseña temporal, {usuario.nombre}. "
                "Define tu nueva contraseña definitiva (mín. 8 caracteres, letras y números)."
            ),
            texto_guardar="Actualizar y entrar",
            parent=parent,
        )
        self._repositorio = repositorio
        self._usuario = usuario

        self._input_nueva = QLineEdit(self)
        self._input_nueva.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_nueva.setPlaceholderText("Nueva contraseña")

        self._input_confirmar = QLineEdit(self)
        self._input_confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_confirmar.setPlaceholderText("Confirmar nueva contraseña")

        lbl1 = QLabel("Nueva contraseña", self)
        lbl1.setObjectName("etiquetaCampo")
        lbl2 = QLabel("Confirmar contraseña", self)
        lbl2.setObjectName("etiquetaCampo")

        self.cuerpo.addWidget(lbl1)
        self.cuerpo.addWidget(self._input_nueva)
        self.cuerpo.addWidget(lbl2)
        self.cuerpo.addWidget(self._input_confirmar)

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        ok, error = self._repositorio.cambiar_clave_obligatoria(
            self._usuario.id_usuario,
            self._input_nueva.text(),
            self._input_confirmar.text(),
        )
        if not ok:
            self.mostrar_error(error or "No fue posible actualizar la contraseña.")
            return
        self.accept()


class _DialogoCodigoInicial(DialogoBase):
    """Muestra una sola vez el código de recuperación del primer Coordinador."""

    def __init__(self, correo: str, codigo: str, parent: QWidget | None = None) -> None:
        super().__init__(
            titulo="Primer Coordinador creado",
            subtitulo=(
                f"Cuenta activa para {correo}. Guarda este código de recuperación "
                "de un solo uso; solo se muestra ahora porque se almacena cifrado con bcrypt."
            ),
            texto_guardar="Ir a iniciar sesión",
            parent=parent,
        )
        self._codigo = codigo
        self._btn_cancelar.setVisible(False)

        campo = QLineEdit(self)
        campo.setReadOnly(True)
        campo.setText(codigo)

        btn_copiar = QPushButton("  Copiar código", self)
        btn_copiar.setProperty("tipo", "secundario")
        btn_copiar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copiar.setIcon(qta.icon("fa5s.copy", color="#103058"))
        btn_copiar.clicked.connect(self._copiar)

        self.cuerpo.addWidget(campo)
        self.cuerpo.addWidget(btn_copiar)

    def _copiar(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._codigo)


class LoginVista(QWidget):
    """Acceso institucional con inicio de sesión, solicitud de registro y recuperación offline."""

    sesion_iniciada = pyqtSignal(object)

    def __init__(
        self,
        repositorio_auth: RepositorioAutenticacionBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._repositorio = repositorio_auth
        self._clave_visible = False

        self.setObjectName("fondoApp")
        self.setWindowTitle(f"{NOMBRE_SISTEMA} — {NOMBRE_INSTITUCION}")
        icono_path = ruta_recurso("assets", "graci.ico")
        if icono_path.exists():
            self.setWindowIcon(QIcon(str(icono_path)))
        self.setMinimumSize(980, 660)
        self.resize(1160, 720)

        self._construir_ui()
        self._configurar_orden_tabulacion()
        self._verificar_estado_inicial()

    def _construir_ui(self) -> None:
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(32, 24, 32, 24)
        raiz.addStretch(1)

        tarjeta = QFrame(self)
        tarjeta.setObjectName("tarjetaLogin")
        tarjeta.setMinimumWidth(900)
        tarjeta.setMaximumWidth(1000)

        layout_tarjeta = QHBoxLayout(tarjeta)
        layout_tarjeta.setContentsMargins(0, 0, 0, 0)
        layout_tarjeta.setSpacing(0)

        # Panel izquierdo institucional con logo oficial transparente
        panel_izq = QFrame(tarjeta)
        panel_izq.setObjectName("panelInstitucional")
        panel_izq.setMinimumWidth(330)
        panel_izq.setMaximumWidth(360)

        layout_izq = QVBoxLayout(panel_izq)
        layout_izq.setContentsMargins(28, 30, 28, 28)
        layout_izq.setSpacing(14)

        caja_logo = QFrame(panel_izq)
        caja_logo.setObjectName("cajaLogoLogin")
        layout_logo = QVBoxLayout(caja_logo)
        layout_logo.setContentsMargins(16, 14, 16, 14)

        lbl_logo = QLabel(caja_logo)
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ruta_logo = ruta_recurso("assets", "logo_transparente.png")
        if ruta_logo.exists():
            pixmap = QPixmap(str(ruta_logo)).scaled(
                190,
                160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            lbl_logo.setPixmap(pixmap)
        else:
            lbl_logo.setPixmap(qta.icon("fa5s.school", color="#103058").pixmap(64, 64))
        layout_logo.addWidget(lbl_logo)

        titulo_inst = QLabel(NOMBRE_INSTITUCION, panel_izq)
        titulo_inst.setObjectName("tituloInstitucionalClaro")
        titulo_inst.setWordWrap(True)

        desc_inst = QLabel(
            f"Gestión de asistencia, comunicación e incidencias de infraestructura.\n"
            f"{UBICACION_INSTITUCION}.",
            panel_izq,
        )
        desc_inst.setObjectName("subtituloInstitucionalClaro")
        desc_inst.setWordWrap(True)

        insignia = QLabel(
            "Acceso local sin internet. Las solicitudes nuevas quedan pendientes de aprobación por Coordinación.",
            panel_izq,
        )
        insignia.setObjectName("insigniaFaseClaro")
        insignia.setWordWrap(True)

        layout_izq.addWidget(caja_logo)
        layout_izq.addWidget(titulo_inst)
        layout_izq.addWidget(desc_inst)
        layout_izq.addStretch(1)
        layout_izq.addWidget(insignia)

        # Panel derecho con pestañas: Iniciar sesión / Registro / Recuperación
        panel_der = QWidget(tarjeta)
        layout_der = QVBoxLayout(panel_der)
        layout_der.setContentsMargins(28, 22, 28, 22)
        layout_der.setSpacing(10)

        self._banner_estado = QFrame(panel_der)
        self._banner_estado.setObjectName("bannerEstado")
        self._banner_estado.setProperty("estado", "error")
        self._banner_estado.setVisible(False)
        layout_banner = QHBoxLayout(self._banner_estado)
        layout_banner.setContentsMargins(12, 8, 12, 8)
        layout_banner.setSpacing(8)
        self._icono_banner = QLabel(self._banner_estado)
        self._texto_banner = QLabel("", self._banner_estado)
        self._texto_banner.setObjectName("textoBanner")
        self._texto_banner.setProperty("estado", "error")
        self._texto_banner.setWordWrap(True)
        self._btn_reintentar_bd = QPushButton("Reintentar", self._banner_estado)
        self._btn_reintentar_bd.setProperty("tipo", "secundario")
        self._btn_reintentar_bd.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reintentar_bd.setVisible(False)
        self._btn_reintentar_bd.clicked.connect(self._verificar_estado_inicial)
        layout_banner.addWidget(self._icono_banner)
        layout_banner.addWidget(self._texto_banner, 1)
        layout_banner.addWidget(self._btn_reintentar_bd)

        self._stack_acceso = QStackedWidget(panel_der)
        self._tabs = QTabWidget(self._stack_acceso)
        self._tabs.setObjectName("tabsAcceso")
        self._tabs.currentChanged.connect(lambda _idx: self._ocultar_banner())

        self._construir_tab_login()
        self._construir_tab_registro()
        self._construir_tab_recuperacion()

        self._stack_acceso.addWidget(self._tabs)
        self._stack_acceso.addWidget(self._construir_primer_coordinador())

        layout_der.addWidget(self._banner_estado)
        layout_der.addWidget(self._stack_acceso, 1)

        layout_tarjeta.addWidget(panel_izq)
        layout_tarjeta.addWidget(panel_der, 1)

        columna = QVBoxLayout()
        columna.addStretch(1)
        columna.addWidget(tarjeta)
        columna.addStretch(1)
        raiz.addLayout(columna)
        raiz.addStretch(1)

    def _construir_tab_login(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        titulo = QLabel("Iniciar sesión", tab)
        titulo.setObjectName("tituloLogin")
        subtitulo = QLabel(
            "Ingresa con tu correo institucional y contraseña (o clave temporal).",
            tab,
        )
        subtitulo.setObjectName("subtituloLogin")
        subtitulo.setWordWrap(True)

        lbl_correo = QLabel("Correo electrónico", tab)
        lbl_correo.setObjectName("etiquetaCampo")
        self._input_correo = QLineEdit(tab)
        self._input_correo.setPlaceholderText("ejemplo@luisacaceres.edu.ve")
        self._input_correo.setClearButtonEnabled(True)
        self._input_correo.returnPressed.connect(self._enfocar_o_enviar)

        lbl_clave = QLabel("Contraseña", tab)
        lbl_clave.setObjectName("etiquetaCampo")

        self._contenedor_clave = QFrame(tab)
        self._contenedor_clave.setObjectName("contenedorPassword")
        self._contenedor_clave.setProperty("foco", "false")
        layout_clave = QHBoxLayout(self._contenedor_clave)
        layout_clave.setContentsMargins(0, 0, 0, 0)
        layout_clave.setSpacing(0)

        self._input_clave = QLineEdit(self._contenedor_clave)
        self._input_clave.setObjectName("campoPasswordSinBorde")
        self._input_clave.setPlaceholderText("Ingrese su contraseña")
        self._input_clave.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_clave.returnPressed.connect(self._intentar_ingresar)
        self._input_clave.installEventFilter(self)

        self._boton_ojo = QToolButton(self._contenedor_clave)
        self._boton_ojo.setObjectName("botonOjoPassword")
        self._boton_ojo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_ojo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._boton_ojo.setToolTip("Mostrar u ocultar contraseña")
        self._boton_ojo.setIcon(qta.icon("fa5s.eye", color="#64748B"))
        self._boton_ojo.setIconSize(QSize(16, 16))
        self._boton_ojo.clicked.connect(self._alternar_visibilidad_clave)

        layout_clave.addWidget(self._input_clave, 1)
        layout_clave.addWidget(self._boton_ojo)

        self._boton_ingresar = QPushButton("  Ingresar al sistema", tab)
        self._boton_ingresar.setProperty("tipo", "primario")
        self._boton_ingresar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_ingresar.setIcon(qta.icon("fa5s.sign-in-alt", color="#FFFFFF"))
        self._boton_ingresar.clicked.connect(self._intentar_ingresar)

        layout.addWidget(titulo)
        layout.addWidget(subtitulo)
        layout.addWidget(lbl_correo)
        layout.addWidget(self._input_correo)
        layout.addWidget(lbl_clave)
        layout.addWidget(self._contenedor_clave)
        layout.addSpacing(6)
        layout.addWidget(self._boton_ingresar)
        layout.addStretch(1)

        self._tabs.addTab(tab, qta.icon("fa5s.sign-in-alt", color="#103058"), "Iniciar sesión")

    def _construir_primer_coordinador(self) -> QWidget:
        panel = QFrame(self._stack_acceso)
        panel.setObjectName("tarjetaContenido")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(8)

        titulo = QLabel("Configuración inicial — Primer Coordinador", panel)
        titulo.setObjectName("tituloLogin")
        subtitulo = QLabel(
            "No hay usuarios registrados en la base de datos. Crea el primer Coordinador para administrar el sistema.",
            panel,
        )
        subtitulo.setObjectName("subtituloLogin")
        subtitulo.setWordWrap(True)

        self._init_nombre = QLineEdit(panel)
        self._init_nombre.setPlaceholderText("Nombre y apellido")

        fila_ced_cor = QHBoxLayout()
        fila_ced_cor.setSpacing(10)

        col_ced = QVBoxLayout()
        col_ced.setSpacing(4)
        lbl_init_ced = QLabel("Cédula de identidad", panel)
        lbl_init_ced.setObjectName("etiquetaCampo")
        self._init_cedula = CampoCedula(parent=panel)
        col_ced.addWidget(lbl_init_ced)
        col_ced.addWidget(self._init_cedula)

        col_cor = QVBoxLayout()
        col_cor.setSpacing(4)
        lbl_init_cor = QLabel("Correo electrónico", panel)
        lbl_init_cor.setObjectName("etiquetaCampo")
        self._init_correo = QLineEdit(panel)
        self._init_correo.setPlaceholderText("coordinador@luisacaceres.edu.ve")
        col_cor.addWidget(lbl_init_cor)
        col_cor.addWidget(self._init_correo)

        fila_ced_cor.addLayout(col_ced, 1)
        fila_ced_cor.addLayout(col_cor, 1)

        self._init_especialidad = QLineEdit(panel)
        self._init_especialidad.setPlaceholderText("Cargo (Ej. Coordinación Académica)")

        fila_claves = QHBoxLayout()
        fila_claves.setSpacing(8)
        self._init_clave = QLineEdit(panel)
        self._init_clave.setEchoMode(QLineEdit.EchoMode.Password)
        self._init_clave.setPlaceholderText("Contraseña (mín. 8, letras y números)")
        self._init_confirmar = QLineEdit(panel)
        self._init_confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._init_confirmar.setPlaceholderText("Confirmar contraseña")
        fila_claves.addWidget(self._init_clave)
        fila_claves.addWidget(self._init_confirmar)

        btn_crear = QPushButton("  Crear primer Coordinador", panel)
        btn_crear.setProperty("tipo", "primario")
        btn_crear.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_crear.setIcon(qta.icon("fa5s.user-shield", color="#FFFFFF"))
        btn_crear.clicked.connect(self._crear_primer_coordinador)

        layout.addWidget(titulo)
        layout.addWidget(subtitulo)
        lbl_init_nom = QLabel("Nombre completo", panel)
        lbl_init_nom.setObjectName("etiquetaCampo")
        layout.addWidget(lbl_init_nom)
        layout.addWidget(self._init_nombre)
        layout.addLayout(fila_ced_cor)
        lbl_esp = QLabel("Cargo o especialidad", panel)
        lbl_esp.setObjectName("etiquetaCampo")
        lbl_clv = QLabel("Contraseña y confirmación", panel)
        lbl_clv.setObjectName("etiquetaCampo")
        layout.addWidget(lbl_esp)
        layout.addWidget(self._init_especialidad)
        layout.addWidget(lbl_clv)
        layout.addLayout(fila_claves)
        layout.addSpacing(4)
        layout.addWidget(btn_crear)
        layout.addStretch(1)
        return panel

    def _construir_tab_registro(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)

        titulo = QLabel("Solicitar registro", tab)
        titulo.setObjectName("tituloLogin")
        subtitulo = QLabel(
            "La cuenta quedará en estado Pendiente, sin acceso, hasta que el Coordinador la apruebe y le asigne rol.",
            tab,
        )
        subtitulo.setObjectName("subtituloLogin")
        subtitulo.setWordWrap(True)

        self._reg_nombre = QLineEdit(tab)
        self._reg_nombre.setPlaceholderText("Nombre y apellido")

        fila_ced_cor = QHBoxLayout()
        fila_ced_cor.setSpacing(10)

        col_reg_ced = QVBoxLayout()
        col_reg_ced.setSpacing(4)
        lbl_reg_ced = QLabel("Cédula de identidad", tab)
        lbl_reg_ced.setObjectName("etiquetaCampo")
        self._reg_cedula = CampoCedula(parent=tab)
        col_reg_ced.addWidget(lbl_reg_ced)
        col_reg_ced.addWidget(self._reg_cedula)

        col_reg_cor = QVBoxLayout()
        col_reg_cor.setSpacing(4)
        lbl_reg_cor = QLabel("Correo electrónico", tab)
        lbl_reg_cor.setObjectName("etiquetaCampo")
        self._reg_correo = QLineEdit(tab)
        self._reg_correo.setPlaceholderText("correo@luisacaceres.edu.ve")
        col_reg_cor.addWidget(lbl_reg_cor)
        col_reg_cor.addWidget(self._reg_correo)

        fila_ced_cor.addLayout(col_reg_ced, 1)
        fila_ced_cor.addLayout(col_reg_cor, 1)

        self._reg_especialidad = QLineEdit(tab)
        self._reg_especialidad.setPlaceholderText("Cargo o especialidad (Ej. Docente 3.º grado)")

        fila_claves = QHBoxLayout()
        fila_claves.setSpacing(8)
        self._reg_clave = QLineEdit(tab)
        self._reg_clave.setEchoMode(QLineEdit.EchoMode.Password)
        self._reg_clave.setPlaceholderText("Contraseña (mín. 8, letras y números)")
        self._reg_confirmar = QLineEdit(tab)
        self._reg_confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._reg_confirmar.setPlaceholderText("Confirmar contraseña")
        fila_claves.addWidget(self._reg_clave)
        fila_claves.addWidget(self._reg_confirmar)

        self._btn_registrar = QPushButton("  Enviar solicitud de registro", tab)
        self._btn_registrar.setProperty("tipo", "primario")
        self._btn_registrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_registrar.setIcon(qta.icon("fa5s.user-plus", color="#FFFFFF"))
        self._btn_registrar.clicked.connect(self._enviar_registro)

        layout.addWidget(titulo)
        layout.addWidget(subtitulo)

        lbl_nom = QLabel("Nombre completo", tab)
        lbl_nom.setObjectName("etiquetaCampo")
        lbl_esp = QLabel("Especialidad o cargo", tab)
        lbl_esp.setObjectName("etiquetaCampo")
        lbl_clv = QLabel("Contraseña y confirmación", tab)
        lbl_clv.setObjectName("etiquetaCampo")

        layout.addWidget(lbl_nom)
        layout.addWidget(self._reg_nombre)
        layout.addLayout(fila_ced_cor)
        layout.addWidget(lbl_esp)
        layout.addWidget(self._reg_especialidad)
        layout.addWidget(lbl_clv)
        layout.addLayout(fila_claves)
        layout.addSpacing(4)
        layout.addWidget(self._btn_registrar)
        layout.addStretch(1)

        self._tabs.addTab(tab, qta.icon("fa5s.user-clock", color="#103058"), "Registro")

    def _construir_tab_recuperacion(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        titulo = QLabel("Recuperación sin internet", tab)
        titulo.setObjectName("tituloLogin")

        tarjeta_personal = QFrame(tab)
        tarjeta_personal.setObjectName("tarjetaPrueba")
        lay_pers = QVBoxLayout(tarjeta_personal)
        lay_pers.setContentsMargins(14, 12, 14, 12)
        lay_pers.setSpacing(4)
        lbl_t_pers = QLabel("Docentes y personal administrativo", tarjeta_personal)
        lbl_t_pers.setObjectName("etiquetaCampo")
        lbl_d_pers = QLabel(
            "Solicita al Coordinador generar una contraseña temporal desde 'Usuarios y permisos'. "
            "Luego inicia sesión con esa clave temporal y el sistema te pedirá crear una contraseña nueva.",
            tarjeta_personal,
        )
        lbl_d_pers.setObjectName("textoSecundario")
        lbl_d_pers.setWordWrap(True)
        lay_pers.addWidget(lbl_t_pers)
        lay_pers.addWidget(lbl_d_pers)

        lbl_coord = QLabel("Coordinador — código de recuperación de un solo uso", tab)
        lbl_coord.setObjectName("etiquetaCampo")

        self._rec_correo = QLineEdit(tab)
        self._rec_correo.setPlaceholderText("Correo del Coordinador (ej. coordinador@luisacaceres.edu.ve)")

        self._rec_codigo = QLineEdit(tab)
        self._rec_codigo.setPlaceholderText("Código único (generado en Usuarios y permisos)")

        fila_rec_claves = QHBoxLayout()
        fila_rec_claves.setSpacing(8)
        self._rec_nueva = QLineEdit(tab)
        self._rec_nueva.setEchoMode(QLineEdit.EchoMode.Password)
        self._rec_nueva.setPlaceholderText("Nueva contraseña")
        self._rec_confirmar = QLineEdit(tab)
        self._rec_confirmar.setEchoMode(QLineEdit.EchoMode.Password)
        self._rec_confirmar.setPlaceholderText("Confirmar nueva contraseña")
        fila_rec_claves.addWidget(self._rec_nueva)
        fila_rec_claves.addWidget(self._rec_confirmar)

        self._btn_recuperar_coord = QPushButton("  Validar código y cambiar contraseña", tab)
        self._btn_recuperar_coord.setProperty("tipo", "marino")
        self._btn_recuperar_coord.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_recuperar_coord.setIcon(qta.icon("fa5s.key", color="#FFFFFF"))
        self._btn_recuperar_coord.clicked.connect(self._recuperar_coordinador)

        layout.addWidget(titulo)
        layout.addWidget(tarjeta_personal)
        layout.addWidget(lbl_coord)
        layout.addWidget(self._rec_correo)
        layout.addWidget(self._rec_codigo)
        layout.addLayout(fila_rec_claves)
        layout.addWidget(self._btn_recuperar_coord)
        layout.addStretch(1)

        self._tabs.addTab(tab, qta.icon("fa5s.key", color="#103058"), "Recuperación")

    def _configurar_orden_tabulacion(self) -> None:
        self.setTabOrder(self._input_correo, self._input_clave)
        self.setTabOrder(self._input_clave, self._boton_ojo)
        self.setTabOrder(self._boton_ojo, self._boton_ingresar)

    def eventFilter(self, objeto: QObject | None, evento: QEvent | None) -> bool:
        """Resalta el contenedor de contraseña cuando el campo interno recibe foco."""
        if objeto is self._input_clave and evento is not None:
            if evento.type() == QEvent.Type.FocusIn:
                self._actualizar_foco_clave("true")
            elif evento.type() == QEvent.Type.FocusOut:
                self._actualizar_foco_clave("false")
        return super().eventFilter(objeto, evento)

    def _actualizar_foco_clave(self, valor: str) -> None:
        self._contenedor_clave.setProperty("foco", valor)
        self._contenedor_clave.style().unpolish(self._contenedor_clave)
        self._contenedor_clave.style().polish(self._contenedor_clave)

    def _alternar_visibilidad_clave(self) -> None:
        self._clave_visible = not self._clave_visible
        modo = (
            QLineEdit.EchoMode.Normal
            if self._clave_visible
            else QLineEdit.EchoMode.Password
        )
        icono = "fa5s.eye-slash" if self._clave_visible else "fa5s.eye"
        self._input_clave.setEchoMode(modo)
        self._boton_ojo.setIcon(
            qta.icon(icono, color="#0E7888" if self._clave_visible else "#64748B")
        )

    def _enfocar_o_enviar(self) -> None:
        if not self._input_clave.text():
            self._input_clave.setFocus()
        else:
            self._intentar_ingresar()

    def _rellenar_correo(self, correo: str) -> None:
        self._ocultar_banner()
        self._input_correo.setText(correo)
        self._input_clave.clear()
        self._input_clave.setFocus()

    def _verificar_estado_inicial(self) -> None:
        hay, error = self._repositorio.hay_usuarios()
        if error is not None:
            self._stack_acceso.setCurrentIndex(0)
            self._mostrar_banner(error, estado="error", mostrar_reintento=True)
            return
        if not hay:
            self._stack_acceso.setCurrentIndex(1)
            self._mostrar_banner(
                "Base sin usuarios: registra el primer Coordinador para comenzar.",
                estado="info",
            )
            return
        self._stack_acceso.setCurrentIndex(0)
        self._ocultar_banner()

    def _crear_primer_coordinador(self) -> None:
        coord, codigo, error = self._repositorio.crear_primer_coordinador(
            cedula=self._init_cedula.text(),
            nombre=self._init_nombre.text(),
            correo=self._init_correo.text(),
            especialidad=self._init_especialidad.text(),
            clave=self._init_clave.text(),
            confirmar_clave=self._init_confirmar.text(),
        )
        if error is not None or coord is None or codigo is None:
            self._mostrar_banner(error or "No se pudo crear el primer Coordinador.", estado="error")
            return

        self._init_nombre.clear()
        self._init_cedula.clear()
        self._init_correo.clear()
        self._init_especialidad.clear()
        self._init_clave.clear()
        self._init_confirmar.clear()
        self._stack_acceso.setCurrentIndex(0)
        self._tabs.setCurrentIndex(0)
        self._input_correo.setText(coord.correo)
        self._input_clave.clear()
        self._mostrar_banner(
            f"Primer Coordinador '{coord.nombre}' creado. Inicia sesión con tu contraseña.",
            estado="info",
        )
        dialogo = _DialogoCodigoInicial(coord.correo, codigo, parent=self)
        dialogo.exec()
        self._input_clave.setFocus()

    def _mostrar_banner(
        self,
        mensaje: str,
        estado: str = "error",
        mostrar_reintento: bool = False,
    ) -> None:
        icono = {
            "error": ("fa5s.exclamation-circle", "#B91C1C"),
            "alerta": ("fa5s.exclamation-triangle", "#B45309"),
            "info": ("fa5s.check-circle", "#0E7888"),
        }.get(estado, ("fa5s.info-circle", "#103058"))
        self._icono_banner.setPixmap(qta.icon(icono[0], color=icono[1]).pixmap(16, 16))
        self._banner_estado.setProperty("estado", estado)
        self._texto_banner.setProperty("estado", estado)
        self._texto_banner.setText(mensaje)
        self._btn_reintentar_bd.setVisible(mostrar_reintento)
        for widget in (self._banner_estado, self._texto_banner):
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        self._banner_estado.setVisible(True)
        self._banner_estado.adjustSize()
        if self._banner_estado.parentWidget() and self._banner_estado.parentWidget().layout():
            self._banner_estado.parentWidget().layout().activate()
        animar_aparicion_widget(self._banner_estado, duracion_ms=160)

    def _ocultar_banner(self) -> None:
        self._btn_reintentar_bd.setVisible(False)
        self._banner_estado.setVisible(False)

    def _intentar_ingresar(self) -> None:
        usuario, error = self._repositorio.autenticar(
            self._input_correo.text(),
            self._input_clave.text(),
        )
        if error is not None or usuario is None:
            self._mostrar_banner(error or "No fue posible iniciar sesión.", estado="error")
            return

        if usuario.requiere_cambio_clave:
            dialogo = _DialogoCambioClaveObligatorio(
                self._repositorio,
                usuario,
                parent=self,
            )
            if dialogo.exec() != _DialogoCambioClaveObligatorio.DialogCode.Accepted:
                self._mostrar_banner(
                    "Debes cambiar la contraseña temporal antes de ingresar.",
                    estado="alerta",
                )
                return

        self._ocultar_banner()
        self.sesion_iniciada.emit(usuario)

    def _enviar_registro(self) -> None:
        usuario, error = self._repositorio.registrar_solicitud(
            cedula=self._reg_cedula.text(),
            nombre=self._reg_nombre.text(),
            correo=self._reg_correo.text(),
            especialidad=self._reg_especialidad.text(),
            clave=self._reg_clave.text(),
            confirmar_clave=self._reg_confirmar.text(),
        )
        if error is not None or usuario is None:
            self._mostrar_banner(error or "No fue posible enviar la solicitud.", estado="error")
            return

        self._reg_nombre.clear()
        self._reg_cedula.clear()
        self._reg_correo.clear()
        self._reg_especialidad.clear()
        self._reg_clave.clear()
        self._reg_confirmar.clear()
        self._mostrar_banner(
            f"Solicitud enviada para '{usuario.nombre}'. Estado: Pendiente hasta aprobación del Coordinador.",
            estado="info",
        )

    def _recuperar_coordinador(self) -> None:
        usuario, error = self._repositorio.recuperar_coordinador_con_codigo(
            correo=self._rec_correo.text(),
            codigo=self._rec_codigo.text(),
            nueva_clave=self._rec_nueva.text(),
            confirmar_clave=self._rec_confirmar.text(),
        )
        if error is not None or usuario is None:
            self._mostrar_banner(error or "No se pudo validar el código.", estado="error")
            return

        self._rec_codigo.clear()
        self._rec_nueva.clear()
        self._rec_confirmar.clear()
        self._tabs.setCurrentIndex(0)
        self._input_correo.setText(usuario.correo)
        self._input_clave.clear()
        self._input_clave.setFocus()
        self._mostrar_banner(
            "Contraseña de Coordinador actualizada. El código utilizado quedó invalidado; ya puedes iniciar sesión.",
            estado="info",
        )

    def limpiar_formulario(self) -> None:
        """Restablece los campos al cerrar sesión."""
        self._input_correo.clear()
        self._input_clave.clear()
        if self._clave_visible:
            self._alternar_visibilidad_clave()
        self._tabs.setCurrentIndex(0)
        self._verificar_estado_inicial()
        self._input_correo.setFocus()
