"""Pantalla 9: Reportes y respaldo (simulados en Fase 1)."""

import qtawesome as qta
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import ESTADOS_ASISTENCIA, ESTADOS_INCIDENCIA, Usuario
from datos.repositorio_base import RepositorioReportesBase
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class ReportesVista(QWidget):
    """Vista previa de reportes filtrables y respaldo simulado según permisos."""

    def __init__(
        self,
        usuario: Usuario,
        repositorio: RepositorioReportesBase,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._usuario = usuario
        self._repositorio = repositorio
        self._permisos = usuario.permisos
        self._tabla_preview: TablaBase | None = None

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(12)

        # Aviso permanente de simulación y alcance por rol
        banner = QFrame(self)
        banner.setObjectName("bannerEstado")
        banner.setProperty("estado", "alerta")
        layout_banner = QHBoxLayout(banner)
        layout_banner.setContentsMargins(12, 8, 12, 8)
        layout_banner.setSpacing(8)
        icono_alerta = QLabel(banner)
        icono_alerta.setPixmap(qta.icon("fa5s.flask", color="#B45309").pixmap(16, 16))
        texto_alerta = QLabel(
            f"Simulación de Fase 1: la exportación a PDF y los respaldos están simulados. "
            f"{self._permisos.descripcion_reportes}",
            banner,
        )
        texto_alerta.setObjectName("textoBanner")
        texto_alerta.setProperty("estado", "alerta")
        texto_alerta.setWordWrap(True)
        layout_banner.addWidget(icono_alerta)
        layout_banner.addWidget(texto_alerta, 1)
        raiz.addWidget(banner)

        # Barra de filtros y acciones
        barra = QFrame(self)
        barra.setObjectName("tarjetaContenido")
        layout_barra = QHBoxLayout(barra)
        layout_barra.setContentsMargins(14, 12, 14, 12)
        layout_barra.setSpacing(10)

        lbl_tipo = QLabel("Reporte:", barra)
        lbl_tipo.setObjectName("etiquetaCampo")
        self._combo_tipo = QComboBox(barra)
        self._combo_tipo.setObjectName("filtroPildora")
        if self._permisos.solo_sus_secciones:
            self._combo_tipo.addItems(("Asistencia",))
        else:
            self._combo_tipo.addItems(("Asistencia", "Incidencias", "Matrícula y estudiantes"))
        self._combo_tipo.currentIndexChanged.connect(self._reconstruir_preview)

        lbl_sec = QLabel("Sección:", barra)
        lbl_sec.setObjectName("etiquetaCampo")
        self._combo_seccion = QComboBox(barra)
        self._combo_seccion.setObjectName("filtroPildora")
        self._combo_seccion.setMinimumWidth(160)
        self._combo_seccion.currentIndexChanged.connect(self._cargar_datos_preview)

        lbl_desde = QLabel("Desde:", barra)
        lbl_desde.setObjectName("etiquetaCampo")
        self._date_desde = QDateEdit(barra)
        self._date_desde.setCalendarPopup(True)
        self._date_desde.setDisplayFormat("yyyy-MM-dd")
        self._date_desde.setDate(QDate.currentDate().addDays(-30))
        self._date_desde.dateChanged.connect(self._cargar_datos_preview)

        lbl_hasta = QLabel("Hasta:", barra)
        lbl_hasta.setObjectName("etiquetaCampo")
        self._date_hasta = QDateEdit(barra)
        self._date_hasta.setCalendarPopup(True)
        self._date_hasta.setDisplayFormat("yyyy-MM-dd")
        self._date_hasta.setDate(QDate.currentDate())
        self._date_hasta.dateChanged.connect(self._cargar_datos_preview)

        self._btn_pdf = QPushButton("  Exportar PDF (simulado)", barra)
        self._btn_pdf.setProperty("tipo", "primario")
        self._btn_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pdf.setIcon(qta.icon("fa5s.file-pdf", color="#FFFFFF"))
        self._btn_pdf.clicked.connect(self._exportar_pdf_simulado)

        layout_barra.addWidget(lbl_tipo)
        layout_barra.addWidget(self._combo_tipo)
        layout_barra.addWidget(lbl_sec)
        layout_barra.addWidget(self._combo_seccion)
        layout_barra.addWidget(lbl_desde)
        layout_barra.addWidget(self._date_desde)
        layout_barra.addWidget(lbl_hasta)
        layout_barra.addWidget(self._date_hasta)
        layout_barra.addStretch(1)
        layout_barra.addWidget(self._btn_pdf)

        if self._permisos.crear_respaldo:
            self._btn_respaldo = QPushButton("  Crear respaldo (simulado)", barra)
            self._btn_respaldo.setProperty("tipo", "secundario")
            self._btn_respaldo.setCursor(Qt.CursorShape.PointingHandCursor)
            self._btn_respaldo.setIcon(qta.icon("fa5s.database", color="#14213D"))
            self._btn_respaldo.clicked.connect(self._crear_respaldo_simulado)
            layout_barra.addWidget(self._btn_respaldo)

        raiz.addWidget(barra)

        # Contenedor principal dividido si es Coordinador (preview + bitácora respaldos simulados)
        cuerpo = QHBoxLayout()
        cuerpo.setSpacing(14)

        self._panel_preview = QFrame(self)
        self._panel_preview.setObjectName("tarjetaContenido")
        self._layout_preview = QVBoxLayout(self._panel_preview)
        self._layout_preview.setContentsMargins(14, 14, 14, 14)
        self._layout_preview.setSpacing(10)

        self._lbl_titulo_preview = QLabel("Vista previa del reporte", self._panel_preview)
        self._lbl_titulo_preview.setObjectName("tituloSeccion")
        self._lbl_resultado_sim = QLabel(
            "Ajusta los filtros para actualizar la vista previa.",
            self._panel_preview,
        )
        self._lbl_resultado_sim.setObjectName("textoSecundario")

        self._layout_preview.addWidget(self._lbl_titulo_preview)
        self._layout_preview.addWidget(self._lbl_resultado_sim)
        cuerpo.addWidget(self._panel_preview, 7)

        if self._permisos.crear_respaldo:
            panel_resp = QFrame(self)
            panel_resp.setObjectName("tarjetaContenido")
            panel_resp.setMinimumWidth(340)
            panel_resp.setMaximumWidth(420)
            layout_resp = QVBoxLayout(panel_resp)
            layout_resp.setContentsMargins(14, 14, 14, 14)
            layout_resp.setSpacing(10)

            lbl_resp = QLabel("Respaldos simulados (Coordinador)", panel_resp)
            lbl_resp.setObjectName("tituloSeccion")
            layout_resp.addWidget(lbl_resp)

            self._tabla_respaldos = TablaBase(
                columnas=[
                    ("fecha_hora", "Fecha"),
                    ("archivo", "Archivo simulado"),
                    ("estado", "Estado"),
                ],
                columnas_estado={"estado"},
                placeholder_busqueda="Buscar respaldo...",
                mensaje_vacio="Aún no se han ejecutado respaldos simulados en esta sesión.",
                mostrar_barra_filtros=False,
                parent=panel_resp,
            )
            layout_resp.addWidget(self._tabla_respaldos, 1)
            cuerpo.addWidget(panel_resp, 4)
        else:
            self._tabla_respaldos = None

        raiz.addLayout(cuerpo, 1)
        self._reconstruir_preview()

    def refrescar(self) -> None:
        """Actualiza secciones disponibles y vuelve a cargar la vista previa."""
        actual = self._combo_seccion.currentData()
        self._combo_seccion.blockSignals(True)
        self._combo_seccion.clear()
        self._combo_seccion.addItem("Todas las secciones", "")
        for sec in self._repositorio.listar_secciones_disponibles(self._usuario):
            self._combo_seccion.addItem(sec.nombre, sec.nombre)
        if actual:
            idx = self._combo_seccion.findData(actual)
            if idx >= 0:
                self._combo_seccion.setCurrentIndex(idx)
        self._combo_seccion.blockSignals(False)

        self._cargar_datos_preview()
        if self._tabla_respaldos is not None:
            self._tabla_respaldos.establecer_registros(
                self._repositorio.listar_respaldos_simulados()
            )

    def _reconstruir_preview(self) -> None:
        if self._tabla_preview is not None:
            self._layout_preview.removeWidget(self._tabla_preview)
            self._tabla_preview.deleteLater()
            self._tabla_preview = None

        tipo = self._combo_tipo.currentText()
        if tipo == "Asistencia":
            columnas = [
                ("fecha", "Fecha"),
                ("seccion", "Sección"),
                ("documento", "Documento"),
                ("estudiante", "Estudiante"),
                ("estado", "Estado"),
                ("observacion", "Observación"),
            ]
            estados_filtro = ESTADOS_ASISTENCIA
        elif tipo == "Incidencias":
            columnas = [
                ("fecha", "Fecha"),
                ("ubicacion", "Ubicación"),
                ("categoria", "Categoría"),
                ("descripcion", "Descripción"),
                ("reportado_por", "Reportado por"),
                ("estado", "Estado"),
            ]
            estados_filtro = ESTADOS_INCIDENCIA
        else:
            columnas = [
                ("seccion", "Sección"),
                ("grado", "Grado"),
                ("documento", "Documento"),
                ("estudiante", "Estudiante"),
                ("fecha_ingreso", "Ingreso"),
                ("estado", "Estado"),
            ]
            estados_filtro = ("Activa", "Retirada")

        self._tabla_preview = TablaBase(
            columnas=columnas,
            columnas_estado={"estado"},
            placeholder_busqueda="Filtrar resultados de la vista previa...",
            mensaje_vacio="No hay datos que coincidan con los filtros seleccionados.",
            parent=self._panel_preview,
        )
        self._tabla_preview.agregar_filtro_combo("estado", "Todos los estados", estados_filtro)
        self._layout_preview.addWidget(self._tabla_preview, 1)

        es_incidencias = tipo == "Incidencias"
        self._combo_seccion.setEnabled(not es_incidencias)
        es_matricula = tipo == "Matrícula y estudiantes"
        self._date_desde.setEnabled(not es_matricula)
        self._date_hasta.setEnabled(not es_matricula)

        self._cargar_datos_preview()

    def _cargar_datos_preview(self) -> None:
        if self._tabla_preview is None:
            return
        tipo = self._combo_tipo.currentText()
        seccion = str(self._combo_seccion.currentData() or "")
        desde = self._date_desde.date().toString("yyyy-MM-dd")
        hasta = self._date_hasta.date().toString("yyyy-MM-dd")

        if tipo == "Asistencia":
            filas = self._repositorio.consultar_reporte_asistencia(
                usuario=self._usuario,
                nombre_seccion=seccion,
                fecha_desde=desde,
                fecha_hasta=hasta,
            )
        elif tipo == "Incidencias":
            filas = self._repositorio.consultar_reporte_incidencias(
                fecha_desde=desde,
                fecha_hasta=hasta,
            )
        else:
            filas = self._repositorio.consultar_reporte_matricula(
                usuario=self._usuario,
                nombre_seccion=seccion,
            )

        self._tabla_preview.establecer_registros(filas)
        self._lbl_titulo_preview.setText(f"Vista previa: {tipo} ({len(filas)} registros)")

    def _exportar_pdf_simulado(self) -> None:
        if self._tabla_preview is None:
            return
        total = self._tabla_preview.proxy.rowCount()
        tipo = self._combo_tipo.currentText()
        if total == 0:
            mostrar_toast(
                self.window(),
                "No hay filas en la vista previa para simular la exportación PDF.",
                nivel="alerta",
            )
            return
        self._lbl_resultado_sim.setText(
            f"Exportación PDF simulada: {total} registros de '{tipo}' listos para ReportLab en la fase de conexión."
        )
        mostrar_toast(
            self.window(),
            f"Exportación PDF simulada ({total} registros de {tipo}).",
            nivel="info",
        )

    def _crear_respaldo_simulado(self) -> None:
        registro, error = self._repositorio.registrar_respaldo_simulado(self._usuario)
        if error is not None or registro is None:
            mostrar_toast(self.window(), error or "Acción no permitida.", nivel="error")
            return
        if self._tabla_respaldos is not None:
            self._tabla_respaldos.establecer_registros(
                self._repositorio.listar_respaldos_simulados()
            )
        self._lbl_resultado_sim.setText(
            f"Respaldo simulado generado en memoria: {registro['archivo']}"
        )
        mostrar_toast(
            self.window(),
            f"Respaldo simulado creado: {registro['archivo']}",
            nivel="info",
        )
