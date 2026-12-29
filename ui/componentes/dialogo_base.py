"""Base para diálogos modales con animación de entrada y banner de error."""

import qtawesome as qta
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.animaciones import animar_aparicion_widget


class DialogoBase(QDialog):
    """Diálogo institucional reutilizable para altas y ediciones."""

    def __init__(
        self,
        titulo: str,
        subtitulo: str = "",
        texto_guardar: str = "Guardar",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("fondoApp")
        self.setWindowTitle(titulo)
        self.setModal(True)
        self.setMinimumWidth(460)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(20, 20, 20, 18)
        raiz.setSpacing(12)

        lbl_titulo = QLabel(titulo, self)
        lbl_titulo.setObjectName("tituloSeccion")
        raiz.addWidget(lbl_titulo)

        if subtitulo:
            lbl_sub = QLabel(subtitulo, self)
            lbl_sub.setObjectName("textoSecundario")
            lbl_sub.setWordWrap(True)
            raiz.addWidget(lbl_sub)

        self._banner_error = QFrame(self)
        self._banner_error.setObjectName("bannerEstado")
        self._banner_error.setProperty("estado", "error")
        self._banner_error.setVisible(False)
        layout_err = QHBoxLayout(self._banner_error)
        layout_err.setContentsMargins(10, 8, 10, 8)
        layout_err.setSpacing(8)
        icono_err = QLabel(self._banner_error)
        icono_err.setPixmap(qta.icon("fa5s.exclamation-circle", color="#B91C1C").pixmap(15, 15))
        self._lbl_error = QLabel("", self._banner_error)
        self._lbl_error.setObjectName("textoBanner")
        self._lbl_error.setProperty("estado", "error")
        self._lbl_error.setWordWrap(True)
        layout_err.addWidget(icono_err)
        layout_err.addWidget(self._lbl_error, 1)
        raiz.addWidget(self._banner_error)

        self._tarjeta_cuerpo = QFrame(self)
        self._tarjeta_cuerpo.setObjectName("tarjetaContenido")
        self._layout_cuerpo = QVBoxLayout(self._tarjeta_cuerpo)
        self._layout_cuerpo.setContentsMargins(18, 16, 18, 16)
        self._layout_cuerpo.setSpacing(10)
        raiz.addWidget(self._tarjeta_cuerpo)

        fila_botones = QHBoxLayout()
        fila_botones.addStretch(1)

        self._btn_cancelar = QPushButton("Cancelar", self)
        self._btn_cancelar.setProperty("tipo", "secundario")
        self._btn_cancelar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_cancelar.clicked.connect(self.reject)

        self._btn_guardar = QPushButton(f"  {texto_guardar}", self)
        self._btn_guardar.setProperty("tipo", "primario")
        self._btn_guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_guardar.setIcon(qta.icon("fa5s.save", color="#FFFFFF"))
        self._btn_guardar.setDefault(True)
        self._btn_guardar.clicked.connect(self._al_aceptar)

        fila_botones.addWidget(self._btn_cancelar)
        fila_botones.addWidget(self._btn_guardar)
        raiz.addLayout(fila_botones)

    @property
    def cuerpo(self) -> QVBoxLayout:
        """Contenedor donde las subclases agregan sus campos."""
        return self._layout_cuerpo

    def mostrar_error(self, mensaje: str) -> None:
        """Muestra un mensaje de validación inline dentro del diálogo."""
        self._lbl_error.setText(mensaje)
        self._banner_error.setVisible(True)

    def ocultar_error(self) -> None:
        """Oculta el banner de error."""
        self._banner_error.setVisible(False)

    def _al_aceptar(self) -> None:
        self.accept()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        animar_aparicion_widget(self, duracion_ms=200)
