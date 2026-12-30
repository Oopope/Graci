"""Pantalla 8: Incidencias de infraestructura, sugerencia IA e historial."""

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
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import CATEGORIAS_INCIDENCIA, ESTADOS_INCIDENCIA, Usuario
from datos.repositorio_base import RepositorioIncidenciasBase
from ia.clasificador import ClasificadorIncidenciasModelo, SugerenciaCategoria
from ui.animaciones import animar_aparicion_widget
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class IncidenciasVista(QWidget):
    """Gestión de incidencias con sugerencia de categoría mediante modelo entrenado."""

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioIncidenciasBase,
        clasificador: ClasificadorIncidenciasModelo | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio
        self._clasificador = clasificador or ClasificadorIncidenciasModelo()
        self._id_incidencia_edicion: int | None = None
        self._ultima_sugerencia: SugerenciaCategoria | None = None

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(14)

        # Columna izquierda: tabla principal + historial de cambios
        panel_izq = QWidget(self)
        layout_izq = QVBoxLayout(panel_izq)
        layout_izq.setContentsMargins(0, 0, 0, 0)
        layout_izq.setSpacing(10)

        self._tabs_izq = QTabWidget(panel_izq)
        self._tabs_izq.setObjectName("tabsEscolares")

        # Pestaña 1: Listado de incidencias
        tab_lista = QWidget(self._tabs_izq)
        layout_lista = QVBoxLayout(tab_lista)
        layout_lista.setContentsMargins(14, 14, 14, 14)
        layout_lista.setSpacing(10)

        barra_lista = QHBoxLayout()
        lbl_lista = QLabel("Reporte de incidencias de infraestructura", tab_lista)
        lbl_lista.setObjectName("tituloSeccion")
        btn_nueva = QPushButton("  Nueva incidencia", tab_lista)
        btn_nueva.setProperty("tipo", "secundario")
        btn_nueva.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nueva.setIcon(qta.icon("fa5s.plus", color="#14213D"))
        btn_nueva.clicked.connect(self._limpiar_formulario)
        barra_lista.addWidget(lbl_lista, 1)
        barra_lista.addWidget(btn_nueva)

        self._tabla_incidencias = TablaBase(
            columnas=[
                ("fecha", "Fecha"),
                ("ubicacion", "Ubicación"),
                ("categoria", "Categoría"),
                ("descripcion", "Descripción"),
                ("reportado_por", "Reportado por"),
                ("estado_seguimiento", "Estado"),
            ],
            columnas_estado={"estado_seguimiento"},
            columnas_iniciales={"reportado_por"},
            placeholder_busqueda="Buscar por descripción, ubicación o responsable...",
            mensaje_vacio="No hay incidencias que coincidan con el filtro.",
            parent=tab_lista,
        )
        self._tabla_incidencias.agregar_filtro_combo(
            "categoria",
            "Todas las categorías",
            CATEGORIAS_INCIDENCIA,
        )
        self._tabla_incidencias.agregar_filtro_combo(
            "estado_seguimiento",
            "Todos los estados",
            ESTADOS_INCIDENCIA,
        )
        self._tabla_incidencias.fila_seleccionada.connect(self._cargar_en_formulario)

        layout_lista.addLayout(barra_lista)
        layout_lista.addWidget(self._tabla_incidencias, 1)
        self._tabs_izq.addTab(
            tab_lista,
            qta.icon("fa5s.tools", color="#14213D"),
            "Incidencias",
        )

        # Pestaña 2: Historial de cambios
        tab_hist = QWidget(self._tabs_izq)
        layout_hist = QVBoxLayout(tab_hist)
        layout_hist.setContentsMargins(14, 14, 14, 14)
        layout_hist.setSpacing(10)

        barra_hist = QHBoxLayout()
        lbl_hist = QLabel("Historial de cambios", tab_hist)
        lbl_hist.setObjectName("tituloSeccion")
        self._check_solo_seleccionada = QCheckBox(
            "Mostrar solo cambios de la incidencia seleccionada",
            tab_hist,
        )
        self._check_solo_seleccionada.toggled.connect(lambda _v: self._recargar_historial())
        barra_hist.addWidget(lbl_hist, 1)
        barra_hist.addWidget(self._check_solo_seleccionada)

        self._tabla_historial = TablaBase(
            columnas=[
                ("fecha_cambio", "Fecha y hora"),
                ("id_incidencia", "ID"),
                ("operacion", "Operación"),
                ("categoria", "Categoría"),
                ("estado_anterior", "Estado anterior"),
                ("estado_nuevo", "Estado nuevo"),
                ("usuario", "Usuario"),
            ],
            columnas_estado={"estado_anterior", "estado_nuevo"},
            placeholder_busqueda="Buscar en historial por usuario, categoría u operación...",
            mensaje_vacio="No hay cambios registrados para mostrar.",
            parent=tab_hist,
        )

        layout_hist.addLayout(barra_hist)
        layout_hist.addWidget(self._tabla_historial, 1)
        self._tabs_izq.addTab(
            tab_hist,
            qta.icon("fa5s.history", color="#14213D"),
            "Historial de cambios",
        )

        layout_izq.addWidget(self._tabs_izq, 1)

        # Columna derecha: Formulario y clasificador simulado
        panel_form = QFrame(self)
        panel_form.setObjectName("tarjetaContenido")
        panel_form.setMinimumWidth(380)
        panel_form.setMaximumWidth(460)
        layout_form = QVBoxLayout(panel_form)
        layout_form.setContentsMargins(18, 18, 18, 18)
        layout_form.setSpacing(10)

        self._lbl_titulo_form = QLabel("Registrar nueva incidencia", panel_form)
        self._lbl_titulo_form.setObjectName("tituloSeccion")
        layout_form.addWidget(self._lbl_titulo_form)

        lbl_desc = QLabel("Descripción de la falla", panel_form)
        lbl_desc.setObjectName("etiquetaCampo")
        self._input_descripcion = QPlainTextEdit(panel_form)
        self._input_descripcion.setPlaceholderText(
            "Ej. La lámpara del techo no enciende o un pupitre tiene la pata rota."
        )
        self._input_descripcion.setMaximumHeight(95)

        lbl_ubic = QLabel("Ubicación", panel_form)
        lbl_ubic.setObjectName("etiquetaCampo")
        self._input_ubicacion = QLineEdit(panel_form)
        self._input_ubicacion.setPlaceholderText("Ej. Aula 5-A, Baños Planta Baja...")

        fila_fy_est = QHBoxLayout()
        fila_fy_est.setSpacing(10)

        col_fecha = QVBoxLayout()
        lbl_fecha = QLabel("Fecha", panel_form)
        lbl_fecha.setObjectName("etiquetaCampo")
        self._date_fecha = QDateEdit(panel_form)
        self._date_fecha.setCalendarPopup(True)
        self._date_fecha.setDisplayFormat("yyyy-MM-dd")
        self._date_fecha.setDate(QDate.currentDate())
        col_fecha.addWidget(lbl_fecha)
        col_fecha.addWidget(self._date_fecha)

        col_estado = QVBoxLayout()
        lbl_estado = QLabel("Estado", panel_form)
        lbl_estado.setObjectName("etiquetaCampo")
        self._combo_estado = QComboBox(panel_form)
        self._combo_estado.addItems(ESTADOS_INCIDENCIA)
        col_estado.addWidget(lbl_estado)
        col_estado.addWidget(self._combo_estado)

        fila_fy_est.addLayout(col_fecha, 1)
        fila_fy_est.addLayout(col_estado, 1)

        # Botón Sugerir categoría
        self._btn_sugerir = QPushButton("  Sugerir categoría", panel_form)
        self._btn_sugerir.setProperty("tipo", "secundario")
        self._btn_sugerir.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_sugerir.setIcon(qta.icon("fa5s.magic", color="#0F766E"))
        self._btn_sugerir.clicked.connect(self._sugerir_categoria)

        # Caja de Sugerencia de ejemplo
        self._caja_sugerencia = QFrame(panel_form)
        self._caja_sugerencia.setObjectName("bannerEstado")
        self._caja_sugerencia.setProperty("estado", "info")
        self._caja_sugerencia.setVisible(False)
        layout_sug = QVBoxLayout(self._caja_sugerencia)
        layout_sug.setContentsMargins(12, 10, 12, 10)
        layout_sug.setSpacing(8)

        self._lbl_rotulo_sugerencia = QLabel("Sugerencia de ejemplo", self._caja_sugerencia)
        self._lbl_rotulo_sugerencia.setObjectName("textoBanner")
        self._lbl_rotulo_sugerencia.setProperty("estado", "info")

        self._lbl_detalle_sugerencia = QLabel("", self._caja_sugerencia)
        self._lbl_detalle_sugerencia.setWordWrap(True)

        fila_acciones_sug = QHBoxLayout()
        self._btn_confirmar_sug = QPushButton("  Confirmar", self._caja_sugerencia)
        self._btn_confirmar_sug.setProperty("tipo", "primario")
        self._btn_confirmar_sug.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_confirmar_sug.setIcon(qta.icon("fa5s.check", color="#FFFFFF"))
        self._btn_confirmar_sug.clicked.connect(self._confirmar_sugerencia)

        self._btn_corregir_sug = QPushButton("  Corregir", self._caja_sugerencia)
        self._btn_corregir_sug.setProperty("tipo", "alerta")
        self._btn_corregir_sug.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_corregir_sug.setIcon(qta.icon("fa5s.edit", color="#B45309"))
        self._btn_corregir_sug.clicked.connect(self._corregir_sugerencia)

        fila_acciones_sug.addWidget(self._btn_confirmar_sug)
        fila_acciones_sug.addWidget(self._btn_corregir_sug)

        layout_sug.addWidget(self._lbl_rotulo_sugerencia)
        layout_sug.addWidget(self._lbl_detalle_sugerencia)
        layout_sug.addLayout(fila_acciones_sug)

        lbl_cat = QLabel("Categoría asignada", panel_form)
        lbl_cat.setObjectName("etiquetaCampo")
        self._combo_categoria = QComboBox(panel_form)
        self._combo_categoria.addItems(CATEGORIAS_INCIDENCIA)

        fila_guardar = QHBoxLayout()
        self._btn_limpiar_form = QPushButton("Limpiar", panel_form)
        self._btn_limpiar_form.setProperty("tipo", "secundario")
        self._btn_limpiar_form.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_limpiar_form.clicked.connect(self._limpiar_formulario)

        self._btn_guardar = QPushButton("  Guardar incidencia", panel_form)
        self._btn_guardar.setProperty("tipo", "primario")
        self._btn_guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_guardar.setIcon(qta.icon("fa5s.save", color="#FFFFFF"))
        self._btn_guardar.clicked.connect(self._guardar_incidencia)

        fila_guardar.addWidget(self._btn_limpiar_form)
        fila_guardar.addWidget(self._btn_guardar, 1)

        layout_form.addWidget(lbl_desc)
        layout_form.addWidget(self._input_descripcion)
        layout_form.addWidget(lbl_ubic)
        layout_form.addWidget(self._input_ubicacion)
        layout_form.addLayout(fila_fy_est)
        layout_form.addWidget(self._btn_sugerir)
        layout_form.addWidget(self._caja_sugerencia)
        layout_form.addWidget(lbl_cat)
        layout_form.addWidget(self._combo_categoria)
        layout_form.addStretch(1)
        layout_form.addLayout(fila_guardar)

        raiz.addWidget(panel_izq, 7)
        raiz.addWidget(panel_form, 4)

    def refrescar(self) -> None:
        """Recarga la tabla de incidencias y el historial de cambios."""
        incidencias = self._repositorio.listar_incidencias()
        error_bd = getattr(self._repositorio, "ultimo_error", None)
        self._tabla_incidencias.establecer_registros(incidencias)
        self._recargar_historial()
        error_bd = error_bd or getattr(self._repositorio, "ultimo_error", None)
        if error_bd and self.isVisible():
            mostrar_toast(self.window(), error_bd, nivel="error")

    def _recargar_historial(self) -> None:
        id_filtro = (
            self._id_incidencia_edicion
            if self._check_solo_seleccionada.isChecked() and self._id_incidencia_edicion is not None
            else None
        )
        self._tabla_historial.establecer_registros(self._repositorio.listar_historial(id_filtro))

    def _cargar_en_formulario(self, reg: dict[str, object] | None) -> None:
        if reg is None:
            return
        self._id_incidencia_edicion = int(reg["id_incidencia"])
        self._lbl_titulo_form.setText(f"Editando incidencia #{self._id_incidencia_edicion}")
        self._input_descripcion.setPlainText(str(reg["descripcion"]))
        self._input_ubicacion.setText(str(reg["ubicacion"]))
        fecha = QDate.fromString(str(reg["fecha"]), "yyyy-MM-dd")
        if fecha.isValid():
            self._date_fecha.setDate(fecha)
        idx_est = self._combo_estado.findText(str(reg["estado_seguimiento"]))
        if idx_est >= 0:
            self._combo_estado.setCurrentIndex(idx_est)
        idx_cat = self._combo_categoria.findText(str(reg["categoria"]))
        if idx_cat >= 0:
            self._combo_categoria.setCurrentIndex(idx_cat)
        self._caja_sugerencia.setVisible(False)
        self._ultima_sugerencia = None
        if self._check_solo_seleccionada.isChecked():
            self._recargar_historial()

    def _limpiar_formulario(self) -> None:
        self._id_incidencia_edicion = None
        self._ultima_sugerencia = None
        self._lbl_titulo_form.setText("Registrar nueva incidencia")
        self._input_descripcion.clear()
        self._input_ubicacion.clear()
        self._date_fecha.setDate(QDate.currentDate())
        self._combo_estado.setCurrentIndex(0)
        self._combo_categoria.setCurrentIndex(0)
        self._caja_sugerencia.setVisible(False)
        if self._check_solo_seleccionada.isChecked():
            self._recargar_historial()

    def _sugerir_categoria(self) -> None:
        descripcion = self._input_descripcion.toPlainText().strip()
        if not descripcion:
            mostrar_toast(
                self.window(),
                "Escribe la descripción de la falla para generar una sugerencia.",
                nivel="alerta",
            )
            return
        sugerencia = self._clasificador.sugerir(
            descripcion=descripcion,
            ubicacion=self._input_ubicacion.text(),
        )
        if not sugerencia.disponible:
            mostrar_toast(
                self.window(),
                self._clasificador.error_carga
                or "El modelo entrenado no está disponible.",
                nivel="error",
            )
            return
        self._ultima_sugerencia = sugerencia
        if sugerencia.confianza_porcentaje is not None:
            encabezado = (
                f"{sugerencia.etiqueta_origen}: {sugerencia.categoria} "
                f"({sugerencia.confianza_porcentaje}% de probabilidad)"
            )
        else:
            encabezado = f"{sugerencia.etiqueta_origen}: {sugerencia.categoria}"
        self._lbl_rotulo_sugerencia.setText(encabezado)
        self._lbl_detalle_sugerencia.setText(
            "Revisa la sugerencia: pulsa Confirmar para aplicarla o Corregir para elegir otra categoría."
        )
        self._caja_sugerencia.setVisible(True)
        animar_aparicion_widget(self._caja_sugerencia, duracion_ms=160)

    def _confirmar_sugerencia(self) -> None:
        if self._ultima_sugerencia is None:
            return
        idx = self._combo_categoria.findText(self._ultima_sugerencia.categoria)
        if idx >= 0:
            self._combo_categoria.setCurrentIndex(idx)
        mostrar_toast(
            self.window(),
            f"Categoría '{self._ultima_sugerencia.categoria}' confirmada.",
            nivel="info",
        )

    def _corregir_sugerencia(self) -> None:
        self._combo_categoria.setFocus()
        self._combo_categoria.showPopup()
        mostrar_toast(
            self.window(),
            "Selecciona la categoría correcta en la lista desplegable.",
            nivel="alerta",
        )

    def _guardar_incidencia(self) -> None:
        fecha_str = self._date_fecha.date().toString("yyyy-MM-dd")
        descripcion = self._input_descripcion.toPlainText()
        ubicacion = self._input_ubicacion.text()
        categoria = self._combo_categoria.currentText()
        estado = self._combo_estado.currentText()

        if self._id_incidencia_edicion is None:
            inc, error = self._repositorio.crear_incidencia(
                usuario=self._usuario,
                descripcion=descripcion,
                ubicacion=ubicacion,
                categoria=categoria,
                fecha=fecha_str,
                estado_seguimiento=estado,
            )
            mensaje_ok = "Incidencia registrada e incorporada al historial."
        else:
            inc, error = self._repositorio.actualizar_incidencia(
                id_incidencia=self._id_incidencia_edicion,
                usuario=self._usuario,
                descripcion=descripcion,
                ubicacion=ubicacion,
                categoria=categoria,
                fecha=fecha_str,
                estado_seguimiento=estado,
            )
            mensaje_ok = f"Incidencia #{self._id_incidencia_edicion} actualizada en historial."

        if error is not None or inc is None:
            mostrar_toast(self.window(), error or "No se pudo guardar la incidencia.", nivel="error")
            return

        self.refrescar()
        self._limpiar_formulario()
        mostrar_toast(self.window(), mensaje_ok, nivel="info")

    def seleccionar_incidencia(self, id_incidencia: int) -> None:
        """Carga una incidencia específica en el formulario desde otra vista."""
        for reg in self._repositorio.listar_incidencias():
            if int(reg["id_incidencia"]) == id_incidencia:
                self._cargar_en_formulario(reg)
                break
