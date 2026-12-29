"""Pruebas funcionales de los módulos gráficos rediseñados de GRACI."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from datos.repositorios_memoria import AlmacenMemoria, RepositorioAutenticacionMemoria
from ia.clasificador import ClasificadorIncidenciasSimulado
from ui.vistas.ventana_principal import VentanaPrincipal


def _abrir_ventana_como(qtbot, almacen: AlmacenMemoria, correo: str, clave: str) -> VentanaPrincipal:
    repo_auth = RepositorioAutenticacionMemoria(almacen)
    usuario, error = repo_auth.autenticar(correo, clave)
    assert error is None and usuario is not None
    ventana = VentanaPrincipal(usuario, almacen=almacen)
    qtbot.addWidget(ventana)
    return ventana


def test_panel_redisenado_y_filtros_tabla(qtbot) -> None:
    almacen = AlmacenMemoria()
    ventana = _abrir_ventana_como(qtbot, almacen, "coordinador@luisacaceres.edu.ve", "DemoCoord2026!")
    ventana.show()
    qtbot.wait(100)
    panel = ventana.obtener_vista("panel")
    assert panel is not None
    assert panel._tabla_incidencias.proxy.rowCount() == 5
    assert "WhatsApp" in panel._btn_whatsapp.text()

    # Cambiar rango del gráfico suave con ventana visible
    for rango in ("15D", "Mes", "5D"):
        panel._tarjeta_grafico._seleccionar_rango(rango)
        qtbot.wait(60)
    assert panel._tarjeta_grafico._rango_actual == "5D"

    panel._tabla_incidencias._input_busqueda.setText("TextoInexistenteXYZ")
    assert panel._tabla_incidencias.proxy.rowCount() == 0
    assert panel._tabla_incidencias._stack.currentIndex() == 1

    panel._tabla_incidencias.limpiar_filtros()
    assert panel._tabla_incidencias.proxy.rowCount() == 5


def test_usuarios_y_datos_escolares_permisos(qtbot) -> None:
    almacen = AlmacenMemoria()
    win_coord = _abrir_ventana_como(qtbot, almacen, "coordinador@luisacaceres.edu.ve", "DemoCoord2026!")
    win_coord.navegar_a("usuarios")
    usr_v = win_coord.obtener_vista("usuarios")
    assert usr_v is not None

    nuevo, err = usr_v._repositorio.crear_usuario(
        "V-24888999",
        "Elena Villasmil",
        "elena@luisacaceres.edu.ve",
        "Personal administrativo",
        "Control de Estudios",
        "DemoAdmin2026!",
    )
    assert err is None and nuevo is not None
    _, err_self = usr_v._repositorio.cambiar_estado_usuario(1, 1)
    assert err_self is not None

    # Docente solo consulta sus secciones asignadas
    win_doc = _abrir_ventana_como(qtbot, almacen, "docente@luisacaceres.edu.ve", "DemoDocente2026!")
    win_doc.navegar_a("datos_escolares")
    esc_doc = win_doc.obtener_vista("datos_escolares")
    assert esc_doc is not None
    assert not esc_doc._puede_editar
    assert esc_doc._tabla_secciones.proxy.rowCount() == 2


def test_asistencia_y_comunicacion(qtbot) -> None:
    almacen = AlmacenMemoria()
    ventana = _abrir_ventana_como(qtbot, almacen, "docente@luisacaceres.edu.ve", "DemoDocente2026!")

    ventana.navegar_a("asistencia")
    asist_v = ventana.obtener_vista("asistencia")
    assert asist_v is not None
    assert asist_v._combo_seccion.count() == 2

    idx_estado = asist_v._modelo_planilla.index(0, 2)
    assert asist_v._modelo_planilla.setData(idx_estado, "Justificado", Qt.ItemDataRole.EditRole)
    asist_v._guardar_planilla()
    assert asist_v._tabla_historial.proxy.rowCount() >= 4

    ventana.navegar_a("comunicacion")
    com_v = ventana.obtener_vista("comunicacion")
    assert com_v is not None
    com_v._enviar_horario_a_whatsapp()
    texto = com_v._preview_whatsapp.toPlainText()
    assert "Colegio Luisa" in texto
    com_v._copiar_texto_whatsapp()
    assert QApplication.clipboard().text() == texto


def test_clasificador_incidencias_y_reportes_por_rol(qtbot) -> None:
    clasificador = ClasificadorIncidenciasSimulado()
    sug = clasificador.sugerir("El bombillo del aula no enciende", "Aula 2-A")
    assert sug.categoria == "Electricidad"
    assert sug.etiqueta_origen == "Sugerencia de ejemplo"
    assert sug.confianza_porcentaje >= 70

    almacen = AlmacenMemoria()
    win_coord = _abrir_ventana_como(qtbot, almacen, "coordinador@luisacaceres.edu.ve", "DemoCoord2026!")
    win_coord.navegar_a("incidencias")
    inc_v = win_coord.obtener_vista("incidencias")
    assert inc_v is not None

    inc_v._input_descripcion.setPlainText("El lavamanos del baño gotea sin parar")
    inc_v._input_ubicacion.setText("Baños de Primaria")
    inc_v._sugerir_categoria()
    assert "Sugerencia de ejemplo" in inc_v._lbl_rotulo_sugerencia.text()
    assert "Agua y plomería" in inc_v._lbl_rotulo_sugerencia.text()
    inc_v._confirmar_sugerencia()
    assert inc_v._combo_categoria.currentText() == "Agua y plomería"

    hist_inicial = inc_v._tabla_historial.proxy.rowCount()
    inc_v._guardar_incidencia()
    assert inc_v._tabla_incidencias.proxy.rowCount() == 6
    assert inc_v._tabla_historial.proxy.rowCount() == hist_inicial + 1

    # Reportes y respaldo simulado para Coordinador
    win_coord.navegar_a("reportes")
    rep_coord = win_coord.obtener_vista("reportes")
    assert rep_coord is not None
    assert rep_coord._combo_tipo.count() == 3
    rep_coord._crear_respaldo_simulado()
    assert rep_coord._tabla_respaldos is not None
    assert rep_coord._tabla_respaldos.proxy.rowCount() == 1
    rep_coord._exportar_pdf_simulado()
    assert "simulada" in rep_coord._lbl_resultado_sim.text().lower()

    # Docente solo exporta asistencia de sus secciones y no tiene respaldo
    win_doc = _abrir_ventana_como(qtbot, almacen, "docente@luisacaceres.edu.ve", "DemoDocente2026!")
    win_doc.navegar_a("reportes")
    rep_doc = win_doc.obtener_vista("reportes")
    assert rep_doc is not None
    assert rep_doc._combo_tipo.count() == 1
    assert rep_doc._combo_tipo.currentText() == "Asistencia"
    assert rep_doc._tabla_respaldos is None
