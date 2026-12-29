"""Menú lateral oscuro y estrecho con logo oficial, indicador activo y tooltips."""

import qtawesome as qta
from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from datos.modelos import MODULOS_ORDENADOS, NOMBRE_SISTEMA
from datos.rutas import ruta_recurso
from ui.animaciones import animar_indicador_menu, animar_plegado_menu


class BarraLateral(QFrame):
    """Menú de navegación lateral estrecho por defecto y expandible al alternar."""

    modulo_seleccionado = pyqtSignal(str)
    cerrar_sesion_solicitado = pyqtSignal()

    ANCHO_PLEGADO = 76
    ANCHO_EXPANDIDO = 232

    def __init__(self, modulos_permitidos: tuple[str, ...], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("barraLateral")
        self.setMinimumWidth(self.ANCHO_PLEGADO)
        self.setMaximumWidth(self.ANCHO_PLEGADO)

        self._expandido = False
        self._modulo_actual = ""
        self._botones: dict[str, QPushButton] = {}
        self._etiquetas_modulo: dict[str, str] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(8)

        # Cuadro crema con logo del libro (estilo referencia.png)
        fila_logo = QHBoxLayout()
        fila_logo.setSpacing(10)

        caja_logo = QFrame(self)
        caja_logo.setObjectName("cajaLogoMenu")
        caja_logo.setFixedSize(48, 48)
        layout_caja = QVBoxLayout(caja_logo)
        layout_caja.setContentsMargins(6, 6, 6, 6)

        lbl_logo = QLabel(caja_logo)
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ruta_libro = ruta_recurso("assets", "logo_libro.png")
        if ruta_libro.exists():
            pixmap = QPixmap(str(ruta_libro)).scaled(
                36,
                36,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            lbl_logo.setPixmap(pixmap)
        else:
            lbl_logo.setPixmap(qta.icon("fa5s.book-open", color="#103058").pixmap(26, 26))
        layout_caja.addWidget(lbl_logo)

        self._bloque_marca = QWidget(self)
        layout_marca = QVBoxLayout(self._bloque_marca)
        layout_marca.setContentsMargins(0, 0, 0, 0)
        layout_marca.setSpacing(1)
        lbl_marca = QLabel(NOMBRE_SISTEMA, self._bloque_marca)
        lbl_marca.setObjectName("marcaMenu")
        lbl_sub = QLabel("Luisa Cáceres", self._bloque_marca)
        lbl_sub.setObjectName("submarcaMenu")
        layout_marca.addWidget(lbl_marca)
        layout_marca.addWidget(lbl_sub)
        self._bloque_marca.setVisible(False)

        fila_logo.addWidget(caja_logo)
        fila_logo.addWidget(self._bloque_marca, 1)
        layout.addLayout(fila_logo)

        separador = QFrame(self)
        separador.setObjectName("separadorMenu")
        layout.addSpacing(4)
        layout.addWidget(separador)
        layout.addSpacing(4)

        for clave, titulo, nombre_icono in MODULOS_ORDENADOS:
            if clave not in modulos_permitidos:
                continue
            boton = QPushButton("", self)
            boton.setObjectName("botonMenu")
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            boton.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            boton.setIcon(qta.icon(nombre_icono, color="#CBD5E1"))
            boton.setIconSize(QSize(20, 20))
            boton.setToolTip(titulo)
            boton.setProperty("activo", "false")
            boton.clicked.connect(lambda _checked=False, c=clave: self._al_pulsar(c))

            layout.addWidget(boton)
            self._botones[clave] = boton
            self._etiquetas_modulo[clave] = titulo

        layout.addStretch(1)

        # Botón para expandir o contraer etiquetas del menú
        self._boton_expandir = QPushButton("", self)
        self._boton_expandir.setObjectName("botonMenu")
        self._boton_expandir.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_expandir.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._boton_expandir.setIcon(qta.icon("fa5s.chevron-right", color="#94A3B8"))
        self._boton_expandir.setIconSize(QSize(16, 16))
        self._boton_expandir.setToolTip("Expandir o contraer nombres del menú")
        self._boton_expandir.clicked.connect(self.alternar_plegado)
        layout.addWidget(self._boton_expandir)

        # Botón inferior de cierre de sesión (como en referencia.png)
        self._boton_salir = QPushButton("", self)
        self._boton_salir.setObjectName("botonMenuSalir")
        self._boton_salir.setCursor(Qt.CursorShape.PointingHandCursor)
        self._boton_salir.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._boton_salir.setIcon(qta.icon("fa5s.sign-out-alt", color="#CBD5E1"))
        self._boton_salir.setIconSize(QSize(18, 18))
        self._boton_salir.setToolTip("Cerrar sesión")
        self._boton_salir.clicked.connect(self.cerrar_sesion_solicitado.emit)
        layout.addWidget(self._boton_salir)

        self._indicador = QFrame(self)
        self._indicador.setObjectName("indicadorMenu")
        self._indicador.setGeometry(4, 0, 4, 0)
        self._indicador.raise_()

    def _al_pulsar(self, clave: str) -> None:
        self.seleccionar_modulo(clave)
        self.modulo_seleccionado.emit(clave)

    def seleccionar_modulo(self, clave: str) -> None:
        """Marca visualmente el módulo activo y desliza el indicador blanco."""
        if clave not in self._botones:
            return
        self._modulo_actual = clave
        for item_clave, boton in self._botones.items():
            es_activo = item_clave == clave
            boton.setProperty("activo", "true" if es_activo else "false")
            boton.style().unpolish(boton)
            boton.style().polish(boton)
        QTimer.singleShot(0, self._actualizar_indicador)

    def _actualizar_indicador(self) -> None:
        boton = self._botones.get(self._modulo_actual)
        if boton is None or boton.height() <= 0:
            return
        self._indicador.raise_()
        animar_indicador_menu(
            self._indicador,
            destino_y=boton.y() + 6,
            alto=max(18, boton.height() - 12),
        )

    def alternar_plegado(self) -> bool:
        """Alterna entre barra estrecha (iconos + tooltips) y expandida."""
        self._expandido = not self._expandido
        animar_plegado_menu(
            self,
            expandir=self._expandido,
            ancho_expandido=self.ANCHO_EXPANDIDO,
            ancho_plegado=self.ANCHO_PLEGADO,
        )
        self._bloque_marca.setVisible(self._expandido)
        for clave, boton in self._botones.items():
            titulo = self._etiquetas_modulo[clave]
            boton.setText(f"  {titulo}" if self._expandido else "")
        self._boton_expandir.setText("  Contraer menú" if self._expandido else "")
        self._boton_expandir.setIcon(
            qta.icon(
                "fa5s.chevron-left" if self._expandido else "fa5s.chevron-right",
                color="#94A3B8",
            )
        )
        self._boton_salir.setText("  Cerrar sesión" if self._expandido else "")
        QTimer.singleShot(180, self._actualizar_indicador)
        return self._expandido

    @property
    def esta_expandido(self) -> bool:
        """Indica si el menú lateral se encuentra expandido."""
        return self._expandido
