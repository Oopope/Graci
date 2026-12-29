"""Tarjeta pastel reutilizable del Panel con respuesta animada y acción al clic."""

import qtawesome as qta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent, QMouseEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.animaciones import instalar_animacion_hover


class TarjetaMetrica(QFrame):
    """Tarjeta pastel (lila, verde, crema) con icono, cifra, detalle y píldora."""

    clicked = pyqtSignal()

    def __init__(
        self,
        titulo: str,
        valor: str,
        detalle: str,
        nombre_icono: str,
        acento: str = "verde",
        pildora: str = "Ver detalle",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("tarjetaMetrica")
        self.setProperty("acento", acento)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        instalar_animacion_hover(self, radio_normal=8.0, radio_hover=20.0)

        color_icono = {
            "lila": "#5B3CC4",
            "verde": "#0E7888",
            "crema": "#B45309",
        }.get(acento, "#103058")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(8)

        self._lbl_titulo = QLabel(titulo, self)
        self._lbl_titulo.setObjectName("tituloTarjetaMetrica")
        self._lbl_titulo.setWordWrap(True)

        fila_icono = QHBoxLayout()
        caja_icono = QFrame(self)
        caja_icono.setObjectName("cajaIconoMetrica")
        caja_icono.setFixedSize(36, 36)
        layout_ico = QVBoxLayout(caja_icono)
        layout_ico.setContentsMargins(0, 0, 0, 0)
        lbl_icono = QLabel(caja_icono)
        lbl_icono.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_icono.setPixmap(qta.icon(nombre_icono, color=color_icono).pixmap(18, 18))
        layout_ico.addWidget(lbl_icono)
        fila_icono.addWidget(caja_icono)
        fila_icono.addStretch(1)

        self._lbl_valor = QLabel(valor, self)
        self._lbl_valor.setObjectName("valorTarjetaMetrica")

        self._lbl_detalle = QLabel(detalle, self)
        self._lbl_detalle.setObjectName("textoSecundario")
        self._lbl_detalle.setWordWrap(True)

        self._lbl_pildora = QLabel(pildora, self)
        self._lbl_pildora.setObjectName("pildoraMetrica")
        self._lbl_pildora.setProperty("acento", acento)
        self._lbl_pildora.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self._lbl_titulo)
        layout.addLayout(fila_icono)
        layout.addWidget(self._lbl_valor)
        layout.addWidget(self._lbl_detalle)
        layout.addStretch(1)
        layout.addWidget(self._lbl_pildora)

    def actualizar_datos(
        self,
        valor: str,
        detalle: str,
        pildora: str | None = None,
    ) -> None:
        """Actualiza cifra, texto descriptivo y píldora inferior."""
        self._lbl_valor.setText(valor)
        self._lbl_detalle.setText(detalle)
        if pildora is not None:
            self._lbl_pildora.setText(pildora)

    def mouseReleaseEvent(self, event: QMouseEvent | None) -> None:
        if event is not None and event.button() == Qt.MouseButton.LeftButton:
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event: QKeyEvent | None) -> None:
        if event is not None and event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
            Qt.Key.Key_Space,
        ):
            self.clicked.emit()
            return
        super().keyPressEvent(event)
