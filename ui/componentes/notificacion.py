"""Notificación flotante no bloqueante para retroalimentación al usuario."""

import qtawesome as qta
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from ui.animaciones import animar_aparicion_widget, animar_desvanecimiento_salida


class NotificacionToast(QFrame):
    """Aviso breve superpuesto en la esquina inferior derecha de la ventana."""

    def __init__(
        self,
        parent: QWidget,
        mensaje: str,
        nivel: str = "info",
        duracion_ms: int = 3200,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("notificacionToast")
        self.setProperty("nivel", nivel)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        icono_nombre = {
            "info": "fa5s.check-circle",
            "alerta": "fa5s.exclamation-triangle",
            "error": "fa5s.times-circle",
        }.get(nivel, "fa5s.info-circle")
        icono_color = {
            "info": "#99F6E4",
            "alerta": "#FCD34D",
            "error": "#FCA5A5",
        }.get(nivel, "#FFFFFF")

        etiqueta_icono = QLabel(self)
        etiqueta_icono.setPixmap(qta.icon(icono_nombre, color=icono_color).pixmap(16, 16))

        etiqueta_texto = QLabel(mensaje, self)
        etiqueta_texto.setObjectName("textoToast")
        etiqueta_texto.setWordWrap(True)
        etiqueta_texto.setMaximumWidth(360)

        layout.addWidget(etiqueta_icono)
        layout.addWidget(etiqueta_texto)

        self.adjustSize()
        self._reposicionar()
        self.show()
        self.raise_()

        animar_aparicion_widget(self)
        QTimer.singleShot(duracion_ms, self._cerrar_suavemente)

    def _reposicionar(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margen = 20
        x = max(margen, parent.width() - self.width() - margen)
        y = max(margen, parent.height() - self.height() - margen)
        self.move(x, y)

    def _cerrar_suavemente(self) -> None:
        if not self.isVisible():
            return
        animar_desvanecimiento_salida(self, self.close)


def mostrar_toast(
    parent: QWidget,
    mensaje: str,
    nivel: str = "info",
    duracion_ms: int = 3200,
) -> NotificacionToast:
    """Muestra una notificación flotante sobre el widget padre."""
    return NotificacionToast(parent, mensaje=mensaje, nivel=nivel, duracion_ms=duracion_ms)
