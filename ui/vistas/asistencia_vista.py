"""Pantalla 6: Registro diario e historial de asistencia."""

import qtawesome as qta
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import ESTADOS_ASISTENCIA, Usuario
from datos.modelos_tabla import ModeloTablaAsistencia, ProxyTablaFiltrable
from datos.repositorio_base import RepositorioAsistenciaBase
from ui.componentes.delegado_estado import DelegadoComboEstadoAsistencia
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class AsistenciaVista(QWidget):
    """Módulo de captura rápida de asistencia por sección/fecha e historial."""

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioAsistenciaBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio
        self._secciones = []

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(12)

        self._tabs = QTabWidget(self)
        self._tabs.setObjectName("tabsEscolares")

        self._construir_tab_registro()
        self._construir_tab_historial()

        raiz.addWidget(self._tabs, 1)

    def _construir_tab_registro(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # Barra de selección de sección, fecha y acciones rápidas
        barra_ctrl = QFrame(tab)
        barra_ctrl.setObjectName("tarjetaContenido")
        layout_ctrl = QHBoxLayout(barra_ctrl)
        layout_ctrl.setContentsMargins(14, 12, 14, 12)
        layout_ctrl.setSpacing(10)

        lbl_sec = QLabel("Sección:", barra_ctrl)
        lbl_sec.setObjectName("etiquetaCampo")
        self._combo_seccion = QComboBox(barra_ctrl)
        self._combo_seccion.setObjectName("filtroPildora")
        self._combo_seccion.setMinimumWidth(190)
        self._combo_seccion.currentIndexChanged.connect(self._cargar_planilla_actual)

        lbl_fecha = QLabel("Fecha:", barra_ctrl)
        lbl_fecha.setObjectName("etiquetaCampo")
        self._date_registro = QDateEdit(barra_ctrl)
        self._date_registro.setCalendarPopup(True)
        self._date_registro.setDisplayFormat("yyyy-MM-dd")
        self._date_registro.setDate(QDate.currentDate())
        self._date_registro.dateChanged.connect(self._cargar_planilla_actual)

        self._input_buscar_planilla = QLineEdit(barra_ctrl)
        self._input_buscar_planilla.setObjectName("buscadorPildora")
        self._input_buscar_planilla.setPlaceholderText("Filtrar estudiante...")
        self._input_buscar_planilla.setClearButtonEnabled(True)
        self._input_buscar_planilla.textChanged.connect(self._filtrar_planilla)

        self._btn_marcar_presentes = QPushButton("  Todos Presente", barra_ctrl)
        self._btn_marcar_presentes.setProperty("tipo", "secundario")
        self._btn_marcar_presentes.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_marcar_presentes.setIcon(qta.icon("fa5s.check-double", color="#14213D"))
        self._btn_marcar_presentes.clicked.connect(self._marcar_todos_presente)

        self._btn_guardar = QPushButton("  Guardar asistencia", barra_ctrl)
        self._btn_guardar.setProperty("tipo", "primario")
        self._btn_guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_guardar.setIcon(qta.icon("fa5s.save", color="#FFFFFF"))
        self._btn_guardar.clicked.connect(self._guardar_planilla)

        layout_ctrl.addWidget(lbl_sec)
        layout_ctrl.addWidget(self._combo_seccion)
        layout_ctrl.addWidget(lbl_fecha)
        layout_ctrl.addWidget(self._date_registro)
        layout_ctrl.addWidget(self._input_buscar_planilla, 1)
        layout_ctrl.addWidget(self._btn_marcar_presentes)
        layout_ctrl.addWidget(self._btn_guardar)
        layout.addWidget(barra_ctrl)

        # Tabla editable con QAbstractTableModel + QSortFilterProxyModel
        self._modelo_planilla = ModeloTablaAsistencia(self)
        self._proxy_planilla = ProxyTablaFiltrable(self)
        self._proxy_planilla.setSourceModel(self._modelo_planilla)

        self._stack_planilla = QStackedWidget(tab)

        self._tabla_planilla = QTableView(self._stack_planilla)
        self._tabla_planilla.setModel(self._proxy_planilla)
        self._tabla_planilla.setAlternatingRowColors(True)
        self._tabla_planilla.setSortingEnabled(True)
        self._tabla_planilla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._tabla_planilla.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._tabla_planilla.setEditTriggers(
            QAbstractItemView.EditTrigger.SelectedClicked
            | QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self._tabla_planilla.verticalHeader().setVisible(False)
        self._tabla_planilla.verticalHeader().setDefaultSectionSize(38)

        encabezado = self._tabla_planilla.horizontalHeader()
        encabezado.setHighlightSections(False)
        encabezado.setStretchLastSection(True)
        encabezado.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        self._delegado_asistencia = DelegadoComboEstadoAsistencia(self._tabla_planilla)
        self._tabla_planilla.setItemDelegateForColumn(
            ModeloTablaAsistencia.COL_ESTADO,
            self._delegado_asistencia,
        )

        # Estado vacío de planilla
        vacio = QFrame(self._stack_planilla)
        vacio.setObjectName("tarjetaContenido")
        layout_vacio = QVBoxLayout(vacio)
        layout_vacio.setContentsMargins(24, 36, 24, 36)
        lbl_vacio = QLabel(
            "No hay estudiantes activos que coincidan en esta sección.",
            vacio,
        )
        lbl_vacio.setObjectName("textoSecundario")
        lbl_vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_vacio.addStretch(1)
        layout_vacio.addWidget(lbl_vacio)
        layout_vacio.addStretch(1)

        self._stack_planilla.addWidget(self._tabla_planilla)
        self._stack_planilla.addWidget(vacio)
        layout.addWidget(self._stack_planilla, 1)

        # Resumen en vivo + indicación de captura
        pie = QFrame(tab)
        pie.setObjectName("tarjetaContenido")
        layout_pie = QHBoxLayout(pie)
        layout_pie.setContentsMargins(14, 10, 14, 10)
        self._lbl_resumen_planilla = QLabel("Resumen: sin registros", pie)
        self._lbl_resumen_planilla.setObjectName("etiquetaCampo")
        lbl_ayuda = QLabel(
            "Haz clic en Estado para cambiar con lista desplegable o escribe en Observación.",
            pie,
        )
        lbl_ayuda.setObjectName("textoSecundario")
        layout_pie.addWidget(self._lbl_resumen_planilla)
        layout_pie.addStretch(1)
        layout_pie.addWidget(lbl_ayuda)
        layout.addWidget(pie)

        self._modelo_planilla.dataChanged.connect(lambda *_: self._actualizar_resumen())
        self._modelo_planilla.modelReset.connect(self._actualizar_estado_vacio_planilla)

        self._tabs.addTab(
            tab,
            qta.icon("fa5s.clipboard-check", color="#14213D"),
            "Registro diario",
        )

    def _construir_tab_historial(self) -> None:
        tab = QWidget(self._tabs)
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        lbl = QLabel("Historial de asistencia por sección y fecha", tab)
        lbl.setObjectName("tituloSeccion")
        layout.addWidget(lbl)

        self._tabla_historial = TablaBase(
            columnas=[
                ("fecha", "Fecha"),
                ("seccion", "Sección"),
                ("documento", "Documento"),
                ("estudiante", "Estudiante"),
                ("estado", "Estado"),
                ("observacion", "Observación"),
            ],
            columnas_estado={"estado"},
            placeholder_busqueda="Buscar por estudiante, cédula u observación...",
            mensaje_vacio="No hay registros de asistencia que coincidan con los filtros.",
            parent=tab,
        )
        self._combo_filtro_seccion = self._tabla_historial.agregar_filtro_combo(
            "seccion",
            "Todas las secciones",
            [],
        )
        self._tabla_historial.agregar_filtro_combo(
            "estado",
            "Todos los estados",
            ESTADOS_ASISTENCIA,
        )
        self._combo_filtro_fecha = self._tabla_historial.agregar_filtro_combo(
            "fecha",
            "Todas las fechas",
            [],
        )

        layout.addWidget(self._tabla_historial, 1)
        self._tabs.addTab(
            tab,
            qta.icon("fa5s.history", color="#14213D"),
            "Historial",
        )

    def refrescar(self) -> None:
        """Recarga secciones disponibles, planilla actual e historial."""
        id_anterior = self._combo_seccion.currentData()
        self._combo_seccion.blockSignals(True)
        self._combo_seccion.clear()
        self._secciones = self._repositorio.listar_secciones_disponibles(self._usuario)
        for sec in self._secciones:
            self._combo_seccion.addItem(f"{sec.nombre} ({sec.grado})", sec.id_seccion)
        if id_anterior is not None:
            idx = self._combo_seccion.findData(id_anterior)
            if idx >= 0:
                self._combo_seccion.setCurrentIndex(idx)
        self._combo_seccion.blockSignals(False)

        self._cargar_planilla_actual()
        self._recargar_historial()

    def _cargar_planilla_actual(self) -> None:
        id_seccion = self._combo_seccion.currentData()
        if id_seccion is None:
            self._modelo_planilla.actualizar_registros([])
            self._actualizar_resumen()
            return
        fecha = self._date_registro.date().toString("yyyy-MM-dd")
        filas = self._repositorio.cargar_planilla_fecha(int(id_seccion), fecha)
        self._modelo_planilla.actualizar_registros(filas)
        self._ajustar_columnas_planilla()
        self._actualizar_resumen()
        self._actualizar_estado_vacio_planilla()

    def _ajustar_columnas_planilla(self) -> None:
        self._tabla_planilla.resizeColumnsToContents()
        encabezado = self._tabla_planilla.horizontalHeader()
        anchos_min = {0: 140, 1: 230, 2: 140, 3: 240}
        for col, minimo in anchos_min.items():
            encabezado.resizeSection(col, max(encabezado.sectionSize(col) + 16, minimo))

    def _filtrar_planilla(self, texto: str) -> None:
        self._proxy_planilla.establecer_busqueda(texto)
        self._actualizar_estado_vacio_planilla()

    def _actualizar_estado_vacio_planilla(self) -> None:
        self._stack_planilla.setCurrentIndex(
            0 if self._proxy_planilla.rowCount() > 0 else 1
        )

    def _actualizar_resumen(self) -> None:
        registros = self._modelo_planilla.obtener_registros()
        conteos = {estado: 0 for estado in ESTADOS_ASISTENCIA}
        for reg in registros:
            est = str(reg.get("estado", ""))
            if est in conteos:
                conteos[est] += 1
        texto = " | ".join(f"{est}: {conteos[est]}" for est in ESTADOS_ASISTENCIA)
        self._lbl_resumen_planilla.setText(f"Total: {len(registros)} — {texto}")

    def _marcar_todos_presente(self) -> None:
        if self._modelo_planilla.rowCount() == 0:
            mostrar_toast(self.window(), "No hay estudiantes en la planilla actual.", nivel="alerta")
            return
        self._modelo_planilla.marcar_todos("Presente")
        self._actualizar_resumen()
        mostrar_toast(self.window(), "Todos los estudiantes marcados como Presente.", nivel="info")

    def _guardar_planilla(self) -> None:
        id_seccion = self._combo_seccion.currentData()
        if id_seccion is None:
            mostrar_toast(self.window(), "Selecciona una sección primero.", nivel="alerta")
            return
        fecha = self._date_registro.date().toString("yyyy-MM-dd")
        registros = self._modelo_planilla.obtener_registros()
        cantidad, error = self._repositorio.guardar_planilla_fecha(
            int(id_seccion),
            fecha,
            registros,
        )
        if error is not None:
            mostrar_toast(self.window(), error, nivel="error")
            return
        self._recargar_historial()
        mostrar_toast(
            self.window(),
            f"Asistencia guardada en memoria ({cantidad} registros para {fecha}).",
            nivel="info",
        )

    def _recargar_historial(self) -> None:
        historial = self._repositorio.listar_historial(self._usuario)

        # Actualizar opciones dinámicas de filtros conservando selección previa si existe
        sec_actual = self._combo_filtro_seccion.currentData()
        self._combo_filtro_seccion.blockSignals(True)
        self._combo_filtro_seccion.clear()
        self._combo_filtro_seccion.addItem("Todas las secciones", "")
        for sec in self._secciones:
            self._combo_filtro_seccion.addItem(sec.nombre, sec.nombre)
        if sec_actual:
            idx = self._combo_filtro_seccion.findData(sec_actual)
            if idx >= 0:
                self._combo_filtro_seccion.setCurrentIndex(idx)
        self._combo_filtro_seccion.blockSignals(False)

        fechas_unicas = sorted({str(h["fecha"]) for h in historial}, reverse=True)
        fecha_actual = self._combo_filtro_fecha.currentData()
        self._combo_filtro_fecha.blockSignals(True)
        self._combo_filtro_fecha.clear()
        self._combo_filtro_fecha.addItem("Todas las fechas", "")
        for f in fechas_unicas:
            self._combo_filtro_fecha.addItem(f, f)
        if fecha_actual:
            idx_f = self._combo_filtro_fecha.findData(fecha_actual)
            if idx_f >= 0:
                self._combo_filtro_fecha.setCurrentIndex(idx_f)
        self._combo_filtro_fecha.blockSignals(False)

        self._tabla_historial.establecer_registros(historial)
