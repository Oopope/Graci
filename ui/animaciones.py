"""Animaciones centralizadas de GRACI (150 a 300 ms, no bloqueantes)."""

from collections.abc import Callable

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QRect,
)
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QStackedWidget,
    QWidget,
)

DURACION_HOVER_MS = 160
DURACION_INDICADOR_MS = 180
DURACION_TRANSICION_MS = 200
DURACION_MENU_MS = 220
DURACION_DIALOGO_MS = 220
DURACION_TOAST_MS = 200


def _asegurar_efecto_opacidad(widget: QWidget) -> QGraphicsOpacityEffect:
    """Reutiliza o crea un QGraphicsOpacityEffect para animar sin bloquear."""
    efecto = widget.graphicsEffect()
    if not isinstance(efecto, QGraphicsOpacityEffect):
        efecto = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(efecto)
    return efecto


def _ancestro_tiene_efecto(widget: QWidget) -> bool:
    """Evita anidar QGraphicsEffect en widgets hijos (previene artefactos en Windows)."""
    padre = widget.parentWidget()
    while padre is not None:
        if padre.graphicsEffect() is not None:
            return True
        padre = padre.parentWidget()
    return False


def _limpiar_efecto_opacidad(widget: QWidget) -> None:
    if isinstance(widget.graphicsEffect(), QGraphicsOpacityEffect):
        widget.setGraphicsEffect(None)
    widget.updateGeometry()
    widget.update()


def animar_transicion_vista(stacked: QStackedWidget, indice: int) -> None:
    """Cambia de pantalla aplicando un desvanecimiento suave de entrada."""
    if indice < 0 or indice >= stacked.count():
        return
    stacked.setCurrentIndex(indice)
    pagina = stacked.currentWidget()
    if pagina is None:
        return

    anim_anterior = getattr(pagina, "_anim_transicion", None)
    if isinstance(anim_anterior, QPropertyAnimation):
        anim_anterior.stop()

    if _ancestro_tiene_efecto(pagina):
        _limpiar_efecto_opacidad(pagina)
        return

    efecto = _asegurar_efecto_opacidad(pagina)
    efecto.setOpacity(0.25)

    anim = QPropertyAnimation(efecto, b"opacity", pagina)
    anim.setDuration(DURACION_TRANSICION_MS)
    anim.setStartValue(0.25)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.finished.connect(lambda w=pagina: _limpiar_efecto_opacidad(w))
    setattr(pagina, "_anim_transicion", anim)
    anim.start()


def animar_plegado_menu(
    panel: QWidget,
    expandir: bool,
    ancho_expandido: int = 244,
    ancho_plegado: int = 70,
) -> QParallelAnimationGroup:
    """Plega o expande suavemente el menú lateral sin congelar el contenido."""
    grupo_anterior = getattr(panel, "_anim_menu", None)
    if isinstance(grupo_anterior, QParallelAnimationGroup):
        grupo_anterior.stop()

    destino = ancho_expandido if expandir else ancho_plegado
    actual = panel.width() if panel.width() > 0 else panel.minimumWidth()

    anim_min = QPropertyAnimation(panel, b"minimumWidth", panel)
    anim_min.setDuration(DURACION_MENU_MS)
    anim_min.setStartValue(actual)
    anim_min.setEndValue(destino)
    anim_min.setEasingCurve(QEasingCurve.Type.OutCubic)

    anim_max = QPropertyAnimation(panel, b"maximumWidth", panel)
    anim_max.setDuration(DURACION_MENU_MS)
    anim_max.setStartValue(actual)
    anim_max.setEndValue(destino)
    anim_max.setEasingCurve(QEasingCurve.Type.OutCubic)

    grupo = QParallelAnimationGroup(panel)
    grupo.addAnimation(anim_min)
    grupo.addAnimation(anim_max)
    setattr(panel, "_anim_menu", grupo)
    grupo.start()
    return grupo


