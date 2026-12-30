"""Delegados visuales para estados redondeados, combo de asistencia e iniciales."""

import qtawesome as qta
from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import QComboBox, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QWidget

from datos.modelos import ESTADOS_ASISTENCIA

# (icono_qtawesome, color_texto, color_fondo, color_borde)
ESTILOS_ESTADO: dict[str, tuple[str, str, str, str]] = {
    "Activo": ("fa5s.check-circle", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Activa": ("fa5s.check-circle", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Presente": ("fa5s.check-circle", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Publicado": ("fa5s.bullhorn", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Resuelta": ("fa5s.check-double", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Cerrada": ("fa5s.lock", "#103058", "#EBF4FF", "#C9DDF6"),
    "Justificado": ("fa5s.file-alt", "#103058", "#EBF4FF", "#C9DDF6"),
    "En revisión": ("fa5s.clock", "#5B3CC4", "#EFEAFF", "#D8CCFA"),
    "Retardo": ("fa5s.clock", "#B45309", "#FDF3E1", "#F3D9A6"),
    "Borrador": ("fa5s.pen", "#B45309", "#FDF3E1", "#F3D9A6"),
    "Pendiente": ("fa5s.hourglass-half", "#B45309", "#FDF3E1", "#F3D9A6"),
    "Simulado": ("fa5s.flask", "#5B3CC4", "#EFEAFF", "#D8CCFA"),
    "Exitoso": ("fa5s.check-circle", "#0E7888", "#E6F6EC", "#BCE6CC"),
    "Restaurado": ("fa5s.history", "#103058", "#EBF4FF", "#C9DDF6"),
    "Error": ("fa5s.times-circle", "#B91C1C", "#FEE2E2", "#FCA5A5"),
    "Abierta": ("fa5s.exclamation-circle", "#B91C1C", "#FEE2E2", "#FCA5A5"),
    "Ausente": ("fa5s.times-circle", "#B91C1C", "#FEE2E2", "#FCA5A5"),
    "Suspendido": ("fa5s.ban", "#B91C1C", "#FEE2E2", "#FCA5A5"),
    "Inactivo": ("fa5s.minus-circle", "#475569", "#F1F5F9", "#CBD5E1"),
    "Retirada": ("fa5s.minus-circle", "#475569", "#F1F5F9", "#CBD5E1"),
}

_COLORES_AVATAR: tuple[tuple[str, str], ...] = (
    ("#EBF4FF", "#103058"),
    ("#EFEAFF", "#5B3CC4"),
    ("#E6F6EC", "#0E7888"),
    ("#FDF3E1", "#B45309"),
)


class DelegadoEstado(QStyledItemDelegate):
    """Dibuja una etiqueta redondeada (icono + texto + color) dentro de QTableView."""

    def paint(
        self,
        painter: QPainter | None,
        option: QStyleOptionViewItem,
        index,
    ) -> None:
        if painter is None:
            return
        texto = str(index.data(Qt.ItemDataRole.DisplayRole) or "").strip()
        estilo = ESTILOS_ESTADO.get(texto)
        if estilo is None:
            super().paint(painter, option, index)
            return

        icono_nombre, hex_texto, hex_fondo, hex_borde = estilo
        painter.save()

        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif option.features & QStyleOptionViewItem.ViewItemFeature.Alternate:
            painter.fillRect(option.rect, option.palette.alternateBase())
        else:
            painter.fillRect(option.rect, option.palette.base())

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        metricas = QFontMetrics(option.font)
        ancho_texto = metricas.horizontalAdvance(texto)
        tam_icono = 12
        pad_x = 10
        espacio = 6
        ancho_pill = min(
            option.rect.width() - 10,
            pad_x * 2 + tam_icono + espacio + ancho_texto,
        )
        alto_pill = min(option.rect.height() - 8, 25)
        x_pill = option.rect.x() + (option.rect.width() - ancho_pill) // 2
        y_pill = option.rect.y() + (option.rect.height() - alto_pill) // 2
        rect_pill = QRect(x_pill, y_pill, ancho_pill, alto_pill)

        painter.setBrush(QColor(hex_fondo))
        painter.setPen(QPen(QColor(hex_borde), 1))
        painter.drawRoundedRect(rect_pill, 12, 12)

        pixmap = qta.icon(icono_nombre, color=hex_texto).pixmap(tam_icono, tam_icono)
        y_icono = rect_pill.y() + (rect_pill.height() - tam_icono) // 2
        painter.drawPixmap(rect_pill.x() + pad_x, y_icono, pixmap)

        painter.setPen(QColor(hex_texto))
        rect_texto = QRect(
            rect_pill.x() + pad_x + tam_icono + espacio,
            rect_pill.y(),
            max(10, rect_pill.width() - (pad_x * 2 + tam_icono + espacio)),
            rect_pill.height(),
        )
        painter.drawText(
            rect_texto,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            texto,
        )
        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        base = super().sizeHint(option, index)
        return QSize(max(base.width(), 126), max(base.height(), 36))


class DelegadoIniciales(QStyledItemDelegate):
    """Dibuja un círculo de iniciales sin fotos junto al texto principal."""

    def paint(
        self,
        painter: QPainter | None,
        option: QStyleOptionViewItem,
        index,
    ) -> None:
        if painter is None:
            return
        texto = str(index.data(Qt.ItemDataRole.DisplayRole) or "").strip()
        if not texto:
            super().paint(painter, option, index)
            return

        painter.save()
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif option.features & QStyleOptionViewItem.ViewItemFeature.Alternate:
            painter.fillRect(option.rect, option.palette.alternateBase())
        else:
            painter.fillRect(option.rect, option.palette.base())

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        partes = [p for p in texto.split() if p]
        iniciales = (
            f"{partes[0][0]}{partes[-1][0]}".upper()
            if len(partes) > 1
            else partes[0][:2].upper()
        )
        fondo_hex, texto_hex = _COLORES_AVATAR[index.row() % len(_COLORES_AVATAR)]

        diam = 26
        x_av = option.rect.x() + 8
        y_av = option.rect.y() + (option.rect.height() - diam) // 2
        rect_av = QRect(x_av, y_av, diam, diam)

        painter.setBrush(QColor(fondo_hex))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(rect_av)

        fuente_av = QFont(option.font)
        fuente_av.setPointSize(8)
        fuente_av.setBold(True)
        painter.setFont(fuente_av)
        painter.setPen(QColor(texto_hex))
        painter.drawText(rect_av, Qt.AlignmentFlag.AlignCenter, iniciales)

        painter.setFont(option.font)
        painter.setPen(QColor("#16202E"))
        rect_txt = QRect(
            x_av + diam + 8,
            option.rect.y(),
            max(20, option.rect.width() - (diam + 20)),
            option.rect.height(),
        )
        elided = QFontMetrics(option.font).elidedText(
            texto,
            Qt.TextElideMode.ElideRight,
            rect_txt.width(),
        )
        painter.drawText(
            rect_txt,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            elided,
        )
        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        base = super().sizeHint(option, index)
        return QSize(max(base.width(), 170), max(base.height(), 38))


class DelegadoComboEstadoAsistencia(DelegadoEstado):
    """Permite seleccionar el estado de asistencia con QComboBox sin salir de la tabla."""

    def createEditor(
        self,
        parent: QWidget | None,
        option: QStyleOptionViewItem,
        index,
    ) -> QWidget:
        combo = QComboBox(parent)
        combo.addItems(ESTADOS_ASISTENCIA)
        return combo

    def setEditorData(self, editor: QWidget | None, index) -> None:
        if isinstance(editor, QComboBox):
            actual = str(index.data(Qt.ItemDataRole.DisplayRole) or "Presente")
            pos = editor.findText(actual)
            editor.setCurrentIndex(pos if pos >= 0 else 0)

    def setModelData(self, editor: QWidget | None, model, index) -> None:
        if isinstance(editor, QComboBox) and model is not None:
            model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)

    def updateEditorGeometry(
        self,
        editor: QWidget | None,
        option: QStyleOptionViewItem,
        index,
    ) -> None:
        if editor is not None:
            editor.setGeometry(option.rect)
