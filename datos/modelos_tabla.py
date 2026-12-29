"""Modelos QAbstractTableModel y QSortFilterProxyModel reutilizables."""

from typing import Any

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt


ROL_DATO_CRUDO = Qt.ItemDataRole.UserRole + 1
ROL_ORDEN = Qt.ItemDataRole.UserRole + 2


class ModeloTablaRegistros(QAbstractTableModel):
    """Modelo tabular genérico respaldado por listas de diccionarios."""

    def __init__(
        self,
        columnas: list[tuple[str, str]],
        registros: list[dict[str, Any]] | None = None,
        columnas_estado: set[str] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._columnas = columnas
        self._registros: list[dict[str, Any]] = registros or []
        self._columnas_estado = columnas_estado or set()

    def actualizar_registros(self, registros: list[dict[str, Any]]) -> None:
        """Reemplaza el conjunto de filas notificando a la vista de forma segura."""
        self.beginResetModel()
        self._registros = list(registros)
        self.endResetModel()

    def registro_en(self, fila: int) -> dict[str, Any] | None:
        """Devuelve el diccionario original correspondiente a la fila."""
        if 0 <= fila < len(self._registros):
            return self._registros[fila]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._registros)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._columnas)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal and 0 <= section < len(self._columnas):
            return self._columnas[section][1]
        if orientation == Qt.Orientation.Vertical:
            return section + 1
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        fila = index.row()
        col = index.column()
        if not (0 <= fila < len(self._registros)) or not (0 <= col < len(self._columnas)):
            return None

        clave = self._columnas[col][0]
        valor = self._registros[fila].get(clave, "")

        if role == Qt.ItemDataRole.DisplayRole:
            return str(valor)
        if role == ROL_DATO_CRUDO:
            return self._registros[fila]
        if role == ROL_ORDEN:
            return valor
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if isinstance(valor, (int, float)) or clave in self._columnas_estado:
                return int(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.ToolTipRole:
            return str(valor)
        return None


class ProxyTablaFiltrable(QSortFilterProxyModel):
    """Proxy que combina búsqueda de texto, filtros por columna y ordenamiento."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._texto_busqueda = ""
        self._filtros_columna: dict[int, str] = {}
        self.setSortRole(ROL_ORDEN)
        self.setDynamicSortFilter(True)

    def establecer_busqueda(self, texto: str) -> None:
        """Filtra filas que contengan el texto en cualquiera de sus columnas."""
        self._texto_busqueda = texto.strip().lower()
        self.invalidateFilter()

    def establecer_filtro_columna(self, columna: int, valor: str) -> None:
        """Aplica filtro exacto por columna (cadena vacía desactiva el filtro)."""
        limpio = valor.strip()
        if not limpio:
            self._filtros_columna.pop(columna, None)
        else:
            self._filtros_columna[columna] = limpio
        self.invalidateFilter()

    def limpiar_filtros(self) -> None:
        """Elimina la búsqueda textual y todos los filtros de columna."""
        self._texto_busqueda = ""
        self._filtros_columna.clear()
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        modelo = self.sourceModel()
        if modelo is None:
            return True

        for col, esperado in self._filtros_columna.items():
            idx = modelo.index(source_row, col, source_parent)
            valor = str(modelo.data(idx, Qt.ItemDataRole.DisplayRole) or "")
            if valor != esperado:
                return False

        if self._texto_busqueda:
            for col in range(modelo.columnCount(source_parent)):
                idx = modelo.index(source_row, col, source_parent)
                valor = str(modelo.data(idx, Qt.ItemDataRole.DisplayRole) or "").lower()
                if self._texto_busqueda in valor:
                    return True
            return False

        return True


class ModeloTablaAsistencia(ModeloTablaRegistros):
    """Modelo editable para capturar estado y observación por estudiante sin fricción."""

    COL_ESTADO = 2
    COL_OBSERVACION = 3

    def __init__(self, parent=None) -> None:
        super().__init__(
            columnas=[
                ("documento", "Documento"),
                ("nombre", "Estudiante"),
                ("estado", "Estado"),
                ("observacion", "Observación"),
            ],
            registros=[],
            columnas_estado={"estado"},
            parent=parent,
        )

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        base = super().flags(index)
        if not index.isValid():
            return base
        if index.column() in (self.COL_ESTADO, self.COL_OBSERVACION):
            return base | Qt.ItemFlag.ItemIsEditable
        return base

    def setData(
        self,
        index: QModelIndex,
        value: Any,
        role: int = Qt.ItemDataRole.EditRole,
    ) -> bool:
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        fila = index.row()
        col = index.column()
        if not (0 <= fila < len(self._registros)):
            return False

        if col == self.COL_ESTADO:
            self._registros[fila]["estado"] = str(value).strip()
        elif col == self.COL_OBSERVACION:
            self._registros[fila]["observacion"] = str(value)
        else:
            return False

        self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, role])
        return True

    def marcar_todos(self, estado: str) -> None:
        """Asigna un mismo estado a todos los estudiantes cargados."""
        if not self._registros:
            return
        for reg in self._registros:
            reg["estado"] = estado
        top_left = self.index(0, self.COL_ESTADO)
        bottom_right = self.index(len(self._registros) - 1, self.COL_ESTADO)
        self.dataChanged.emit(top_left, bottom_right, [Qt.ItemDataRole.DisplayRole])

    def obtener_registros(self) -> list[dict[str, Any]]:
        """Devuelve una copia de los registros editados en pantalla."""
        return [dict(r) for r in self._registros]
