"""Campo compuesto de cédula con selector de tipo (V / E / CE) y número."""

import re

from PyQt6.QtCore import QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QWidget

_PATRON_PREFIJO_NUM = re.compile(r"^(CE|V|E)[-\s]*(\d+)$", re.IGNORECASE)


class CampoCedula(QWidget):
    """Selector de tipo de documento (V / E y opcional CE) junto a entrada numérica."""

    def __init__(
        self,
        permitir_escolar: bool = False,
        placeholder_numero: str = "12345678",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._permitir_escolar = permitir_escolar

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._combo = QComboBox(self)
        self._combo.addItem("V", "V")
        self._combo.setItemData(0, "Venezolano (V)", 3)
        self._combo.addItem("E", "E")
        self._combo.setItemData(1, "Extranjero (E)", 3)
        if permitir_escolar:
            self._combo.addItem("CE", "CE")
            self._combo.setItemData(2, "Cédula escolar (CE)", 3)
        self._combo.setFixedWidth(68 if permitir_escolar else 60)

        self._input = QLineEdit(self)
        self._input.setPlaceholderText(placeholder_numero)
        self._input.setClearButtonEnabled(True)
        max_digitos = 14 if permitir_escolar else 9
        self._input.setMaxLength(max_digitos)
        self._input.setValidator(
            QRegularExpressionValidator(QRegularExpression(rf"^\d{{0,{max_digitos}}}$"), self._input)
        )

        layout.addWidget(self._combo)
        layout.addWidget(self._input, 1)
        self.setFocusProxy(self._input)

    def valor(self) -> str:
        """Devuelve el documento formateado (ej. V-12345678) o vacío si no hay número."""
        numero = self._input.text().strip()
        if not numero:
            return ""
        prefijo = str(self._combo.currentData() or self._combo.currentText())
        return f"{prefijo}-{numero}"

    def text(self) -> str:
        """Alias compatible con QLineEdit."""
        return self.valor()

    def establecer_valor(self, documento: str) -> None:
        """Separa prefijo y dígitos al cargar un documento existente."""
        limpio = documento.strip().upper()
        if not limpio:
            self.limpiar()
            return
        coincidencia = _PATRON_PREFIJO_NUM.match(limpio)
        if coincidencia:
            prefijo, digitos = coincidencia.group(1).upper(), coincidencia.group(2)
            idx = self._combo.findData(prefijo)
            if idx >= 0:
                self._combo.setCurrentIndex(idx)
            self._input.setText(digitos)
            return
        solo_digitos = re.sub(r"\D", "", limpio)
        self._combo.setCurrentIndex(0)
        self._input.setText(solo_digitos)

    def setText(self, documento: str) -> None:
        """Alias compatible con QLineEdit."""
        self.establecer_valor(documento)

    def limpiar(self) -> None:
        """Restablece el selector a V y vacía el campo numérico."""
        self._combo.setCurrentIndex(0)
        self._input.clear()

    def clear(self) -> None:
        """Alias compatible con QLineEdit."""
        self.limpiar()

    @property
    def combo_tipo(self) -> QComboBox:
        """Expone el selector de tipo para pruebas."""
        return self._combo

    @property
    def campo_numero(self) -> QLineEdit:
        """Expone el campo numérico para pruebas."""
        return self._input
