"""Componente de tabla limpia con búsqueda, filtros en píldora y estado vacío."""

from typing import Any

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from datos.modelos_tabla import ModeloTablaRegistros, ProxyTablaFiltrable, ROL_DATO_CRUDO
from ui.componentes.delegado_estado import DelegadoEstado, DelegadoIniciales


class TablaBase(QWidget):
    """Encapsula QTableView + QAbstractTableModel + QSortFilterProxyModel."""

    fila_seleccionada = pyqtSignal(object)
    fila_doble_clic = pyqtSignal(object)

    def __init__(
        self,
        columnas: list[tuple[str, str]],
        columnas_estado: set[str] | None = None,
        columnas_iniciales: set[str] | None = None,
        placeholder_busqueda: str = "Buscar en la tabla...",
        mensaje_vacio: str = "No se encontraron registros que coincidan con la búsqueda o filtros.",
        mostrar_barra_filtros: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._columnas = columnas
        self._columnas_estado = columnas_estado or set()
        self._columnas_iniciales = columnas_iniciales or set()
        self._combos_filtro: dict[int, QComboBox] = {}

        self._modelo = ModeloTablaRegistros(
            columnas=columnas,
            registros=[],
            columnas_estado=self._columnas_estado,
            parent=self,
        )
        self._proxy = ProxyTablaFiltrable(self)
        self._proxy.setSourceModel(self._modelo)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._barra_filtros = QWidget(self)
        self._layout_filtros = QHBoxLayout(self._barra_filtros)
        self._layout_filtros.setContentsMargins(0, 0, 0, 0)
        self._layout_filtros.setSpacing(8)

        self._input_busqueda = QLineEdit(self._barra_filtros)
        self._input_busqueda.setObjectName("buscadorPildora")
        self._input_busqueda.setPlaceholderText(placeholder_busqueda)
        self._input_busqueda.setClearButtonEnabled(True)
        self._input_busqueda.textChanged.connect(self._al_cambiar_busqueda)
        self._layout_filtros.addWidget(self._input_busqueda, 1)

        self._btn_limpiar = QPushButton("  Limpiar", self._barra_filtros)
        self._btn_limpiar.setProperty("tipo", "secundario")
        self._btn_limpiar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_limpiar.setIcon(qta.icon("fa5s.eraser", color="#103058"))
        self._btn_limpiar.clicked.connect(self.limpiar_filtros)
        self._layout_filtros.addWidget(self._btn_limpiar)

        self._barra_filtros.setVisible(mostrar_barra_filtros)
        layout.addWidget(self._barra_filtros)

        self._stack = QStackedWidget(self)
        self._tabla = QTableView(self._stack)
        self._tabla.setModel(self._proxy)
        self._tabla.setAlternatingRowColors(True)
        self._tabla.setSortingEnabled(True)
        self._tabla.setShowGrid(False)
        self._tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._tabla.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabla.setWordWrap(False)
        self._tabla.verticalHeader().setVisible(False)
        self._tabla.verticalHeader().setDefaultSectionSize(42)

        encabezado = self._tabla.horizontalHeader()
        encabezado.setHighlightSections(False)
        encabezado.setStretchLastSection(True)
        encabezado.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        encabezado.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._delegado_estado = DelegadoEstado(self._tabla)
        self._delegado_iniciales = DelegadoIniciales(self._tabla)
        for indice, (clave, _titulo) in enumerate(self._columnas):
            if clave in self._columnas_estado:
                self._tabla.setItemDelegateForColumn(indice, self._delegado_estado)
            elif clave in self._columnas_iniciales:
                self._tabla.setItemDelegateForColumn(indice, self._delegado_iniciales)

        self._tabla.selectionModel().selectionChanged.connect(self._al_cambiar_seleccion)
        self._tabla.doubleClicked.connect(self._al_doble_clic)

        # Vista de estado vacío
        panel_vacio = QFrame(self._stack)
        panel_vacio.setObjectName("tarjetaContenido")
        layout_vacio = QVBoxLayout(panel_vacio)
        layout_vacio.setContentsMargins(24, 36, 24, 36)
        layout_vacio.setSpacing(10)

        lbl_icono = QLabel(panel_vacio)
        lbl_icono.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_icono.setPixmap(qta.icon("fa5s.search", color="#64748B").pixmap(32, 32))

        self._lbl_vacio = QLabel(mensaje_vacio, panel_vacio)
        self._lbl_vacio.setObjectName("textoSecundario")
        self._lbl_vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_vacio.setWordWrap(True)

        layout_vacio.addStretch(1)
        layout_vacio.addWidget(lbl_icono)
        layout_vacio.addWidget(self._lbl_vacio)
        layout_vacio.addStretch(1)

        self._stack.addWidget(self._tabla)
        self._stack.addWidget(panel_vacio)
        layout.addWidget(self._stack, 1)

        self._modelo.modelReset.connect(self._actualizar_estado_vacio)
        self._proxy.layoutChanged.connect(self._actualizar_estado_vacio)
        self._proxy.rowsInserted.connect(self._actualizar_estado_vacio)
        self._proxy.rowsRemoved.connect(self._actualizar_estado_vacio)

    def agregar_filtro_combo(
        self,
        clave_columna: str,
        etiqueta_todos: str,
        opciones: list[str] | tuple[str, ...],
    ) -> QComboBox:
        """Agrega un desplegable en forma de píldora sincronizado con una columna."""
        col_idx = next(
            (i for i, (clave, _t) in enumerate(self._columnas) if clave == clave_columna),
            -1,
        )
        combo = QComboBox(self._barra_filtros)
        combo.setObjectName("filtroPildora")
        combo.addItem(etiqueta_todos, "")
        for opcion in opciones:
            combo.addItem(opcion, opcion)

        if col_idx >= 0:
            self._combos_filtro[col_idx] = combo
            combo.currentIndexChanged.connect(
                lambda _idx, c=col_idx, cb=combo: self._al_cambiar_combo(c, cb)
            )
        pos = max(1, self._layout_filtros.count() - 1)
        self._layout_filtros.insertWidget(pos, combo)
        return combo

    def establecer_registros(self, registros: list[dict[str, Any]]) -> None:
        """Actualiza los datos mostrados conservando anchos proporcionados."""
        self._modelo.actualizar_registros(registros)
        self._ajustar_columnas()
        self._actualizar_estado_vacio()

    def enfocar_busqueda(self) -> None:
        """Lleva el foco al buscador de la tabla."""
        self._input_busqueda.setFocus()

    def aplicar_busqueda_externa(self, texto: str) -> None:
        """Sincroniza el buscador de la tabla desde la barra superior."""
        self._input_busqueda.setText(texto)

    def _ajustar_columnas(self) -> None:
        self._tabla.resizeColumnsToContents()
        encabezado = self._tabla.horizontalHeader()
        for col in range(self._modelo.columnCount()):
            ancho = max(encabezado.sectionSize(col) + 20, 115)
            encabezado.resizeSection(col, min(ancho, 320))

    def _al_cambiar_busqueda(self, texto: str) -> None:
        self._proxy.establecer_busqueda(texto)
        self._actualizar_estado_vacio()

    def _al_cambiar_combo(self, columna: int, combo: QComboBox) -> None:
        valor = str(combo.currentData() or "")
        self._proxy.establecer_filtro_columna(columna, valor)
        self._actualizar_estado_vacio()

    def limpiar_filtros(self) -> None:
        """Restablece la barra de búsqueda y todos los combos de filtro."""
        self._input_busqueda.blockSignals(True)
        self._input_busqueda.clear()
        self._input_busqueda.blockSignals(False)
        for combo in self._combos_filtro.values():
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self._proxy.limpiar_filtros()
        self._actualizar_estado_vacio()

    def _actualizar_estado_vacio(self) -> None:
        hay_filas = self._proxy.rowCount() > 0
        self._stack.setCurrentIndex(0 if hay_filas else 1)

    def _al_cambiar_seleccion(self) -> None:
        self.fila_seleccionada.emit(self.registro_seleccionado())

    def _al_doble_clic(self, index) -> None:
        if not index.isValid():
            return
        registro = index.data(ROL_DATO_CRUDO)
        if registro is not None:
            self.fila_doble_clic.emit(registro)

    def registro_seleccionado(self) -> dict[str, Any] | None:
        """Retorna el diccionario de la fila actualmente seleccionada."""
        seleccion = self._tabla.selectionModel().selectedRows()
        if not seleccion:
            return None
        return seleccion[0].data(ROL_DATO_CRUDO)

    def registros_visibles(self) -> list[dict[str, Any]]:
        """Retorna las filas visibles respetando búsqueda, filtros y orden actual."""
        filas: list[dict[str, Any]] = []
        for fila in range(self._proxy.rowCount()):
            dato = self._proxy.index(fila, 0).data(ROL_DATO_CRUDO)
            if isinstance(dato, dict):
                filas.append(dato)
        return filas

    @property
    def tabla(self) -> QTableView:
        return self._tabla

    @property
    def modelo_fuente(self) -> ModeloTablaRegistros:
        return self._modelo

    @property
    def proxy(self) -> ProxyTablaFiltrable:
        return self._proxy
