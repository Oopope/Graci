"""Pantalla 3: Panel principal rediseñado con gráfico de área suave, pasteles y tarjeta WhatsApp."""

import qtawesome as qta
from PyQt6.QtCharts import (
    QAreaSeries,
    QCategoryAxis,
    QChart,
    QChartView,
    QSplineSeries,
    QValueAxis,
)
from PyQt6.QtCore import QPointF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import ESTADOS_INCIDENCIA, Usuario
from datos.repositorio_base import RepositorioPanelBase
from ui.animaciones import instalar_animacion_hover
from ui.componentes.tabla_base import TablaBase
from ui.componentes.tarjeta_metrica import TarjetaMetrica


class _TarjetaGraficoSuave(QFrame):
    """Tarjeta hero azul suave con gráfico de línea suave, área y etiqueta flotante."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("tarjetaGraficoHero")
        instalar_animacion_hover(self, radio_normal=8.0, radio_hover=18.0)

        self._rango_actual = "5D"
        self._series_por_rango: dict[str, list[tuple[str, int]]] = {}
        self._punto_pico = QPointF(0.0, 0.0)
        self._texto_pico = "Pico: 0"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 12)
        layout.setSpacing(6)

        fila_sup = QHBoxLayout()
        col_titulo = QVBoxLayout()
        col_titulo.setSpacing(2)
        self._lbl_sub = QLabel("Asistencia registrada esta semana", self)
        self._lbl_sub.setObjectName("etiquetaCampo")
        self._lbl_cifra = QLabel("0% asistencia", self)
        self._lbl_cifra.setObjectName("cifraHero")
        self._lbl_detalle = QLabel("0 presentes", self)
        self._lbl_detalle.setObjectName("textoSecundario")

        col_titulo.addWidget(self._lbl_sub)
        col_titulo.addWidget(self._lbl_cifra)
        col_titulo.addWidget(self._lbl_detalle)

        fila_chips = QHBoxLayout()
        fila_chips.setSpacing(4)
        self._chips: dict[str, QPushButton] = {}
        for clave in ("5D", "15D", "Mes"):
            btn = QPushButton(clave, self)
            btn.setObjectName("chipRango")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("activo", "true" if clave == "5D" else "false")
            btn.clicked.connect(lambda _c=False, r=clave: self._seleccionar_rango(r))
            fila_chips.addWidget(btn)
            self._chips[clave] = btn

        fila_sup.addLayout(col_titulo, 1)
        fila_sup.addLayout(fila_chips, 0)
        fila_sup.setAlignment(fila_chips, Qt.AlignmentFlag.AlignTop)

        self._chart = QChart()
        self._chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        self._chart.setBackgroundVisible(False)
        self._chart.legend().hide()
        self._chart.layout().setContentsMargins(0, 0, 0, 0)

        self._linea_sup = QSplineSeries(self._chart)
        self._linea_inf = QSplineSeries(self._chart)
        self._area_serie = QAreaSeries(self._linea_sup, self._linea_inf)
        self._area_serie.setParent(self._chart)
        gradiente = QLinearGradient(0, 0, 0, 1)
        gradiente.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
        gradiente.setColorAt(0.0, QColor(14, 120, 136, 95))
        gradiente.setColorAt(1.0, QColor(14, 120, 136, 8))
        self._area_serie.setBrush(QBrush(gradiente))
        self._area_serie.setPen(QPen(QColor("#0E7888"), 2.5))
        self._chart.addSeries(self._area_serie)

        self._eje_x = QCategoryAxis(self._chart)
        self._eje_x.setLabelsPosition(QCategoryAxis.AxisLabelsPosition.AxisLabelsPositionOnValue)
        self._eje_x.setGridLineVisible(False)
        self._eje_x.setLineVisible(False)
        self._eje_x.setLabelsColor(QColor("#64748B"))
        self._chart.addAxis(self._eje_x, Qt.AlignmentFlag.AlignBottom)
        self._area_serie.attachAxis(self._eje_x)

        self._eje_y = QValueAxis(self._chart)
        self._eje_y.setVisible(False)
        self._chart.addAxis(self._eje_y, Qt.AlignmentFlag.AlignLeft)
        self._area_serie.attachAxis(self._eje_y)

        self._vista_chart = QChartView(self._chart, self)
        self._vista_chart.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._vista_chart.setStyleSheet("background: transparent;")
        self._vista_chart.setMinimumHeight(185)

        # Etiqueta flotante sobre el punto máximo
        self._etiqueta_pico = QLabel("Pico: 0", self._vista_chart)
        self._etiqueta_pico.setStyleSheet(
            "background-color: #141922; color: #FFFFFF; border-radius: 11px; "
            "padding: 4px 10px; font-size: 8.5pt; font-weight: 700;"
        )
        self._etiqueta_pico.hide()

        layout.addLayout(fila_sup)
        layout.addWidget(self._vista_chart, 1)

    def actualizar(
        self,
        porcentaje: int,
        presentes: int,
        total: int,
        serie_5d: list[tuple[str, int]],
        serie_15d: list[tuple[str, int]] | None = None,
        serie_mes: list[tuple[str, int]] | None = None,
    ) -> None:
        """Actualiza el encabezado y las series por rango temporal."""
        self._lbl_cifra.setText(f"{porcentaje}% de asistencia")
        self._lbl_detalle.setText(f"{presentes} presentes de {total} estudiantes activos")

        self._series_por_rango = {
            "5D": serie_5d,
            "15D": serie_15d if serie_15d else [("Hoy", presentes)],
            "Mes": serie_mes if serie_mes else [("Hoy", presentes)],
        }
        self._dibujar_serie()

    def _seleccionar_rango(self, rango: str) -> None:
        self._rango_actual = rango
        for clave, btn in self._chips.items():
            btn.setProperty("activo", "true" if clave == rango else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._dibujar_serie()

    def _dibujar_serie(self) -> None:
        puntos = self._series_por_rango.get(self._rango_actual, [])
        if not puntos:
            return

        max_y = max(val for _, val in puntos)
        idx_pico = max(range(len(puntos)), key=lambda i: puntos[i][1])
        self._punto_pico = QPointF(float(idx_pico), float(puntos[idx_pico][1]))
        self._texto_pico = f"Pico: {puntos[idx_pico][1]} asist."

        puntos_sup = [QPointF(float(idx), float(valor)) for idx, (_et, valor) in enumerate(puntos)]
        puntos_inf = [QPointF(float(idx), 0.0) for idx in range(len(puntos))]
        self._linea_sup.replace(puntos_sup)
        self._linea_inf.replace(puntos_inf)

        for etiqueta_previa in list(self._eje_x.categoriesLabels()):
            self._eje_x.remove(etiqueta_previa)
        for idx, (etiqueta, _valor) in enumerate(puntos):
            self._eje_x.append(etiqueta, float(idx))
        self._eje_x.setRange(0.0, max(1.0, float(len(puntos) - 1)))
        self._eje_y.setRange(0.0, float(max(5, max_y + 4)))

        QTimer.singleShot(80, self._posicionar_etiqueta_pico)

    def _posicionar_etiqueta_pico(self) -> None:
        if not self.isVisible() or self._area_serie is None or not self._chart.series():
            return
        if not self._chart.plotArea().isValid():
            return
        pos_escena = self._chart.mapToPosition(self._punto_pico, self._area_serie)
        pos_vista = self._vista_chart.mapFromScene(pos_escena)
        self._etiqueta_pico.setText(self._texto_pico)
        self._etiqueta_pico.adjustSize()
        x = max(
            8,
            min(
                self._vista_chart.width() - self._etiqueta_pico.width() - 8,
                pos_vista.x() - self._etiqueta_pico.width() // 2,
            ),
        )
        y = max(4, pos_vista.y() - self._etiqueta_pico.height() - 8)
        self._etiqueta_pico.move(x, y)
        self._etiqueta_pico.show()
        self._etiqueta_pico.raise_()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(10, self._posicionar_etiqueta_pico)


class PanelVista(QWidget):
    """Resumen operativo del plantel inspirado en referencia.png y colores del logo."""

    solicitar_navegacion = pyqtSignal(str)
    solicitar_incidencia = pyqtSignal(int)

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioPanelBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(20, 16, 20, 18)
        raiz.setSpacing(16)

        # Fila superior: Gráfico suave azul (izq) + 3 tarjetas pastel (der)
        fila_superior = QHBoxLayout()
        fila_superior.setSpacing(14)

        self._tarjeta_grafico = _TarjetaGraficoSuave(self)
        fila_superior.addWidget(self._tarjeta_grafico, 6)

        self._tarjeta_incidencias = TarjetaMetrica(
            titulo="Incidencias pendientes",
            valor="0",
            detalle="Abiertas o en revisión",
            nombre_icono="fa5s.tools",
            acento="lila",
            pildora="Revisar fallas",
            parent=self,
        )
        self._tarjeta_incidencias.clicked.connect(lambda: self.solicitar_navegacion.emit("incidencias"))

        self._tarjeta_asistencia = TarjetaMetrica(
            titulo="Asistencia de hoy",
            valor="0%",
            detalle="Sin registros aún",
            nombre_icono="fa5s.clipboard-check",
            acento="verde",
            pildora="Pasar asistencia",
            parent=self,
        )
        self._tarjeta_asistencia.clicked.connect(lambda: self.solicitar_navegacion.emit("asistencia"))

        self._tarjeta_avisos = TarjetaMetrica(
            titulo="Avisos publicados",
            valor="0",
            detalle="Listos para copiar",
            nombre_icono="fa5s.bullhorn",
            acento="crema",
            pildora="Ir a avisos",
            parent=self,
        )
        self._tarjeta_avisos.clicked.connect(lambda: self.solicitar_navegacion.emit("comunicacion"))

        for tarjeta in (
            self._tarjeta_incidencias,
            self._tarjeta_asistencia,
            self._tarjeta_avisos,
        ):
            fila_superior.addWidget(tarjeta, 2)

        raiz.addLayout(fila_superior, 4)

        # Fila inferior: Tabla limpia de incidencias recientes + Tarjeta oscura WhatsApp
        fila_inferior = QHBoxLayout()
        fila_inferior.setSpacing(14)

        tarjeta_tabla = QFrame(self)
        tarjeta_tabla.setObjectName("tarjetaContenido")
        layout_tabla = QVBoxLayout(tarjeta_tabla)
        layout_tabla.setContentsMargins(18, 16, 18, 14)
        layout_tabla.setSpacing(10)

        cabecera_tab = QHBoxLayout()
        lbl_tab = QLabel("Incidencias recientes", tarjeta_tabla)
        lbl_tab.setObjectName("tituloSeccion")
        cabecera_tab.addWidget(lbl_tab)
        cabecera_tab.addStretch(1)

        btn_ver_todas = QPushButton("  Ver todas", tarjeta_tabla)
        btn_ver_todas.setProperty("tipo", "secundario")
        btn_ver_todas.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ver_todas.setIcon(qta.icon("fa5s.arrow-right", color="#103058"))
        btn_ver_todas.clicked.connect(lambda: self.solicitar_navegacion.emit("incidencias"))
        cabecera_tab.addWidget(btn_ver_todas)

        self._tabla_incidencias = TablaBase(
            columnas=[
                ("reportado_por", "Reportado por"),
                ("ubicacion", "Ubicación"),
                ("categoria", "Categoría"),
                ("descripcion", "Descripción"),
                ("estado_seguimiento", "Estado"),
            ],
            columnas_estado={"estado_seguimiento"},
            columnas_iniciales={"reportado_por"},
            placeholder_busqueda="Buscar por ubicación, categoría o responsable...",
            mensaje_vacio="No hay incidencias que coincidan con el filtro aplicado.",
            parent=tarjeta_tabla,
        )
        self._tabla_incidencias.agregar_filtro_combo(
            "estado_seguimiento",
            "Todos los estados",
            ESTADOS_INCIDENCIA,
        )
        self._tabla_incidencias.fila_doble_clic.connect(self._abrir_incidencia)

        layout_tabla.addLayout(cabecera_tab)
        layout_tabla.addWidget(self._tabla_incidencias, 1)

        # Tarjeta oscura de acción directa hacia WhatsApp manual
        tarjeta_oscura = QFrame(self)
        tarjeta_oscura.setObjectName("tarjetaAccionOscura")
        instalar_animacion_hover(tarjeta_oscura, radio_normal=10.0, radio_hover=22.0)
        layout_oscuro = QVBoxLayout(tarjeta_oscura)
        layout_oscuro.setContentsMargins(22, 22, 22, 22)
        layout_oscuro.setSpacing(12)

        lbl_icono_wa = QLabel(tarjeta_oscura)
        lbl_icono_wa.setPixmap(qta.icon("fa5s.comment-dots", color="#D7E9FF").pixmap(28, 28))

        lbl_titulo_oscuro = QLabel("Generar aviso para WhatsApp", tarjeta_oscura)
        lbl_titulo_oscuro.setObjectName("tituloOscuro")
        lbl_titulo_oscuro.setWordWrap(True)

        lbl_desc_oscuro = QLabel(
            "Redacta comunicados, horarios o actividades con formato institucional, "
            "revisa la vista previa y cópialos manualmente para compartir con representantes.",
            tarjeta_oscura,
        )
        lbl_desc_oscuro.setObjectName("textoOscuroSecundario")
        lbl_desc_oscuro.setWordWrap(True)

        self._btn_whatsapp = QPushButton("  Generar aviso para WhatsApp", tarjeta_oscura)
        self._btn_whatsapp.setObjectName("botonTarjetaOscura")
        self._btn_whatsapp.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_whatsapp.setIcon(qta.icon("fa5s.copy", color="#103058"))
        self._btn_whatsapp.clicked.connect(lambda: self.solicitar_navegacion.emit("comunicacion"))

        layout_oscuro.addWidget(lbl_icono_wa)
        layout_oscuro.addWidget(lbl_titulo_oscuro)
        layout_oscuro.addWidget(lbl_desc_oscuro)
        layout_oscuro.addStretch(1)
        layout_oscuro.addWidget(self._btn_whatsapp)

        fila_inferior.addWidget(tarjeta_tabla, 8)
        fila_inferior.addWidget(tarjeta_oscura, 4)

        raiz.addLayout(fila_inferior, 5)

    def _abrir_incidencia(self, reg: dict) -> None:
        if "id_incidencia" in reg:
            self.solicitar_incidencia.emit(int(reg["id_incidencia"]))
        else:
            self.solicitar_navegacion.emit("incidencias")

    def aplicar_busqueda_rapida(self, texto: str) -> None:
        """Filtra la tabla de incidencias recientes desde el buscador global."""
        self._tabla_incidencias.aplicar_busqueda_externa(texto)

    def refrescar(self) -> None:
        """Recarga métricas, gráfico de área suave y tabla desde el repositorio."""
        resumen = self._repositorio.obtener_resumen(self._usuario)

        serie_5d = [(item.dia, item.presentes) for item in resumen.serie_semanal]
        serie_15d = [(item.dia, item.presentes) for item in resumen.serie_15d]
        serie_mes = [(item.dia, item.presentes) for item in resumen.serie_mes]
        self._tarjeta_grafico.actualizar(
            porcentaje=resumen.asistencia_hoy_porcentaje,
            presentes=resumen.presentes_hoy,
            total=resumen.total_estudiantes_activos,
            serie_5d=serie_5d,
            serie_15d=serie_15d or None,
            serie_mes=serie_mes or None,
        )

        alcance = "en tus secciones" if self._usuario.permisos.solo_sus_secciones else "activos"
        self._tarjeta_incidencias.actualizar_datos(
            str(resumen.incidencias_pendientes),
            "Fallas abiertas o en revisión",
            "Revisar fallas",
        )
        self._tarjeta_asistencia.actualizar_datos(
            f"{resumen.asistencia_hoy_porcentaje}%",
            f"{resumen.presentes_hoy} de {resumen.total_estudiantes_activos} ({alcance})",
            f"{resumen.ausentes_hoy} ausentes hoy",
        )
        self._tarjeta_avisos.actualizar_datos(
            str(resumen.avisos_publicados),
            "Listos para copiar manualmente",
            "Ir a WhatsApp",
        )

        incidencias = self._repositorio.listar_incidencias_recientes()
        filas = [
            {
                "id_incidencia": inc.id_incidencia,
                "reportado_por": inc.reportado_por,
                "ubicacion": inc.ubicacion,
                "categoria": inc.categoria,
                "descripcion": inc.descripcion,
                "estado_seguimiento": inc.estado_seguimiento,
            }
            for inc in incidencias
        ]
        self._tabla_incidencias.establecer_registros(filas)