def animar_indicador_menu(
    indicador: QWidget,
    destino_y: int,
    alto: int,
    ancho: int = 4,
    margen_x: int = 4,
) -> QPropertyAnimation:
    """Desplaza el indicador vertical hasta la opción seleccionada."""
    anim_anterior = getattr(indicador, "_anim_indicador", None)
    if isinstance(anim_anterior, QPropertyAnimation):
        anim_anterior.stop()

    inicio = indicador.geometry()
    if inicio.height() <= 0:
        inicio = QRect(margen_x, destino_y, ancho, alto)

    fin = QRect(margen_x, destino_y, ancho, alto)
    anim = QPropertyAnimation(indicador, b"geometry", indicador)
    anim.setDuration(DURACION_INDICADOR_MS)
    anim.setStartValue(inicio)
    anim.setEndValue(fin)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    setattr(indicador, "_anim_indicador", anim)
    anim.start()
    return anim


def animar_aparicion_widget(
    widget: QWidget,
    duracion_ms: int = DURACION_DIALOGO_MS,
) -> QPropertyAnimation | None:
    """Anima la aparición suave y retira el efecto de opacidad al finalizar."""
    anim_anterior = getattr(widget, "_anim_aparicion", None)
    if isinstance(anim_anterior, QPropertyAnimation):
        anim_anterior.stop()

    if _ancestro_tiene_efecto(widget):
        _limpiar_efecto_opacidad(widget)
        return None

    efecto = _asegurar_efecto_opacidad(widget)
    efecto.setOpacity(0.0)

    anim = QPropertyAnimation(efecto, b"opacity", widget)
    anim.setDuration(duracion_ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.finished.connect(lambda w=widget: _limpiar_efecto_opacidad(w))
    setattr(widget, "_anim_aparicion", anim)
    anim.start()
    return anim


def animar_desvanecimiento_salida(
    widget: QWidget,
    al_finalizar: Callable[[], None],
    duracion_ms: int = DURACION_TOAST_MS,
) -> QPropertyAnimation:
    """Desvanece un widget flotante antes de cerrarlo u ocultarlo."""
    efecto = _asegurar_efecto_opacidad(widget)
    anim = QPropertyAnimation(efecto, b"opacity", widget)
    anim.setDuration(duracion_ms)
    anim.setStartValue(efecto.opacity())
    anim.setEndValue(0.0)
    anim.setEasingCurve(QEasingCurve.Type.InCubic)
    anim.finished.connect(al_finalizar)
    setattr(widget, "_anim_salida", anim)
    anim.start()
    return anim


class ControladorHoverSombra(QObject):
    """Aplica respuesta visual con QPropertyAnimation al pasar el cursor."""

    def __init__(
        self,
        objetivo: QWidget,
        radio_normal: float = 8.0,
        radio_hover: float = 20.0,
    ) -> None:
        super().__init__(objetivo)
        self._objetivo = objetivo
        self._radio_normal = radio_normal
        self._radio_hover = radio_hover

        self._sombra = QGraphicsDropShadowEffect(objetivo)
        self._sombra.setColor(QColor(20, 33, 61, 35))
        self._sombra.setOffset(0, 3)
        self._sombra.setBlurRadius(radio_normal)
        objetivo.setGraphicsEffect(self._sombra)

        self._anim = QPropertyAnimation(self._sombra, b"blurRadius", self)
        self._anim.setDuration(DURACION_HOVER_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        objetivo.installEventFilter(self)

    def eventFilter(self, objeto: QObject | None, evento: QEvent | None) -> bool:
        """Anima el realce al entrar, salir o presionar el widget."""
        if objeto is self._objetivo and evento is not None:
            tipo = evento.type()
            if tipo in (QEvent.Type.Enter, QEvent.Type.FocusIn):
                self._animar_a(self._radio_hover)
            elif tipo in (QEvent.Type.Leave, QEvent.Type.FocusOut):
                self._animar_a(self._radio_normal)
            elif tipo == QEvent.Type.MouseButtonPress:
                self._animar_a(max(4.0, self._radio_normal - 3.0))
            elif tipo == QEvent.Type.MouseButtonRelease:
                self._animar_a(self._radio_hover)
        return super().eventFilter(objeto, evento)

    def _animar_a(self, destino: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._sombra.blurRadius())
        self._anim.setEndValue(destino)
        self._anim.start()


def instalar_animacion_hover(
    widget: QWidget,
    radio_normal: float = 8.0,
    radio_hover: float = 20.0,
) -> ControladorHoverSombra:
    """Registra la animación de hover/foco sobre tarjetas o botones destacados."""
    controlador = ControladorHoverSombra(
        widget,
        radio_normal=radio_normal,
        radio_hover=radio_hover,
    )
    setattr(widget, "_controlador_hover", controlador)
    return controlador
