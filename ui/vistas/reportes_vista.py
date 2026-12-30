"""Pantalla 9: Reportes PDF (ReportLab) y respaldo/restauración PostgreSQL."""

from datetime import datetime
from pathlib import Path

import qtawesome as qta
from PyQt6.QtCore import QDate, QStandardPaths, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from datos.modelos import ESTADOS_ASISTENCIA, ESTADOS_INCIDENCIA, Usuario
from datos.reportes_pdf import generar_pdf_reporte
from datos.repositorio_base import RepositorioReportesBase
from datos.respaldo_pg import (
    carpeta_respaldos,
    ejecutar_respaldo_pg,
    ejecutar_restauracion_pg,
    nombre_archivo_respaldo_sugerido,
)
from ui.componentes.notificacion import mostrar_toast
from ui.componentes.tabla_base import TablaBase


class ReportesVista(QWidget):
    """Vista de reportes filtrables con exportación PDF y respaldo PostgreSQL."""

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
        self._columnas_actuales: list[tuple[str, str]] = []
        self._historial_respaldos: list[dict[str, object]] = []

        self._construir_ui()
        self.refrescar()

    def _construir_ui(self) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(22, 20, 22, 20)
        raiz.setSpacing(12)

        banner = QFrame(self)
        banner.setObjectName("bannerEstado")
        banner.setProperty("estado", "info")
        layout_banner = QHBoxLayout(banner)
        layout_banner.setContentsMargins(12, 8, 12, 8)
        layout_banner.setSpacing(8)
        icono_info = QLabel(banner)
        icono_info.setPixmap(qta.icon("fa5s.info-circle", color="#0E7888").pixmap(16, 16))
        texto_info = QLabel(
            f"Exportación PDF (ReportLab) y respaldo PostgreSQL activos. "
            f"{self._permisos.descripcion_reportes}",
            banner,
        )
        texto_info.setObjectName("textoBanner")
        texto_info.setProperty("estado", "info")
        texto_info.setWordWrap(True)
        layout_banner.addWidget(icono_info)
        layout_banner.addWidget(texto_info, 1)
        raiz.addWidget(banner)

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
        self._combo_seccion.setMinimumWidth(150)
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

        self._btn_pdf = QPushButton("  Exportar PDF", barra)
        self._btn_pdf.setProperty("tipo", "primario")
        self._btn_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pdf.setIcon(qta.icon("fa5s.file-pdf", color="#FFFFFF"))
        self._btn_pdf.clicked.connect(self._exportar_pdf)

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
            self._btn_respaldo = QPushButton("  Crear respaldo", barra)
            self._btn_respaldo.setProperty("tipo", "secundario")
            self._btn_respaldo.setCursor(Qt.CursorShape.PointingHandCursor)
            self._btn_respaldo.setIcon(qta.icon("fa5s.database", color="#103058"))
            self._btn_respaldo.clicked.connect(self._crear_respaldo)
            layout_barra.addWidget(self._btn_respaldo)

            self._btn_restaurar = QPushButton("  Restaurar", barra)
            self._btn_restaurar.setProperty("tipo", "secundario")
            self._btn_restaurar.setCursor(Qt.CursorShape.PointingHandCursor)
            self._btn_restaurar.setIcon(qta.icon("fa5s.undo", color="#103058"))
            self._btn_restaurar.clicked.connect(self._restaurar_respaldo)
            layout_barra.addWidget(self._btn_restaurar)

        raiz.addWidget(barra)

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

            lbl_resp = QLabel("Historial de respaldos", panel_resp)
            lbl_resp.setObjectName("tituloSeccion")
            layout_resp.addWidget(lbl_resp)

            self._tabla_respaldos = TablaBase(
                columnas=[
                    ("fecha_hora", "Fecha"),
                    ("archivo", "Archivo"),
                    ("estado", "Estado"),
                ],
                columnas_estado={"estado"},
                placeholder_busqueda="Buscar respaldo...",
                mensaje_vacio="No hay respaldos registrados todavía.",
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
        """Actualiza secciones disponibles, vista previa y lista de respaldos."""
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
        self._actualizar_tabla_respaldos()

    def _actualizar_tabla_respaldos(self) -> None:
        if self._tabla_respaldos is None:
            return
        registros: list[dict[str, object]] = list(self._historial_respaldos)
        registrados = {str(r.get("archivo", "")) for r in registros}
        carpeta = carpeta_respaldos()
        if carpeta.exists():
            archivos = sorted(
                carpeta.glob("*.backup"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            for archivo in archivos:
                if archivo.name in registrados:
                    continue
                fecha_mod = datetime.fromtimestamp(archivo.stat().st_mtime).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                registros.append(
                    {
                        "fecha_hora": fecha_mod,
                        "archivo": archivo.name,
                        "estado": "Exitoso",
                    }
                )
        self._tabla_respaldos.establecer_registros(registros)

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

        self._columnas_actuales = columnas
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

    def _resumen_filtros_actuales(self, tipo: str) -> str:
        partes: list[str] = []
        if tipo != "Incidencias":
            sec = self._combo_seccion.currentText().strip()
            partes.append(f"Sección: {sec}")
        if tipo != "Matrícula y estudiantes":
            desde = self._date_desde.date().toString("yyyy-MM-dd")
            hasta = self._date_hasta.date().toString("yyyy-MM-dd")
            partes.append(f"Período: {desde} al {hasta}")
        return " | ".join(partes)

    def _exportar_pdf(self) -> None:
        if self._tabla_preview is None:
            return
        tipo = self._combo_tipo.currentText()
        if self._permisos.solo_sus_secciones and tipo != "Asistencia":
            mostrar_toast(
                self.window(),
                "Su rol solo permite exportar reportes de asistencia.",
                nivel="error",
            )
            return

        filas = self._tabla_preview.registros_visibles()
        if not filas:
            mostrar_toast(
                self.window(),
                "No hay filas visibles en la vista previa para exportar a PDF.",
                nivel="alerta",
            )
            return

        documentos = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        ) or str(Path.home())
        slug = (
            tipo.lower()
            .replace(" ", "_")
            .replace("í", "i")
            .replace("á", "a")
        )
        sugerido = str(
            Path(documentos) / f"graci_{slug}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        )
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            f"Guardar reporte de {tipo} en PDF",
            sugerido,
            "Documentos PDF (*.pdf)",
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".pdf"):
            ruta = f"{ruta}.pdf"

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            generado = generar_pdf_reporte(
                ruta_destino=ruta,
                tipo_reporte=tipo,
                columnas=self._columnas_actuales,
                filas=filas,
                usuario=self._usuario,
                filtros_texto=self._resumen_filtros_actuales(tipo),
            )
        except Exception as exc:
            mostrar_toast(self.window(), f"Error al generar PDF: {exc}", nivel="error")
            self._lbl_resultado_sim.setText(f"No se pudo generar el PDF: {exc}")
            return
        finally:
            QApplication.restoreOverrideCursor()

        self._lbl_resultado_sim.setText(
            f"PDF exportado ({len(filas)} registros): {generado}"
        )
        mostrar_toast(self.window(), "Reporte PDF generado correctamente.", nivel="exito")

    def _crear_respaldo(self) -> None:
        if not self._permisos.crear_respaldo:
            mostrar_toast(self.window(), "Acción no permitida.", nivel="error")
            return

        carpeta = carpeta_respaldos()
        carpeta.mkdir(parents=True, exist_ok=True)
        sugerido = str(carpeta / nombre_archivo_respaldo_sugerido())
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar respaldo de base de datos",
            sugerido,
            "Respaldo PostgreSQL (*.backup)",
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".backup"):
            ruta = f"{ruta}.backup"

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ok, mensaje = ejecutar_respaldo_pg(ruta)
        finally:
            QApplication.restoreOverrideCursor()

        self._historial_respaldos.insert(
            0,
            {
                "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "archivo": Path(ruta).name,
                "estado": "Exitoso" if ok else "Error",
            },
        )
        self._actualizar_tabla_respaldos()
        self._lbl_resultado_sim.setText(mensaje)
        mostrar_toast(
            self.window(),
            mensaje,
            nivel="exito" if ok else "error",
        )

    def _restaurar_respaldo(self) -> None:
        if not self._permisos.crear_respaldo:
            mostrar_toast(self.window(), "Acción no permitida.", nivel="error")
            return

        carpeta = carpeta_respaldos()
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar respaldo para restaurar",
            str(carpeta),
            "Respaldo PostgreSQL (*.backup)",
        )
        if not ruta:
            return

        respuesta = QMessageBox.question(
            self,
            "Confirmar restauración",
            (
                f"Se restaurará la base de datos desde:\n{Path(ruta).name}\n\n"
                "Esta acción reemplazará los datos actuales. ¿Desea continuar?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if respuesta != QMessageBox.StandardButton.Yes:
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ok, mensaje = ejecutar_restauracion_pg(ruta)
        finally:
            QApplication.restoreOverrideCursor()

        self._historial_respaldos.insert(
            0,
            {
                "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "archivo": Path(ruta).name,
                "estado": "Restaurado" if ok else "Error",
            },
        )
        if ok:
            self.refrescar()
        else:
            self._actualizar_tabla_respaldos()
        self._lbl_resultado_sim.setText(mensaje)
        mostrar_toast(
            self.window(),
            mensaje,
            nivel="exito" if ok else "error",
        )
