"""Pantalla 5: Datos escolares (estudiantes, docentes y secciones con matrícula)."""

import qtawesome as qta
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import GRADOS_DISPONIBLES, TURNOS_DISPONIBLES, Usuario
from datos.repositorio_base import RepositorioEscolarBase
from ui.componentes.campo_cedula import CampoCedula
from ui.componentes.dialogo_base import DialogoBase
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class _DialogoEstudiante(DialogoBase):
    """Diálogo para registrar o editar un estudiante ficticio."""

    def __init__(
        self,
        repositorio: RepositorioEscolarBase,
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar estudiante" if es_edicion else "Nuevo estudiante",
            subtitulo="Usa cédula (V-...) o cédula escolar (CE-...) con datos ficticios.",
            texto_guardar="Guardar" if es_edicion else "Registrar estudiante",
            parent=parent,
        )
        self._repositorio = repositorio
        self._registro = registro

        self._input_nombre = QLineEdit(self)
        self._input_nombre.setPlaceholderText("Nombre completo del estudiante")

        self._input_documento = CampoCedula(
            permitir_escolar=True,
            placeholder_numero="11928374651",
            parent=self,
        )

        self._input_fecha = QDateEdit(self)
        self._input_fecha.setCalendarPopup(True)
        self._input_fecha.setDisplayFormat("yyyy-MM-dd")
        self._input_fecha.setDate(QDate(2016, 1, 15))

        self._check_activo = QCheckBox("Estudiante activo en el plantel", self)
        self._check_activo.setChecked(True)

        for etiqueta, widget in (
            ("Nombre completo", self._input_nombre),
            ("Cédula o cédula escolar", self._input_documento),
            ("Fecha de nacimiento", self._input_fecha),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        self.cuerpo.addWidget(self._check_activo)

        if registro is not None:
            self._input_nombre.setText(str(registro["nombre"]))
            self._input_documento.establecer_valor(str(registro["documento"]))
            fecha = QDate.fromString(str(registro["fecha_nacimiento"]), "yyyy-MM-dd")
            if fecha.isValid():
                self._input_fecha.setDate(fecha)
            self._check_activo.setChecked(bool(registro["activo"]))

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        fecha_str = self._input_fecha.date().toString("yyyy-MM-dd")
        if self._registro is None:
            est, error = self._repositorio.crear_estudiante(
                nombre=self._input_nombre.text(),
                documento=self._input_documento.text(),
                fecha_nacimiento=fecha_str,
                activo=self._check_activo.isChecked(),
            )
        else:
            est, error = self._repositorio.editar_estudiante(
                id_estudiante=int(self._registro["id_estudiante"]),
                nombre=self._input_nombre.text(),
                documento=self._input_documento.text(),
                fecha_nacimiento=fecha_str,
                activo=self._check_activo.isChecked(),
            )
        if error is not None or est is None:
            self.mostrar_error(error or "No se pudo guardar el estudiante.")
            return
        self.accept()


class _DialogoDocente(DialogoBase):
    """Diálogo para registrar o editar un docente ficticio."""

    def __init__(
        self,
        repositorio: RepositorioEscolarBase,
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar docente" if es_edicion else "Nuevo docente",
            subtitulo="Registra o actualiza los datos personales del docente.",
            texto_guardar="Guardar" if es_edicion else "Registrar docente",
            parent=parent,
        )
        self._repositorio = repositorio
        self._registro = registro

        self._input_nombre = QLineEdit(self)
        self._input_nombre.setPlaceholderText("Nombre y apellido")

        self._input_cedula = CampoCedula(parent=self)

        self._input_correo = QLineEdit(self)
        self._input_correo.setPlaceholderText("docente@luisacaceres.edu.ve")

        self._input_especialidad = QLineEdit(self)
        self._input_especialidad.setPlaceholderText("Ej. Educación Primaria - 4.º grado")

        self._check_activo = QCheckBox("Docente activo", self)
        self._check_activo.setChecked(True)

        for etiqueta, widget in (
            ("Nombre completo", self._input_nombre),
            ("Cédula de identidad", self._input_cedula),
            ("Correo electrónico", self._input_correo),
            ("Especialidad", self._input_especialidad),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if es_edicion:
            self.cuerpo.addWidget(self._check_activo)
            assert registro is not None
            self._input_nombre.setText(str(registro["nombre"]))
            self._input_cedula.establecer_valor(str(registro["cedula"]))
            self._input_correo.setText(str(registro["correo"]))
            self._input_especialidad.setText(str(registro["especialidad"]))
            self._check_activo.setChecked(bool(registro["activo"]))

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._registro is None:
            doc, error = self._repositorio.crear_docente(
                nombre=self._input_nombre.text(),
                cedula=self._input_cedula.text(),
                correo=self._input_correo.text(),
                especialidad=self._input_especialidad.text(),
            )
        else:
            doc, error = self._repositorio.editar_docente(
                id_docente=int(self._registro["id_docente"]),
                nombre=self._input_nombre.text(),
                cedula=self._input_cedula.text(),
                correo=self._input_correo.text(),
                especialidad=self._input_especialidad.text(),
                activo=self._check_activo.isChecked(),
            )
        if error is not None or doc is None:
            self.mostrar_error(error or "No se pudo guardar el docente.")
            return
        self.accept()


class _DialogoSeccion(DialogoBase):
    """Diálogo para crear o editar una sección escolar."""

    def __init__(
        self,
        repositorio: RepositorioEscolarBase,
        docentes: list[dict[str, object]],
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar sección" if es_edicion else "Nueva sección",
            subtitulo="Asigna grado configurable, turno y docente responsable.",
            texto_guardar="Guardar" if es_edicion else "Crear sección",
            parent=parent,
        )
        self._repositorio = repositorio
        self._registro = registro

        self._input_nombre = QLineEdit(self)
        self._input_nombre.setPlaceholderText("Ej. Sección 4-B")

        self._combo_grado = QComboBox(self)
        self._combo_grado.addItems(GRADOS_DISPONIBLES)

        self._combo_turno = QComboBox(self)
        self._combo_turno.addItems(TURNOS_DISPONIBLES)

        self._combo_docente = QComboBox(self)
        for doc in docentes:
            if doc.get("activo", True):
                self._combo_docente.addItem(
                    f"{doc['nombre']} ({doc['cedula']})",
                    int(doc["id_docente"]),
                )

        for etiqueta, widget in (
            ("Nombre de la sección", self._input_nombre),
            ("Grado", self._combo_grado),
            ("Turno", self._combo_turno),
            ("Docente responsable", self._combo_docente),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if registro is not None:
            self._input_nombre.setText(str(registro["nombre"]))
            idx_g = self._combo_grado.findText(str(registro["grado"]))
            if idx_g >= 0:
                self._combo_grado.setCurrentIndex(idx_g)
            idx_t = self._combo_turno.findText(str(registro["turno"]))
            if idx_t >= 0:
                self._combo_turno.setCurrentIndex(idx_t)
            idx_d = self._combo_docente.findData(int(registro["id_docente"]))
            if idx_d >= 0:
                self._combo_docente.setCurrentIndex(idx_d)

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._combo_docente.count() == 0:
            self.mostrar_error("Debe existir al menos un docente activo.")
            return
        id_docente = int(self._combo_docente.currentData())
        if self._registro is None:
            sec, error = self._repositorio.crear_seccion(
                nombre=self._input_nombre.text(),
                grado=self._combo_grado.currentText(),
                turno=self._combo_turno.currentText(),
                id_docente=id_docente,
            )
        else:
            sec, error = self._repositorio.editar_seccion(
                id_seccion=int(self._registro["id_seccion"]),
                nombre=self._input_nombre.text(),
                grado=self._combo_grado.currentText(),
                turno=self._combo_turno.currentText(),
                id_docente=id_docente,
            )
        if error is not None or sec is None:
            self.mostrar_error(error or "No se pudo guardar la sección.")
            return
        self.accept()


class _DialogoMatricula(DialogoBase):
    """Diálogo para matricular un estudiante activo en una sección."""

    def __init__(
        self,
        repositorio: RepositorioEscolarBase,
        id_seccion: int,
        nombre_seccion: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            titulo=f"Matricular en {nombre_seccion}",
            subtitulo="Selecciona un estudiante activo para inscribirlo en esta sección.",
            texto_guardar="Matricular",
            parent=parent,
        )
        self._repositorio = repositorio
        self._id_seccion = id_seccion

        self._combo_estudiante = QComboBox(self)
        disponibles = repositorio.listar_estudiantes_disponibles_seccion(id_seccion)
        for est in disponibles:
            self._combo_estudiante.addItem(f"{est.nombre} ({est.documento})", est.id_estudiante)

        self._input_fecha = QDateEdit(self)
        self._input_fecha.setCalendarPopup(True)
        self._input_fecha.setDisplayFormat("yyyy-MM-dd")
        self._input_fecha.setDate(QDate.currentDate())

        lbl_est = QLabel("Estudiante disponible", self)
        lbl_est.setObjectName("etiquetaCampo")
        lbl_fecha = QLabel("Fecha de ingreso", self)
        lbl_fecha.setObjectName("etiquetaCampo")

        self.cuerpo.addWidget(lbl_est)
        self.cuerpo.addWidget(self._combo_estudiante)
        self.cuerpo.addWidget(lbl_fecha)
        self.cuerpo.addWidget(self._input_fecha)

        if self._combo_estudiante.count() == 0:
            self.mostrar_error("Todos los estudiantes activos ya están matriculados en esta sección.")

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._combo_estudiante.count() == 0:
            self.mostrar_error("No hay estudiantes disponibles para matricular.")
            return
        ok, error = self._repositorio.matricular_estudiante(
            id_estudiante=int(self._combo_estudiante.currentData()),
            id_seccion=self._id_seccion,
            fecha_ingreso=self._input_fecha.date().toString("yyyy-MM-dd"),
        )
        if not ok:
            self.mostrar_error(error or "No fue posible matricular al estudiante.")
            return
        self.accept()


class DatosEscolaresVista(QWidget):
    """Módulo con pestañas de Estudiantes, Docentes y Secciones con matrícula."""

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioEscolarBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio
        self._puede_editar = usuario.permisos.editar_datos_escolares
        self._seccion_actual: dict[str, object] | None = None

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(12)

        if not self._puede_editar:
            banner = QFrame(self)
            banner.setObjectName("bannerEstado")
            banner.setProperty("estado", "info")
            layout_banner = QHBoxLayout(banner)
            layout_banner.setContentsMargins(12, 8, 12, 8)
            layout_banner.setSpacing(8)
            icono = QLabel(banner)
            icono.setPixmap(qta.icon("fa5s.info-circle", color="#0F766E").pixmap(16, 16))
            texto = QLabel(
                "Modo consulta: como docente visualizas únicamente tus secciones y estudiantes matriculados.",
                banner,
            )
            texto.setObjectName("textoBanner")
            texto.setProperty("estado", "info")
            texto.setWordWrap(True)
            layout_banner.addWidget(icono)
            layout_banner.addWidget(texto, 1)
            raiz.addWidget(banner)

        self._tabs = QTabWidget(self)
        self._tabs.setObjectName("tabsEscolares")

        self._construir_tab_estudiantes()
        self._construir_tab_docentes()
        self._construir_tab_secciones()

        raiz.addWidget(self._tabs, 1)

    def _construir_tab_estudiantes(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        barra = QHBoxLayout()
        lbl = QLabel("Registro de estudiantes (1.º a 6.º grado)", tab)
        lbl.setObjectName("tituloSeccion")
        barra.addWidget(lbl, 1)

        if self._puede_editar:
            btn_nuevo = QPushButton("  Nuevo estudiante", tab)
            btn_nuevo.setProperty("tipo", "primario")
            btn_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_nuevo.setIcon(qta.icon("fa5s.user-plus", color="#FFFFFF"))
            btn_nuevo.clicked.connect(self._crear_estudiante)

            btn_editar = QPushButton("  Editar seleccionado", tab)
            btn_editar.setProperty("tipo", "secundario")
            btn_editar.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_editar.setIcon(qta.icon("fa5s.edit", color="#14213D"))
            btn_editar.clicked.connect(self._editar_estudiante)

            barra.addWidget(btn_nuevo)
            barra.addWidget(btn_editar)

        self._tabla_estudiantes = TablaBase(
            columnas=[
                ("documento", "Documento"),
                ("nombre", "Nombre completo"),
                ("fecha_nacimiento", "Fecha nac."),
                ("secciones", "Sección"),
                ("estado", "Estado"),
            ],
            columnas_estado={"estado"},
            columnas_iniciales={"nombre"},
            placeholder_busqueda="Buscar estudiante por nombre, cédula o sección...",
            mensaje_vacio="No hay estudiantes que coincidan con la búsqueda.",
            parent=tab,
        )
        self._tabla_estudiantes.agregar_filtro_combo(
            "estado",
            "Todos los estados",
            ("Activo", "Inactivo"),
        )
        if self._puede_editar:
            self._tabla_estudiantes.fila_doble_clic.connect(lambda _r: self._editar_estudiante())

        layout.addLayout(barra)
        layout.addWidget(self._tabla_estudiantes, 1)
        self._tabs.addTab(tab, qta.icon("fa5s.user-graduate", color="#14213D"), "Estudiantes")

    def _construir_tab_docentes(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        barra = QHBoxLayout()
        lbl = QLabel("Personal docente del plantel", tab)
        lbl.setObjectName("tituloSeccion")
        barra.addWidget(lbl, 1)

        if self._puede_editar:
            btn_nuevo = QPushButton("  Nuevo docente", tab)
            btn_nuevo.setProperty("tipo", "primario")
            btn_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_nuevo.setIcon(qta.icon("fa5s.user-plus", color="#FFFFFF"))
            btn_nuevo.clicked.connect(self._crear_docente)

            btn_editar = QPushButton("  Editar seleccionado", tab)
            btn_editar.setProperty("tipo", "secundario")
            btn_editar.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_editar.setIcon(qta.icon("fa5s.edit", color="#14213D"))
            btn_editar.clicked.connect(self._editar_docente)

            barra.addWidget(btn_nuevo)
            barra.addWidget(btn_editar)

        self._tabla_docentes = TablaBase(
            columnas=[
                ("cedula", "Cédula"),
                ("nombre", "Docente"),
                ("correo", "Correo"),
                ("especialidad", "Especialidad"),
                ("secciones_asignadas", "Secciones"),
                ("estado", "Estado"),
            ],
            columnas_estado={"estado"},
            columnas_iniciales={"nombre"},
            placeholder_busqueda="Buscar docente por nombre, cédula o especialidad...",
            mensaje_vacio="No hay docentes que coincidan con la búsqueda.",
            parent=tab,
        )
        self._tabla_docentes.agregar_filtro_combo(
            "estado",
            "Todos los estados",
            ("Activo", "Suspendido"),
        )
        if self._puede_editar:
            self._tabla_docentes.fila_doble_clic.connect(lambda _r: self._editar_docente())

        layout.addLayout(barra)
        layout.addWidget(self._tabla_docentes, 1)
        self._tabs.addTab(tab, qta.icon("fa5s.chalkboard-teacher", color="#14213D"), "Docentes")

    def _construir_tab_secciones(self) -> None:
        tab = QWidget(self._tabs)
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        # Panel izquierdo: Secciones
        panel_sec = QFrame(tab)
        panel_sec.setObjectName("tarjetaContenido")
        layout_sec = QVBoxLayout(panel_sec)
        layout_sec.setContentsMargins(14, 14, 14, 14)
        layout_sec.setSpacing(10)

        barra_sec = QHBoxLayout()
        lbl_sec = QLabel("Secciones", panel_sec)
        lbl_sec.setObjectName("tituloSeccion")
        barra_sec.addWidget(lbl_sec, 1)

        if self._puede_editar:
            btn_nueva_sec = QPushButton("  Nueva", panel_sec)
            btn_nueva_sec.setProperty("tipo", "primario")
            btn_nueva_sec.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_nueva_sec.setIcon(qta.icon("fa5s.plus", color="#FFFFFF"))
            btn_nueva_sec.clicked.connect(self._crear_seccion)

            btn_editar_sec = QPushButton("  Editar", panel_sec)
            btn_editar_sec.setProperty("tipo", "secundario")
            btn_editar_sec.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_editar_sec.setIcon(qta.icon("fa5s.edit", color="#14213D"))
            btn_editar_sec.clicked.connect(self._editar_seccion)

            barra_sec.addWidget(btn_nueva_sec)
            barra_sec.addWidget(btn_editar_sec)

        self._tabla_secciones = TablaBase(
            columnas=[
                ("nombre", "Sección"),
                ("grado", "Grado"),
                ("turno", "Turno"),
                ("docente", "Docente"),
                ("matriculados", "Inscritos"),
            ],
            placeholder_busqueda="Buscar sección o docente...",
            mensaje_vacio="No hay secciones que coincidan con el filtro.",
            parent=panel_sec,
        )
        self._tabla_secciones.agregar_filtro_combo("grado", "Todos los grados", GRADOS_DISPONIBLES)
        self._tabla_secciones.agregar_filtro_combo("turno", "Todos los turnos", TURNOS_DISPONIBLES)
        self._tabla_secciones.fila_seleccionada.connect(self._al_seleccionar_seccion)

        layout_sec.addLayout(barra_sec)
        layout_sec.addWidget(self._tabla_secciones, 1)

        # Panel derecho: Matrícula de la sección seleccionada
        panel_mat = QFrame(tab)
        panel_mat.setObjectName("tarjetaContenido")
        layout_mat = QVBoxLayout(panel_mat)
        layout_mat.setContentsMargins(14, 14, 14, 14)
        layout_mat.setSpacing(10)

        barra_mat = QHBoxLayout()
        self._lbl_titulo_matricula = QLabel("Matrícula (selecciona una sección)", panel_mat)
        self._lbl_titulo_matricula.setObjectName("tituloSeccion")
        barra_mat.addWidget(self._lbl_titulo_matricula, 1)

        if self._puede_editar:
            btn_matricular = QPushButton("  Matricular", panel_mat)
            btn_matricular.setProperty("tipo", "primario")
            btn_matricular.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_matricular.setIcon(qta.icon("fa5s.user-check", color="#FFFFFF"))
            btn_matricular.clicked.connect(self._matricular_en_seccion)

            btn_retirar = QPushButton("  Retirar", panel_mat)
            btn_retirar.setProperty("tipo", "peligro")
            btn_retirar.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_retirar.setIcon(qta.icon("fa5s.user-minus", color="#B91C1C"))
            btn_retirar.clicked.connect(self._retirar_de_seccion)

            barra_mat.addWidget(btn_matricular)
            barra_mat.addWidget(btn_retirar)

        self._tabla_matricula = TablaBase(
            columnas=[
                ("documento", "Documento"),
                ("nombre", "Estudiante"),
                ("fecha_ingreso", "Ingreso"),
                ("estado", "Estado"),
            ],
            columnas_estado={"estado"},
            placeholder_busqueda="Buscar en matrícula...",
            mensaje_vacio="Selecciona una sección para ver su matrícula.",
            parent=panel_mat,
        )

        layout_mat.addLayout(barra_mat)
        layout_mat.addWidget(self._tabla_matricula, 1)

        layout.addWidget(panel_sec, 6)
        layout.addWidget(panel_mat, 5)
        self._tabs.addTab(
            tab,
            qta.icon("fa5s.layer-group", color="#14213D"),
            "Secciones y matrícula",
        )

    def refrescar(self) -> None:
        """Recarga estudiantes, docentes, secciones y la matrícula activa."""
        estudiantes = self._repositorio.listar_estudiantes(self._usuario)
        error_bd = getattr(self._repositorio, "ultimo_error", None)
        docentes = self._repositorio.listar_docentes(self._usuario)
        error_bd = error_bd or getattr(self._repositorio, "ultimo_error", None)
        secciones = self._repositorio.listar_secciones(self._usuario)
        error_bd = error_bd or getattr(self._repositorio, "ultimo_error", None)

        self._tabla_estudiantes.establecer_registros(estudiantes)
        self._tabla_docentes.establecer_registros(docentes)
        self._tabla_secciones.establecer_registros(secciones)

        if error_bd and self.isVisible():
            mostrar_toast(self.window(), error_bd, nivel="error")

        if secciones:
            id_actual = (
                int(self._seccion_actual["id_seccion"])
                if self._seccion_actual is not None
                else int(secciones[0]["id_seccion"])
            )
            encontrada = next(
                (s for s in secciones if int(s["id_seccion"]) == id_actual),
                secciones[0],
            )
            self._al_seleccionar_seccion(encontrada)
        else:
            self._al_seleccionar_seccion(None)

    def _al_seleccionar_seccion(self, registro: dict[str, object] | None) -> None:
        self._seccion_actual = registro
        if registro is None:
            self._lbl_titulo_matricula.setText("Matrícula (sin sección seleccionada)")
            self._tabla_matricula.establecer_registros([])
            return
        id_sec = int(registro["id_seccion"])
        self._lbl_titulo_matricula.setText(f"Matrícula — {registro['nombre']}")
        self._tabla_matricula.establecer_registros(
            self._repositorio.listar_matricula_seccion(id_sec)
        )

    def _crear_estudiante(self) -> None:
        dialogo = _DialogoEstudiante(self._repositorio, parent=self)
        if dialogo.exec() == _DialogoEstudiante.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Estudiante registrado correctamente.", nivel="info")

    def _editar_estudiante(self) -> None:
        reg = self._tabla_estudiantes.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona un estudiante para editar.", nivel="alerta")
            return
        dialogo = _DialogoEstudiante(self._repositorio, registro=reg, parent=self)
        if dialogo.exec() == _DialogoEstudiante.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Estudiante actualizado.", nivel="info")

    def _crear_docente(self) -> None:
        dialogo = _DialogoDocente(self._repositorio, parent=self)
        if dialogo.exec() == _DialogoDocente.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Docente registrado correctamente.", nivel="info")

    def _editar_docente(self) -> None:
        reg = self._tabla_docentes.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona un docente para editar.", nivel="alerta")
            return
        dialogo = _DialogoDocente(self._repositorio, registro=reg, parent=self)
        if dialogo.exec() == _DialogoDocente.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Datos del docente actualizados.", nivel="info")

    def _crear_seccion(self) -> None:
        docentes = self._repositorio.listar_docentes(self._usuario)
        dialogo = _DialogoSeccion(self._repositorio, docentes=docentes, parent=self)
        if dialogo.exec() == _DialogoSeccion.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Sección creada correctamente.", nivel="info")

    def _editar_seccion(self) -> None:
        reg = self._tabla_secciones.registro_seleccionado() or self._seccion_actual
        if reg is None:
            mostrar_toast(self.window(), "Selecciona una sección para editar.", nivel="alerta")
            return
        docentes = self._repositorio.listar_docentes(self._usuario)
        dialogo = _DialogoSeccion(
            self._repositorio,
            docentes=docentes,
            registro=reg,
            parent=self,
        )
        if dialogo.exec() == _DialogoSeccion.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Sección actualizada.", nivel="info")

    def _matricular_en_seccion(self) -> None:
        if self._seccion_actual is None:
            mostrar_toast(self.window(), "Selecciona una sección primero.", nivel="alerta")
            return
        dialogo = _DialogoMatricula(
            self._repositorio,
            id_seccion=int(self._seccion_actual["id_seccion"]),
            nombre_seccion=str(self._seccion_actual["nombre"]),
            parent=self,
        )
        if dialogo.exec() == _DialogoMatricula.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Estudiante matriculado en la sección.", nivel="info")

    def _retirar_de_seccion(self) -> None:
        reg = self._tabla_matricula.registro_seleccionado()
        if reg is None:
            mostrar_toast(
                self.window(),
                "Selecciona un estudiante matriculado para retirar.",
                nivel="alerta",
            )
            return
        ok, error = self._repositorio.retirar_matricula(
            int(reg["id_estudiante"]),
            int(reg["id_seccion"]),
        )
        if not ok:
            mostrar_toast(self.window(), error or "No fue posible retirar.", nivel="error")
            return
        self.refrescar()
        mostrar_toast(self.window(), "Matrícula marcada como Retirada.", nivel="info")
