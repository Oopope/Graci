"""Pantalla 7: Comunicación (horarios, actividades, avisos y texto WhatsApp)."""

import qtawesome as qta
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import (
    CANALES_AVISO,
    DIAS_SEMANA,
    ESTADOS_AVISO,
    NOMBRE_INSTITUCION,
    Seccion,
    Usuario,
)
from datos.repositorio_base import RepositorioComunicacionBase
from ui.componentes.dialogo_base import DialogoBase
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class _DialogoHorario(DialogoBase):
    """Diálogo para crear o editar un bloque de horario."""

    def __init__(
        self,
        repositorio: RepositorioComunicacionBase,
        secciones: list[Seccion],
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar bloque de horario" if es_edicion else "Nuevo bloque de horario",
            subtitulo="Define sección, día, franja horaria (24 h) y asignatura.",
            texto_guardar="Guardar" if es_edicion else "Registrar horario",
            parent=parent,
        )
        self._repositorio = repositorio
        self._registro = registro

        self._combo_seccion = QComboBox(self)
        for sec in secciones:
            self._combo_seccion.addItem(f"{sec.nombre} ({sec.grado})", sec.id_seccion)

        self._combo_dia = QComboBox(self)
        self._combo_dia.addItems(DIAS_SEMANA)

        self._input_inicio = QLineEdit(self)
        self._input_inicio.setPlaceholderText("Ej. 07:30")

        self._input_fin = QLineEdit(self)
        self._input_fin.setPlaceholderText("Ej. 09:00")

        self._input_asignatura = QLineEdit(self)
        self._input_asignatura.setPlaceholderText("Ej. Matemática")

        for etiqueta, widget in (
            ("Sección", self._combo_seccion),
            ("Día de la semana", self._combo_dia),
            ("Hora de inicio (HH:MM)", self._input_inicio),
            ("Hora de fin (HH:MM)", self._input_fin),
            ("Asignatura", self._input_asignatura),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if registro is not None:
            idx_s = self._combo_seccion.findData(int(registro["id_seccion"]))
            if idx_s >= 0:
                self._combo_seccion.setCurrentIndex(idx_s)
            idx_d = self._combo_dia.findText(str(registro["dia_semana"]))
            if idx_d >= 0:
                self._combo_dia.setCurrentIndex(idx_d)
            self._input_inicio.setText(str(registro["hora_inicio"]))
            self._input_fin.setText(str(registro["hora_fin"]))
            self._input_asignatura.setText(str(registro["asignatura"]))

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._combo_seccion.count() == 0:
            self.mostrar_error("No hay secciones disponibles.")
            return
        id_seccion = int(self._combo_seccion.currentData())
        if self._registro is None:
            hor, err = self._repositorio.crear_horario(
                id_seccion=id_seccion,
                dia_semana=self._combo_dia.currentText(),
                hora_inicio=self._input_inicio.text(),
                hora_fin=self._input_fin.text(),
                asignatura=self._input_asignatura.text(),
            )
        else:
            hor, err = self._repositorio.editar_horario(
                id_horario=int(self._registro["id_horario"]),
                id_seccion=id_seccion,
                dia_semana=self._combo_dia.currentText(),
                hora_inicio=self._input_inicio.text(),
                hora_fin=self._input_fin.text(),
                asignatura=self._input_asignatura.text(),
            )
        if err is not None or hor is None:
            self.mostrar_error(err or "No se pudo guardar el horario.")
            return
        self.accept()


class _DialogoActividad(DialogoBase):
    """Diálogo para crear o editar una actividad académica."""

    def __init__(
        self,
        repositorio: RepositorioComunicacionBase,
        secciones: list[Seccion],
        id_usuario: int,
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar actividad" if es_edicion else "Nueva actividad",
            subtitulo="Registra tareas o evaluaciones por sección.",
            texto_guardar="Guardar" if es_edicion else "Crear actividad",
            parent=parent,
        )
        self._repositorio = repositorio
        self._id_usuario = id_usuario
        self._registro = registro

        self._combo_seccion = QComboBox(self)
        for sec in secciones:
            self._combo_seccion.addItem(f"{sec.nombre} ({sec.grado})", sec.id_seccion)

        self._date_fecha = QDateEdit(self)
        self._date_fecha.setCalendarPopup(True)
        self._date_fecha.setDisplayFormat("yyyy-MM-dd")
        self._date_fecha.setDate(QDate.currentDate())

        self._input_titulo = QLineEdit(self)
        self._input_titulo.setPlaceholderText("Ej. Taller práctico de fracciones")

        self._input_desc = QPlainTextEdit(self)
        self._input_desc.setPlaceholderText("Indicaciones breves para estudiantes y representantes.")
        self._input_desc.setMaximumHeight(110)

        for etiqueta, widget in (
            ("Sección", self._combo_seccion),
            ("Fecha de la actividad", self._date_fecha),
            ("Título", self._input_titulo),
            ("Descripción", self._input_desc),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if registro is not None:
            idx_s = self._combo_seccion.findData(int(registro["id_seccion"]))
            if idx_s >= 0:
                self._combo_seccion.setCurrentIndex(idx_s)
            fecha = QDate.fromString(str(registro["fecha"]), "yyyy-MM-dd")
            if fecha.isValid():
                self._date_fecha.setDate(fecha)
            self._input_titulo.setText(str(registro["titulo"]))
            self._input_desc.setPlainText(str(registro["descripcion"]))

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._combo_seccion.count() == 0:
            self.mostrar_error("No hay secciones disponibles.")
            return
        id_seccion = int(self._combo_seccion.currentData())
        fecha_str = self._date_fecha.date().toString("yyyy-MM-dd")
        if self._registro is None:
            act, err = self._repositorio.crear_actividad(
                id_seccion=id_seccion,
                id_usuario=self._id_usuario,
                titulo=self._input_titulo.text(),
                descripcion=self._input_desc.toPlainText(),
                fecha=fecha_str,
            )
        else:
            act, err = self._repositorio.editar_actividad(
                id_actividad=int(self._registro["id_actividad"]),
                id_seccion=id_seccion,
                titulo=self._input_titulo.text(),
                descripcion=self._input_desc.toPlainText(),
                fecha=fecha_str,
            )
        if err is not None or act is None:
            self.mostrar_error(err or "No se pudo guardar la actividad.")
            return
        self.accept()


class _DialogoAviso(DialogoBase):
    """Diálogo para crear o editar un aviso institucional."""

    def __init__(
        self,
        repositorio: RepositorioComunicacionBase,
        id_usuario: int,
        registro: dict[str, object] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        es_edicion = registro is not None
        super().__init__(
            titulo="Editar aviso" if es_edicion else "Nuevo aviso institucional",
            subtitulo="El aviso se prepara para copia manual; no se envía automáticamente.",
            texto_guardar="Guardar" if es_edicion else "Guardar aviso",
            parent=parent,
        )
        self._repositorio = repositorio
        self._id_usuario = id_usuario
        self._registro = registro

        self._input_titulo = QLineEdit(self)
        self._input_titulo.setPlaceholderText("Asunto del comunicado")

        self._combo_canal = QComboBox(self)
        self._combo_canal.addItems(CANALES_AVISO)

        self._combo_estado = QComboBox(self)
        self._combo_estado.addItems(ESTADOS_AVISO)

        self._input_texto = QPlainTextEdit(self)
        self._input_texto.setPlaceholderText("Redacte el mensaje institucional...")
        self._input_texto.setMaximumHeight(130)

        for etiqueta, widget in (
            ("Título del aviso", self._input_titulo),
            ("Canal previsto", self._combo_canal),
            ("Estado", self._combo_estado),
            ("Mensaje", self._input_texto),
        ):
            lbl = QLabel(etiqueta, self)
            lbl.setObjectName("etiquetaCampo")
            self.cuerpo.addWidget(lbl)
            self.cuerpo.addWidget(widget)

        if registro is not None:
            self._input_titulo.setText(str(registro["titulo"]))
            idx_c = self._combo_canal.findText(str(registro["canal"]))
            if idx_c >= 0:
                self._combo_canal.setCurrentIndex(idx_c)
            idx_e = self._combo_estado.findText(str(registro["estado_compartir"]))
            if idx_e >= 0:
                self._combo_estado.setCurrentIndex(idx_e)
            self._input_texto.setPlainText(str(registro["texto_generado"]))

    def _al_aceptar(self) -> None:
        self.ocultar_error()
        if self._registro is None:
            av, err = self._repositorio.crear_aviso(
                id_usuario=self._id_usuario,
                titulo=self._input_titulo.text(),
                texto_generado=self._input_texto.toPlainText(),
                canal=self._combo_canal.currentText(),
                estado_compartir=self._combo_estado.currentText(),
            )
        else:
            av, err = self._repositorio.editar_aviso(
                id_aviso=int(self._registro["id_aviso"]),
                titulo=self._input_titulo.text(),
                texto_generado=self._input_texto.toPlainText(),
                canal=self._combo_canal.currentText(),
                estado_compartir=self._combo_estado.currentText(),
            )
        if err is not None or av is None:
            self.mostrar_error(err or "No se pudo guardar el aviso.")
            return
        self.accept()


class ComunicacionVista(QWidget):
    """Módulo de horarios, actividades, avisos y generador de texto WhatsApp."""

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioComunicacionBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio
        self._secciones: list[Seccion] = []

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(12)

        self._tabs = QTabWidget(self)
        self._tabs.setObjectName("tabsEscolares")

        self._construir_tab_horarios()
        self._construir_tab_actividades()
        self._construir_tab_avisos_whatsapp()

        raiz.addWidget(self._tabs, 1)

    def _construir_tab_horarios(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        barra = QHBoxLayout()
        lbl = QLabel("Horarios por sección", tab)
        lbl.setObjectName("tituloSeccion")
        barra.addWidget(lbl, 1)

        btn_nuevo = QPushButton("  Nuevo horario", tab)
        btn_nuevo.setProperty("tipo", "primario")
        btn_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nuevo.setIcon(qta.icon("fa5s.plus", color="#FFFFFF"))
        btn_nuevo.clicked.connect(self._crear_horario)

        btn_editar = QPushButton("  Editar", tab)
        btn_editar.setProperty("tipo", "secundario")
        btn_editar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_editar.setIcon(qta.icon("fa5s.edit", color="#14213D"))
        btn_editar.clicked.connect(self._editar_horario)

        btn_whatsapp = QPushButton("  Preparar texto WhatsApp", tab)
        btn_whatsapp.setProperty("tipo", "secundario")
        btn_whatsapp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_whatsapp.setIcon(qta.icon("fa5s.comment-dots", color="#0F766E"))
        btn_whatsapp.clicked.connect(self._enviar_horario_a_whatsapp)

        barra.addWidget(btn_nuevo)
        barra.addWidget(btn_editar)
        barra.addWidget(btn_whatsapp)

        self._tabla_horarios = TablaBase(
            columnas=[
                ("seccion", "Sección"),
                ("dia_semana", "Día"),
                ("hora_inicio", "Inicio"),
                ("hora_fin", "Fin"),
                ("asignatura", "Asignatura"),
                ("docente", "Docente"),
            ],
            placeholder_busqueda="Buscar por asignatura, sección o docente...",
            mensaje_vacio="No hay bloques de horario que coincidan con el filtro.",
            parent=tab,
        )
        self._combo_hor_sec = self._tabla_horarios.agregar_filtro_combo(
            "seccion",
            "Todas las secciones",
            [],
        )
        self._tabla_horarios.agregar_filtro_combo(
            "dia_semana",
            "Todos los días",
            DIAS_SEMANA,
        )
        self._tabla_horarios.fila_doble_clic.connect(lambda _r: self._editar_horario())

        layout.addLayout(barra)
        layout.addWidget(self._tabla_horarios, 1)
        self._tabs.addTab(tab, qta.icon("fa5s.clock", color="#14213D"), "Horarios")

    def _construir_tab_actividades(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        barra = QHBoxLayout()
        lbl = QLabel("Actividades escolares", tab)
        lbl.setObjectName("tituloSeccion")
        barra.addWidget(lbl, 1)

        btn_nueva = QPushButton("  Nueva actividad", tab)
        btn_nueva.setProperty("tipo", "primario")
        btn_nueva.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nueva.setIcon(qta.icon("fa5s.plus", color="#FFFFFF"))
        btn_nueva.clicked.connect(self._crear_actividad)

        btn_editar = QPushButton("  Editar", tab)
        btn_editar.setProperty("tipo", "secundario")
        btn_editar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_editar.setIcon(qta.icon("fa5s.edit", color="#14213D"))
        btn_editar.clicked.connect(self._editar_actividad)

        btn_whatsapp = QPushButton("  Preparar texto WhatsApp", tab)
        btn_whatsapp.setProperty("tipo", "secundario")
        btn_whatsapp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_whatsapp.setIcon(qta.icon("fa5s.comment-dots", color="#0F766E"))
        btn_whatsapp.clicked.connect(self._enviar_actividad_a_whatsapp)

        barra.addWidget(btn_nueva)
        barra.addWidget(btn_editar)
        barra.addWidget(btn_whatsapp)

        self._tabla_actividades = TablaBase(
            columnas=[
                ("fecha", "Fecha"),
                ("seccion", "Sección"),
                ("titulo", "Título"),
                ("descripcion", "Descripción"),
                ("responsable", "Responsable"),
            ],
            placeholder_busqueda="Buscar actividad por título, sección o descripción...",
            mensaje_vacio="No hay actividades que coincidan con los filtros.",
            parent=tab,
        )
        self._combo_act_sec = self._tabla_actividades.agregar_filtro_combo(
            "seccion",
            "Todas las secciones",
            [],
        )
        self._tabla_actividades.fila_doble_clic.connect(lambda _r: self._editar_actividad())

        layout.addLayout(barra)
        layout.addWidget(self._tabla_actividades, 1)
        self._tabs.addTab(tab, qta.icon("fa5s.tasks", color="#14213D"), "Actividades")

    def _construir_tab_avisos_whatsapp(self) -> None:
        tab = QWidget(self._tabs)
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        # Panel izquierdo: Avisos
        panel_avisos = QFrame(tab)
        panel_avisos.setObjectName("tarjetaContenido")
        layout_av = QVBoxLayout(panel_avisos)
        layout_av.setContentsMargins(14, 14, 14, 14)
        layout_av.setSpacing(10)

        barra_av = QHBoxLayout()
        lbl_av = QLabel("Avisos institucionales", panel_avisos)
        lbl_av.setObjectName("tituloSeccion")
        barra_av.addWidget(lbl_av, 1)

        btn_nuevo_av = QPushButton("  Nuevo aviso", panel_avisos)
        btn_nuevo_av.setProperty("tipo", "primario")
        btn_nuevo_av.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nuevo_av.setIcon(qta.icon("fa5s.plus", color="#FFFFFF"))
        btn_nuevo_av.clicked.connect(self._crear_aviso)

        btn_editar_av = QPushButton("  Editar", panel_avisos)
        btn_editar_av.setProperty("tipo", "secundario")
        btn_editar_av.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_editar_av.setIcon(qta.icon("fa5s.edit", color="#14213D"))
        btn_editar_av.clicked.connect(self._editar_aviso)

        btn_prev_av = QPushButton("  Vista previa", panel_avisos)
        btn_prev_av.setProperty("tipo", "secundario")
        btn_prev_av.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_prev_av.setIcon(qta.icon("fa5s.eye", color="#0F766E"))
        btn_prev_av.clicked.connect(self._cargar_aviso_en_preview)

        barra_av.addWidget(btn_nuevo_av)
        barra_av.addWidget(btn_editar_av)
        barra_av.addWidget(btn_prev_av)

        self._tabla_avisos = TablaBase(
            columnas=[
                ("fecha", "Fecha"),
                ("titulo", "Título"),
                ("canal", "Canal"),
                ("estado_compartir", "Estado"),
                ("autor", "Autor"),
            ],
            columnas_estado={"estado_compartir"},
            placeholder_busqueda="Buscar aviso por título o autor...",
            mensaje_vacio="No hay avisos que coincidan con el filtro.",
            parent=panel_avisos,
        )
        self._tabla_avisos.agregar_filtro_combo(
            "estado_compartir",
            "Todos los estados",
            ESTADOS_AVISO,
        )
        self._tabla_avisos.fila_seleccionada.connect(self._al_seleccionar_aviso)
        self._tabla_avisos.fila_doble_clic.connect(lambda _r: self._editar_aviso())

        layout_av.addLayout(barra_av)
        layout_av.addWidget(self._tabla_avisos, 1)

        # Panel derecho: Generador WhatsApp manual
        panel_wa = QFrame(tab)
        panel_wa.setObjectName("tarjetaContenido")
        layout_wa = QVBoxLayout(panel_wa)
        layout_wa.setContentsMargins(14, 14, 14, 14)
        layout_wa.setSpacing(10)

        lbl_wa = QLabel("Generador de texto para WhatsApp", panel_wa)
        lbl_wa.setObjectName("tituloSeccion")
        layout_wa.addWidget(lbl_wa)

        banner = QFrame(panel_wa)
        banner.setObjectName("bannerEstado")
        banner.setProperty("estado", "info")
        layout_banner = QHBoxLayout(banner)
        layout_banner.setContentsMargins(10, 8, 10, 8)
        layout_banner.setSpacing(8)
        ico = QLabel(banner)
        ico.setPixmap(qta.icon("fa5s.info-circle", color="#0F766E").pixmap(16, 16))
        txt = QLabel(
            "Copia manual: este sistema NO envía mensajes automáticamente por WhatsApp.",
            banner,
        )
        txt.setObjectName("textoBanner")
        txt.setProperty("estado", "info")
        txt.setWordWrap(True)
        layout_banner.addWidget(ico)
        layout_banner.addWidget(txt, 1)
        layout_wa.addWidget(banner)

        fila_gen = QHBoxLayout()
        fila_gen.setSpacing(8)
        self._combo_tipo_wa = QComboBox(panel_wa)
        self._combo_tipo_wa.addItems(
            (
                "Aviso seleccionado",
                "Horario de sección",
                "Actividad seleccionada",
            )
        )
        self._combo_sec_wa = QComboBox(panel_wa)
        btn_generar = QPushButton("  Generar vista previa", panel_wa)
        btn_generar.setProperty("tipo", "secundario")
        btn_generar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_generar.setIcon(qta.icon("fa5s.sync-alt", color="#14213D"))
        btn_generar.clicked.connect(self._generar_texto_desde_selector)

        fila_gen.addWidget(self._combo_tipo_wa, 1)
        fila_gen.addWidget(self._combo_sec_wa, 1)
        fila_gen.addWidget(btn_generar)
        layout_wa.addLayout(fila_gen)

        lbl_prev = QLabel("Vista previa del texto (editable antes de copiar):", panel_wa)
        lbl_prev.setObjectName("etiquetaCampo")
        layout_wa.addWidget(lbl_prev)

        self._preview_whatsapp = QPlainTextEdit(panel_wa)
        self._preview_whatsapp.setPlaceholderText(
            "Selecciona un aviso, horario o actividad y pulsa Generar vista previa."
        )
        layout_wa.addWidget(self._preview_whatsapp, 1)

        fila_copiar = QHBoxLayout()
        fila_copiar.addStretch(1)
        self._btn_copiar = QPushButton("  Copiar", panel_wa)
        self._btn_copiar.setProperty("tipo", "primario")
        self._btn_copiar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_copiar.setIcon(qta.icon("fa5s.copy", color="#FFFFFF"))
        self._btn_copiar.clicked.connect(self._copiar_texto_whatsapp)
        fila_copiar.addWidget(self._btn_copiar)
        layout_wa.addLayout(fila_copiar)

        layout.addWidget(panel_avisos, 6)
        layout.addWidget(panel_wa, 5)
        self._tabs.addTab(
            tab,
            qta.icon("fa5s.bullhorn", color="#14213D"),
            "Avisos y WhatsApp",
        )

    def refrescar(self) -> None:
        """Recarga horarios, actividades, avisos y combos de secciones."""
        self._secciones = self._repositorio.listar_secciones_disponibles(self._usuario)
        nombres_secciones = [s.nombre for s in self._secciones]

        for combo in (self._combo_hor_sec, self._combo_act_sec):
            actual = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("Todas las secciones", "")
            for nombre in nombres_secciones:
                combo.addItem(nombre, nombre)
            if actual:
                idx = combo.findData(actual)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
            combo.blockSignals(False)

        sec_wa_actual = self._combo_sec_wa.currentData()
        self._combo_sec_wa.clear()
        for sec in self._secciones:
            self._combo_sec_wa.addItem(sec.nombre, sec.id_seccion)
        if sec_wa_actual is not None:
            idx_wa = self._combo_sec_wa.findData(sec_wa_actual)
            if idx_wa >= 0:
                self._combo_sec_wa.setCurrentIndex(idx_wa)

        self._tabla_horarios.establecer_registros(
            self._repositorio.listar_horarios(self._usuario)
        )
        self._tabla_actividades.establecer_registros(
            self._repositorio.listar_actividades(self._usuario)
        )
        avisos = self._repositorio.listar_avisos()
        self._tabla_avisos.establecer_registros(avisos)
        if avisos and not self._preview_whatsapp.toPlainText().strip():
            self._preview_whatsapp.setPlainText(
                self._repositorio.construir_texto_whatsapp_aviso(int(avisos[0]["id_aviso"]))
            )

    def _crear_horario(self) -> None:
        dialogo = _DialogoHorario(self._repositorio, self._secciones, parent=self)
        if dialogo.exec() == _DialogoHorario.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Bloque de horario registrado.", nivel="info")

    def _editar_horario(self) -> None:
        reg = self._tabla_horarios.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona un horario para editar.", nivel="alerta")
            return
        dialogo = _DialogoHorario(
            self._repositorio,
            self._secciones,
            registro=reg,
            parent=self,
        )
        if dialogo.exec() == _DialogoHorario.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Horario actualizado.", nivel="info")

    def _crear_actividad(self) -> None:
        dialogo = _DialogoActividad(
            self._repositorio,
            self._secciones,
            id_usuario=self._usuario.id_usuario,
            parent=self,
        )
        if dialogo.exec() == _DialogoActividad.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Actividad escolar creada.", nivel="info")

    def _editar_actividad(self) -> None:
        reg = self._tabla_actividades.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona una actividad para editar.", nivel="alerta")
            return
        dialogo = _DialogoActividad(
            self._repositorio,
            self._secciones,
            id_usuario=self._usuario.id_usuario,
            registro=reg,
            parent=self,
        )
        if dialogo.exec() == _DialogoActividad.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Actividad actualizada.", nivel="info")

    def _crear_aviso(self) -> None:
        dialogo = _DialogoAviso(
            self._repositorio,
            id_usuario=self._usuario.id_usuario,
            parent=self,
        )
        if dialogo.exec() == _DialogoAviso.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Aviso institucional guardado.", nivel="info")

    def _editar_aviso(self) -> None:
        reg = self._tabla_avisos.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona un aviso para editar.", nivel="alerta")
            return
        dialogo = _DialogoAviso(
            self._repositorio,
            id_usuario=self._usuario.id_usuario,
            registro=reg,
            parent=self,
        )
        if dialogo.exec() == _DialogoAviso.DialogCode.Accepted:
            self.refrescar()
            mostrar_toast(self.window(), "Aviso actualizado.", nivel="info")

    def _al_seleccionar_aviso(self, reg: dict[str, object] | None) -> None:
        if reg is not None:
            texto = self._repositorio.construir_texto_whatsapp_aviso(int(reg["id_aviso"]))
            self._preview_whatsapp.setPlainText(texto)

    def _cargar_aviso_en_preview(self) -> None:
        reg = self._tabla_avisos.registro_seleccionado()
        if reg is None:
            mostrar_toast(self.window(), "Selecciona un aviso primero.", nivel="alerta")
            return
        self._preview_whatsapp.setPlainText(
            self._repositorio.construir_texto_whatsapp_aviso(int(reg["id_aviso"]))
        )
        mostrar_toast(self.window(), "Vista previa actualizada con el aviso.", nivel="info")

    def _enviar_horario_a_whatsapp(self) -> None:
        reg = self._tabla_horarios.registro_seleccionado()
        if reg is not None:
            id_sec = int(reg["id_seccion"])
        elif self._combo_sec_wa.count() > 0:
            id_sec = int(self._combo_sec_wa.currentData())
        else:
            mostrar_toast(self.window(), "No hay secciones disponibles.", nivel="alerta")
            return
        self._preview_whatsapp.setPlainText(
            self._repositorio.construir_texto_whatsapp_horario(id_sec)
        )
        self._tabs.setCurrentIndex(2)
        mostrar_toast(self.window(), "Horario cargado en la vista previa para WhatsApp.", nivel="info")

    def _enviar_actividad_a_whatsapp(self) -> None:
        reg = self._tabla_actividades.registro_seleccionado()
        if reg is None:
            mostrar_toast(
                self.window(),
                "Selecciona una actividad de la tabla para generar su texto.",
                nivel="alerta",
            )
            return
        self._preview_whatsapp.setPlainText(
            self._repositorio.construir_texto_whatsapp_actividad(int(reg["id_actividad"]))
        )
        self._tabs.setCurrentIndex(2)
        mostrar_toast(
            self.window(),
            "Actividad cargada en la vista previa para WhatsApp.",
            nivel="info",
        )

    def _generar_texto_desde_selector(self) -> None:
        modo = self._combo_tipo_wa.currentText()
        if modo == "Aviso seleccionado":
            reg = self._tabla_avisos.registro_seleccionado()
            if reg is None:
                avisos = self._repositorio.listar_avisos()
                if not avisos:
                    mostrar_toast(self.window(), "No hay avisos registrados.", nivel="alerta")
                    return
                reg = avisos[0]
            texto = self._repositorio.construir_texto_whatsapp_aviso(int(reg["id_aviso"]))
        elif modo == "Horario de sección":
            id_sec = self._combo_sec_wa.currentData()
            if id_sec is None:
                mostrar_toast(self.window(), "No hay secciones disponibles.", nivel="alerta")
                return
            texto = self._repositorio.construir_texto_whatsapp_horario(int(id_sec))
        else:
            reg_act = self._tabla_actividades.registro_seleccionado()
            if reg_act is None:
                actividades = self._repositorio.listar_actividades(self._usuario)
                if not actividades:
                    mostrar_toast(self.window(), "No hay actividades registradas.", nivel="alerta")
                    return
                reg_act = actividades[0]
            texto = self._repositorio.construir_texto_whatsapp_actividad(
                int(reg_act["id_actividad"])
            )

        self._preview_whatsapp.setPlainText(texto)
        mostrar_toast(self.window(), "Vista previa generada.", nivel="info")

    def _copiar_texto_whatsapp(self) -> None:
        texto = self._preview_whatsapp.toPlainText().strip()
        if not texto:
            mostrar_toast(
                self.window(),
                "Genera o escribe un texto antes de copiar.",
                nivel="alerta",
            )
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(texto)
        mostrar_toast(
            self.window(),
            f"Texto de {NOMBRE_INSTITUCION} copiado al portapapeles. Pégalo manualmente en WhatsApp.",
            nivel="info",
        )

    def ir_a_whatsapp(self) -> None:
        """Abre directamente la pestaña de Avisos y generador para WhatsApp."""
        self._tabs.setCurrentIndex(2)
