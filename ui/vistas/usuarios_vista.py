"""Pantalla 4: Gestión de usuarios, aprobación de solicitudes y recuperación offline."""

import qtawesome as qta
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import ESTADOS_CUENTA, ROLES_SISTEMA, Usuario
from datos.repositorio_base import RepositorioUsuariosBase
from ui.componentes.campo_cedula import CampoCedula
from ui.componentes.dialogo_base import DialogoBase
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class _DialogoUsuario(DialogoBase):
    """Diálogo animado para crear o editar una cuenta de usuario."""

    def __init__(
        self,
        repositorio: RepositorioUsuariosBase,
        usuario_editar: Usuario | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = usuario_editar is not None
        super().__init__(
            titulo="Editar usuario" if es_edicion else "Nuevo usuario",
            subtitulo=(
                "Actualiza los datos y el rol asignado."
                if es_edicion
                else "Crea una cuenta activa; la contraseña se almacena cifrada con bcrypt."
            ),
            texto_guardar="Guardar cambios" if es_edicion else "Crear usuario",
            parent=parent,
        )
        self._repositorio = repositorio
        self._usuario_editar = usuario_editar
        self.usuario_resultado: Usuario | None = None

        self._input_nombre = QLineEdit(self)
        self._input_nombre.setPlaceholderText("Nombre y apellido")

        self._input_cedula = CampoCedula(parent=self)

        self._input_correo = QLineEdit(self)
        self._input_correo.setPlaceholderText("usuario@luisacaceres.edu.ve")

        self._combo_rol = QComboBox(self)
        self._combo_rol.addItems(ROLES_SISTEMA)

        self._input_especialidad = QLineEdit(self)
        self._input_especialidad.setPlaceholderText("Ej. Educación Primaria - 4.º grado")

        self._input_clave = QLineEdit(self)
        self._input_clave.setEchoMode(QLineEdit.EchoMode.Password)
        self._input_clave.setPlaceholderText("Mínimo 8 caracteres, letras y números")

        for etiqueta, widget in (
            ("Nombre completo", self._input_nombre),
            ("Cédula de identidad", self._input_cedula),
            ("Correo electrónico", self._input_correo),
            ("Rol del sistema", self._combo_rol),
            ("Especialidad / Cargo", self._input_especialidad),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if not es_edicion:
            lbl_clave = QLabel("Contraseña inicial", self)
            lbl_clave.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl_clave)
            self.cuerpo.addWidget(self._input_clave)

        if usuario_editar is not None:
            self._input_nombre.setText(usuario_editar.nombre)
            self._input_cedula.establecer_valor(usuario_editar.cedula)
            self._input_correo.setText(usuario_editar.correo)
            idx_rol = self._combo_rol.findText(usuario_editar.rol)
            if idx_rol >= 0:
                self._combo_rol.setCurrentIndex(idx_rol)
            self._input_especialidad.setText(usuario_editar.especialidad)

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        rol = self._combo_rol.currentText()
        if self._usuario_editar is None:
            usuario, error = self._repositorio.crear_usuario(
                cedula=self._input_cedula.text(),
                nombre=self._input_nombre.text(),
                correo=self._input_correo.text(),
                rol=rol,
                especialidad=self._input_especialidad.text(),
                clave_ficticia=self._input_clave.text(),
            )
        else:
            usuario, error = self._repositorio.editar_usuario(
                id_usuario=self._usuario_editar.id_usuario,
                cedula=self._input_cedula.text(),
                nombre=self._input_nombre.text(),
                correo=self._input_correo.text(),
                rol=rol,
                especialidad=self._input_especialidad.text(),
            )
        if error is not None or usuario is None:
            self.mostrar_error(error or "No fue posible guardar el usuario.")
            return
        self.usuario_resultado = usuario
        self.accept()


class _DialogoAprobarSolicitud(DialogoBase):
    """Permite al Coordinador aprobar una solicitud Pendiente y asignar su rol."""

    def __init__(
        self,
        repositorio: RepositorioUsuariosBase,
        usuario: Usuario,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            titulo=f"Aprobar solicitud de {usuario.nombre}",
            subtitulo=f"Correo: {usuario.correo} | Cédula: {usuario.cedula}",
            texto_guardar="Aprobar y activar",
            parent=parent,
        )
        self._repositorio = repositorio
        self._usuario = usuario
        self.usuario_aprobado: Usuario | None = None

        lbl_rol = QLabel("Selecciona el rol que tendrá esta cuenta:", self)
        lbl_rol.setObjectName("etiquetaCampo")
        self._combo_rol = QComboBox(self)
        self._combo_rol.addItems(("Docente", "Personal administrativo", "Coordinador"))

        self.cuerpo.addWidget(lbl_rol)
        self.cuerpo.addWidget(self._combo_rol)

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        usr, error = self._repositorio.aprobar_solicitud(
            self._usuario.id_usuario,
            self._combo_rol.currentText(),
        )
        if error is not None or usr is None:
            self.mostrar_error(error or "No se pudo aprobar la solicitud.")
            return
        self.usuario_aprobado = usr
        self.accept()


class _DialogoCredencialGenerada(DialogoBase):
    """Muestra una sola vez una contraseña temporal o código de recuperación con botón Copiar."""

    def __init__(
        self,
        titulo: str,
        subtitulo: str,
        valor_mostrar: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            titulo=titulo,
            subtitulo=subtitulo,
            texto_guardar="Listo",
            parent=parent,
        )
        self._valor = valor_mostrar
        self._btn_cancelar.setVisible(False)

        self._campo = QLineEdit(self)
        self._campo.setReadOnly(True)
        self._campo.setText(valor_mostrar)

        btn_copiar = QPushButton("  Copiar al portapapeles", self)
        btn_copiar.setProperty("tipo", "secundario")
        btn_copiar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copiar.setIcon(qta.icon("fa5s.copy", color="#103058"))
        btn_copiar.clicked.connect(self._copiar)

        self.cuerpo.addWidget(self._campo)
        self.cuerpo.addWidget(btn_copiar)

    def _copiar(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._valor)
        mostrar_toast(self.window(), "Copiado al portapapeles.", nivel="info")


class UsuariosVista(QWidget):
    """Administración de cuentas, aprobaciones y recuperación offline (solo Coordinador)."""

    def __init__(
        self,
        usuario_actual: Usuario,
        repositorio: RepositorioUsuariosBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario_actual = usuario_actual
        self._repositorio = repositorio
        self._usuarios_por_id: dict[int, Usuario] = {}

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(20, 16, 20, 18)
        raiz.setSpacing(12)

        tarjeta = QFrame(self)
        tarjeta.setObjectName("tarjetaContenido")
        layout = QVBoxLayout(tarjeta)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Barra principal
        barra = QHBoxLayout()
        barra.setSpacing(8)

        col_info = QVBoxLayout()
        col_info.setSpacing(2)
        titulo = QLabel("Gestión de usuarios, solicitudes y recuperación", tarjeta)
        titulo.setObjectName("tituloSeccion")
        subtitulo = QLabel(
            "Aprueba solicitudes pendientes, asigna roles, genera claves temporales o códigos de recuperación del Coordinador.",
            tarjeta,
        )
        subtitulo.setObjectName("textoSecundario")
        col_info.addWidget(titulo)
        col_info.addWidget(subtitulo)

        self._btn_nuevo = QPushButton("  Nuevo", tarjeta)
        self._btn_nuevo.setProperty("tipo", "primario")
        self._btn_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_nuevo.setIcon(qta.icon("fa5s.user-plus", color="#FFFFFF"))
        self._btn_nuevo.clicked.connect(self._crear_usuario)

        self._btn_aprobar = QPushButton("  Aprobar solicitud", tarjeta)
        self._btn_aprobar.setProperty("tipo", "primario")
        self._btn_aprobar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_aprobar.setIcon(qta.icon("fa5s.user-check", color="#FFFFFF"))
        self._btn_aprobar.clicked.connect(self._aprobar_seleccionado)

        self._btn_editar = QPushButton("  Editar", tarjeta)
        self._btn_editar.setProperty("tipo", "secundario")
        self._btn_editar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_editar.setIcon(qta.icon("fa5s.edit", color="#103058"))
        self._btn_editar.clicked.connect(self._editar_seleccionado)

        self._btn_clave_temp = QPushButton("  Clave temporal", tarjeta)
        self._btn_clave_temp.setProperty("tipo", "secundario")
        self._btn_clave_temp.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_clave_temp.setIcon(qta.icon("fa5s.key", color="#103058"))
        self._btn_clave_temp.clicked.connect(self._generar_clave_temporal)

        self._btn_suspender = QPushButton("  Suspender / Activar", tarjeta)
        self._btn_suspender.setProperty("tipo", "alerta")
        self._btn_suspender.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_suspender.setIcon(qta.icon("fa5s.user-lock", color="#B45309"))
        self._btn_suspender.clicked.connect(self._alternar_estado_seleccionado)

        self._btn_codigo_coord = QPushButton("  Código único Coordinador", tarjeta)
        self._btn_codigo_coord.setProperty("tipo", "marino")
        self._btn_codigo_coord.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_codigo_coord.setIcon(qta.icon("fa5s.shield-alt", color="#FFFFFF"))
        self._btn_codigo_coord.clicked.connect(self._generar_codigo_coordinador)

        barra.addLayout(col_info, 1)
        barra.addWidget(self._btn_nuevo)
        barra.addWidget(self._btn_aprobar)
        barra.addWidget(self._btn_editar)
        barra.addWidget(self._btn_clave_temp)
        barra.addWidget(self._btn_suspender)
        barra.addWidget(self._btn_codigo_coord)
        layout.addLayout(barra)

        # Banner de estado del código único de Coordinador
        self._banner_codigo = QFrame(tarjeta)
        self._banner_codigo.setObjectName("bannerEstado")
        self._banner_codigo.setProperty("estado", "info")
        lay_cod = QHBoxLayout(self._banner_codigo)
        lay_cod.setContentsMargins(12, 8, 12, 8)
        lay_cod.setSpacing(8)
        ico_cod = QLabel(self._banner_codigo)
        ico_cod.setPixmap(qta.icon("fa5s.info-circle", color="#0E7888").pixmap(15, 15))
        self._lbl_estado_codigo = QLabel("", self._banner_codigo)
        self._lbl_estado_codigo.setObjectName("textoBanner")
        self._lbl_estado_codigo.setProperty("estado", "info")
        self._lbl_estado_codigo.setWordWrap(True)
        lay_cod.addWidget(ico_cod)
        lay_cod.addWidget(self._lbl_estado_codigo, 1)
        layout.addWidget(self._banner_codigo)

        self._tabla = TablaBase(
            columnas=[
                ("cedula", "Cédula"),
                ("nombre", "Nombre completo"),
                ("correo", "Correo electrónico"),
                ("rol", "Rol"),
                ("especialidad", "Especialidad / Cargo"),
                ("estado", "Estado"),
            ],
            columnas_estado={"estado"},
            columnas_iniciales={"nombre"},
            placeholder_busqueda="Buscar por nombre, cédula o correo...",
            mensaje_vacio="No hay usuarios que coincidan con la búsqueda o filtros.",
            parent=tarjeta,
        )
        self._tabla.agregar_filtro_combo(
            "rol",
            "Todos los roles",
            (*ROLES_SISTEMA, "Sin asignar"),
        )
        self._tabla.agregar_filtro_combo("estado", "Todos los estados", ESTADOS_CUENTA)
        self._tabla.fila_doble_clic.connect(lambda _reg: self._editar_seleccionado())

        layout.addWidget(self._tabla, 1)
        raiz.addWidget(tarjeta, 1)

    def refrescar(self) -> None:
        """Recarga la lista de usuarios y estado del código único del Coordinador."""
        usuarios = self._repositorio.listar_usuarios()
        error_bd = getattr(self._repositorio, "ultimo_error", None)
        if error_bd:
            self._lbl_estado_codigo.setText(error_bd)
            if self.isVisible():
                mostrar_toast(self.window(), error_bd, nivel="error")
            self._usuarios_por_id = {}
            self._tabla.establecer_registros([])
            return

        self._usuarios_por_id = {u.id_usuario: u for u in usuarios}
        filas = [
            {
                "id_usuario": u.id_usuario,
                "cedula": u.cedula,
                "nombre": u.nombre,
                "correo": u.correo,
                "rol": u.rol,
                "especialidad": u.especialidad or "-",
                "estado": u.estado_cuenta,
            }
            for u in usuarios
        ]
        self._tabla.establecer_registros(filas)

        tiene_cod = self._repositorio.tiene_codigo_recuperacion_activo()
        if tiene_cod:
            self._lbl_estado_codigo.setText(
                "Recuperación offline del Coordinador: hay un código de un solo uso vigente "
                "(almacenado como hash bcrypt; usa 'Código único Coordinador' si necesitas generar otro)."
            )
        else:
            self._lbl_estado_codigo.setText(
                "Recuperación offline del Coordinador: aún no has generado un código de un solo uso. "
                "Pulsa 'Código único Coordinador' para crear y copiar uno antes de cerrar sesión."
            )

    def _usuario_seleccionado(self) -> Usuario | None:
        reg = self._tabla.registro_seleccionado()
        if reg is None:
            return None
        return self._usuarios_por_id.get(int(reg["id_usuario"]))

    def _crear_usuario(self) -> None:
        dialogo = _DialogoUsuario(self._repositorio, parent=self)
        if dialogo.exec() == _DialogoUsuario.DialogCode.Accepted and dialogo.usuario_resultado:
            self.refrescar()
            mostrar_toast(
                self.window(),
                f"Usuario '{dialogo.usuario_resultado.nombre}' creado correctamente.",
                nivel="info",
            )

    def _aprobar_seleccionado(self) -> None:
        usuario = self._usuario_seleccionado()
        if usuario is None:
            mostrar_toast(self.window(), "Selecciona una solicitud pendiente.", nivel="alerta")
            return
        if usuario.estado_cuenta != "Pendiente":
            mostrar_toast(
                self.window(),
                "Solo puedes aprobar cuentas en estado Pendiente.",
                nivel="alerta",
            )
            return
        dialogo = _DialogoAprobarSolicitud(self._repositorio, usuario, parent=self)
        if dialogo.exec() == _DialogoAprobarSolicitud.DialogCode.Accepted and dialogo.usuario_aprobado:
            self.refrescar()
            mostrar_toast(
                self.window(),
                f"Cuenta de '{dialogo.usuario_aprobado.nombre}' aprobada como {dialogo.usuario_aprobado.rol}.",
                nivel="info",
            )

    def _editar_seleccionado(self) -> None:
        usuario = self._usuario_seleccionado()
        if usuario is None:
            mostrar_toast(
                self.window(),
                "Selecciona un usuario de la tabla para editar.",
                nivel="alerta",
            )
            return
        dialogo = _DialogoUsuario(self._repositorio, usuario_editar=usuario, parent=self)
        if dialogo.exec() == _DialogoUsuario.DialogCode.Accepted and dialogo.usuario_resultado:
            self.refrescar()
            mostrar_toast(
                self.window(),
                f"Datos de '{dialogo.usuario_resultado.nombre}' actualizados.",
                nivel="info",
            )

    def _alternar_estado_seleccionado(self) -> None:
        usuario = self._usuario_seleccionado()
        if usuario is None:
            mostrar_toast(
                self.window(),
                "Selecciona un usuario para suspender o reactivar su cuenta.",
                nivel="alerta",
            )
            return
        actualizado, error = self._repositorio.cambiar_estado_usuario(
            usuario.id_usuario,
            self._usuario_actual.id_usuario,
        )
        if error is not None or actualizado is None:
            mostrar_toast(self.window(), error or "Operación no permitida.", nivel="error")
            return
        self.refrescar()
        nuevo_estado = "reactivada" if actualizado.activo else "suspendida"
        mostrar_toast(
            self.window(),
            f"Cuenta de '{actualizado.nombre}' {nuevo_estado}.",
            nivel="info",
        )

    def _generar_clave_temporal(self) -> None:
        usuario = self._usuario_seleccionado()
        if usuario is None:
            mostrar_toast(
                self.window(),
                "Selecciona un usuario activo para generarle una contraseña temporal.",
                nivel="alerta",
            )
            return
        clave_temp, error = self._repositorio.generar_clave_temporal(usuario.id_usuario)
        if error is not None or clave_temp is None:
            mostrar_toast(self.window(), error or "No se pudo generar la clave.", nivel="error")
            return
        dialogo = _DialogoCredencialGenerada(
            titulo="Contraseña temporal generada",
            subtitulo=(
                f"Entrega esta contraseña temporal a {usuario.nombre} ({usuario.correo}). "
                "Solo se muestra una vez y deberá cambiarla obligatoriamente al iniciar sesión."
            ),
            valor_mostrar=clave_temp,
            parent=self,
        )
        dialogo.exec()

    def _generar_codigo_coordinador(self) -> None:
        codigo, error = self._repositorio.generar_codigo_recuperacion_coordinador(
            self._usuario_actual.id_usuario
        )
        if error is not None or codigo is None:
            mostrar_toast(self.window(), error or "No se pudo generar el código.", nivel="error")
            return
        self.refrescar()
        dialogo = _DialogoCredencialGenerada(
            titulo="Código único de recuperación (Coordinador)",
            subtitulo=(
                "Guarda o copia este código. Es de un solo uso y solo se almacena su hash bcrypt. "
                "Úsalo en la pestaña 'Recuperación' del acceso si olvidas tu contraseña."
            ),
            valor_mostrar=codigo,
            parent=self,
        )
        dialogo.exec()
