"""Pruebas de integración sobre la base PostgreSQL graci_prueba (nunca graci_app)."""

from datetime import date
from pathlib import Path

import pytest

from datos.bd import conectar_postgres, obtener_configuracion_bd
from datos.reportes_pdf import generar_pdf_reporte
from datos.repositorios_postgres import (
    RepositorioAsistenciaPostgres,
    RepositorioAutenticacionPostgres,
    RepositorioComunicacionPostgres,
    RepositorioEscolarPostgres,
    RepositorioIncidenciasPostgres,
    RepositorioPanelPostgres,
    RepositorioReportesPostgres,
    RepositorioUsuariosPostgres,
)
from datos.respaldo_pg import (
    ejecutar_respaldo_pg,
    ejecutar_restauracion_pg,
    localizar_herramienta_pg,
)
from ia.clasificador import ClasificadorIncidenciasModelo
from ui.vistas.reportes_vista import ReportesVista


def _reiniciar_esquema_graci_prueba() -> None:
    cfg = obtener_configuracion_bd()
    assert cfg["dbname"] == "graci_prueba", "Solo se permite probar contra graci_prueba."
    sql_utf8 = Path("Database/schema_graci.sql").read_text(encoding="utf-8")
    with conectar_postgres() as conn:
        with conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;")
            cur.execute(sql_utf8)
        conn.commit()


@pytest.fixture
def bd_prueba():
    _reiniciar_esquema_graci_prueba()
    return obtener_configuracion_bd()


@pytest.mark.timeout(45)
def test_integracion_completa_graci_prueba_y_tildes(bd_prueba, tmp_path, monkeypatch, qtbot) -> None:
    assert bd_prueba["dbname"] == "graci_prueba"

    repo_auth = RepositorioAutenticacionPostgres()
    repo_usr = RepositorioUsuariosPostgres()
    repo_esc = RepositorioEscolarPostgres()
    repo_asist = RepositorioAsistenciaPostgres()
    repo_com = RepositorioComunicacionPostgres()
    repo_inc = RepositorioIncidenciasPostgres()
    repo_panel = RepositorioPanelPostgres(repo_inc)
    repo_rep = RepositorioReportesPostgres()

    # 1. Acceso: primer Coordinador, recuperación y aprobación de docente
    hay, err = repo_auth.hay_usuarios()
    assert err is None and not hay

    coord, cod_coord, err_c = repo_auth.crear_primer_coordinador(
        "V-14111222",
        "Carmen Mendoza",
        "coordinador.prueba@luisacaceres.edu.ve",
        "Coordinación Académica",
        "CoordPrueba2026!",
        "CoordPrueba2026!",
    )
    assert err_c is None and coord is not None and cod_coord is not None

    coord_rec, err_rec = repo_auth.recuperar_coordinador_con_codigo(
        "coordinador.prueba@luisacaceres.edu.ve",
        cod_coord,
        "CoordNueva2026!",
        "CoordNueva2026!",
    )
    assert err_rec is None and coord_rec is not None

    sol, err_sol = repo_auth.registrar_solicitud(
        "E-26333444",
        "Sofía Briceño",
        "sofia.prueba@luisacaceres.edu.ve",
        "Educación Primaria",
        "DocPrueba2026!",
        "DocPrueba2026!",
    )
    assert err_sol is None and sol is not None
    assert repo_auth.autenticar("sofia.prueba@luisacaceres.edu.ve", "DocPrueba2026!")[0] is None

    doc_aprob, err_ap = repo_usr.aprobar_solicitud(sol.id_usuario, "Docente")
    assert err_ap is None and doc_aprob is not None

    clave_temp, err_tmp = repo_usr.generar_clave_temporal(doc_aprob.id_usuario)
    assert err_tmp is None and clave_temp is not None
    usr_tmp, err_login_tmp = repo_auth.autenticar("sofia.prueba@luisacaceres.edu.ve", clave_temp)
    assert err_login_tmp is None and usr_tmp is not None and usr_tmp.requiere_cambio_clave
    ok_cambio, err_cambio = repo_auth.cambiar_clave_obligatoria(
        usr_tmp.id_usuario,
        "DocDefinitiva2026!",
        "DocDefinitiva2026!",
    )
    assert ok_cambio and err_cambio is None

    # 2. Datos escolares con tildes (Mañana) y matrícula
    est, err_est = repo_esc.crear_estudiante("Andrés Márquez", "CE-1122334455", "2016-05-12")
    assert err_est is None and est is not None

    docentes = repo_esc.listar_docentes(coord)
    assert len(docentes) == 1
    id_docente = int(docentes[0]["id_docente"])

    sec, err_sec = repo_esc.crear_seccion("Sección 4-A", "4.º grado", "Mañana", id_docente)
    assert err_sec is None and sec is not None and sec.turno == "Mañana"

    ok_mat, err_mat = repo_esc.matricular_estudiante(
        est.id_estudiante,
        sec.id_seccion,
        date.today().isoformat(),
    )
    assert ok_mat and err_mat is None
    assert len(repo_esc.listar_secciones(doc_aprob)) == 1

    # 3. Asistencia real con tildes
    hoy = date.today().isoformat()
    planilla = repo_asist.cargar_planilla_fecha(sec.id_seccion, hoy)
    assert len(planilla) == 1
    planilla[0]["estado"] = "Justificado"
    planilla[0]["observacion"] = "Permiso médico de la mañana"
    guardados, err_asist = repo_asist.guardar_planilla_fecha(sec.id_seccion, hoy, planilla)
    assert err_asist is None and guardados == 1
    assert len(repo_asist.listar_historial(doc_aprob)) == 1

    # 4. Comunicación con tildes (Miércoles)
    hor, err_hor = repo_com.crear_horario(
        sec.id_seccion,
        "Miércoles",
        "07:30",
        "09:00",
        "Matemática Básica",
    )
    assert err_hor is None and hor is not None and hor.dia_semana == "Miércoles"
    assert "Miércoles" in repo_com.construir_texto_whatsapp_horario(sec.id_seccion)

    act, err_act = repo_com.crear_actividad(
        sec.id_seccion,
        doc_aprob.id_usuario,
        "Exposición de Ciencias",
        "Presentación de maquetas del sistema solar.",
        hoy,
    )
    assert err_act is None and act is not None
    assert "Exposición" in repo_com.construir_texto_whatsapp_actividad(act.id_actividad)

    av, err_av = repo_com.crear_aviso(
        coord.id_usuario,
        "Reunión de representantes",
        "Convocatoria para el día viernes a las 8:00 a. m.",
        "WhatsApp (copia manual)",
        "Publicado",
    )
    assert err_av is None and av is not None
    assert "Reunión" in repo_com.construir_texto_whatsapp_aviso(av.id_aviso)

    # 5. Incidencias con tildes (En revisión) y clasificador
    clasificador = ClasificadorIncidenciasModelo()
    sug = clasificador.sugerir("Hay un cortocircuito en el tablero eléctrico", "Pasillo")
    assert sug.categoria == "Electricidad"

    inc, err_inc = repo_inc.crear_incidencia(
        doc_aprob,
        "Tubería rota en el lavamanos principal",
        "Baño planta baja",
        "Agua y plomería",
        hoy,
        "Abierta",
    )
    assert err_inc is None and inc is not None

    inc_upd, err_upd = repo_inc.actualizar_incidencia(
        inc.id_incidencia,
        coord,
        "Tubería rota en el lavamanos principal (material solicitado)",
        "Baño planta baja",
        "Agua y plomería",
        hoy,
        "En revisión",
    )
    assert err_upd is None and inc_upd is not None and inc_upd.estado_seguimiento == "En revisión"
    assert len(repo_inc.listar_historial(inc.id_incidencia)) == 2

    # 6. Panel real desde PostgreSQL
    resumen = repo_panel.obtener_resumen(coord)
    assert resumen.total_estudiantes_activos == 1
    assert resumen.presentes_hoy == 1
    assert resumen.asistencia_hoy_porcentaje == 100
    assert resumen.incidencias_pendientes == 1
    assert resumen.avisos_publicados == 1
    assert len(repo_panel.listar_incidencias_recientes()) == 1

    # 7. Reportes PDF reales y control de rol Docente
    filas_asist = repo_rep.consultar_reporte_asistencia(doc_aprob, "Sección 4-A", hoy, hoy)
    assert len(filas_asist) == 1
    pdf_asist = tmp_path / "asistencia_pg.pdf"
    generar_pdf_reporte(
        str(pdf_asist),
        "Asistencia",
        [
            ("fecha", "Fecha"),
            ("seccion", "Sección"),
            ("documento", "Documento"),
            ("estudiante", "Estudiante"),
            ("estado", "Estado"),
            ("observacion", "Observación"),
        ],
        filas_asist,
        doc_aprob,
        "Sección: Sección 4-A",
    )
    assert pdf_asist.is_file() and pdf_asist.read_bytes().startswith(b"%PDF-")

    with pytest.raises(PermissionError):
        generar_pdf_reporte(
            str(tmp_path / "prohibido.pdf"),
            "Incidencias",
            [("descripcion", "Descripción")],
            [{"descripcion": "No permitido"}],
            doc_aprob,
        )

    filas_inc = repo_rep.consultar_reporte_incidencias(hoy, hoy)
    assert len(filas_inc) == 1 and filas_inc[0]["estado"] == "En revisión"
    pdf_inc = tmp_path / "incidencias_pg.pdf"
    generar_pdf_reporte(
        str(pdf_inc),
        "Incidencias",
        [
            ("fecha", "Fecha"),
            ("ubicacion", "Ubicación"),
            ("categoria", "Categoría"),
            ("descripcion", "Descripción"),
            ("reportado_por", "Reportado por"),
            ("estado", "Estado"),
        ],
        filas_inc,
        coord,
    )
    assert pdf_inc.is_file() and pdf_inc.read_bytes().startswith(b"%PDF-")

    # 8. Respaldo y restauración real con pg_dump / pg_restore en graci_prueba
    assert localizar_herramienta_pg("pg_dump") is not None
    assert localizar_herramienta_pg("pg_restore") is not None

    archivo_backup = tmp_path / "prueba_graci.backup"
    ok_dump, msg_dump = ejecutar_respaldo_pg(str(archivo_backup))
    assert ok_dump, msg_dump
    assert archivo_backup.is_file() and archivo_backup.stat().st_size > 0

    # Insertar un registro posterior al respaldo y restaurar para comprobar rollback real
    inc_extra, err_extra = repo_inc.crear_incidencia(
        coord,
        "Registro posterior al respaldo",
        "Patio central",
        "Otros",
        hoy,
        "Abierta",
    )
    assert err_extra is None and inc_extra is not None
    assert len(repo_inc.listar_incidencias()) == 2

    # También probar el flujo de ReportesVista con confirmación antes de restaurar
    rep_vista = ReportesVista(coord, repo_rep)
    qtbot.addWidget(rep_vista)
    monkeypatch.setattr(
        "ui.vistas.reportes_vista.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(archivo_backup), "Respaldo PostgreSQL (*.backup)"),
    )
    monkeypatch.setattr(
        "ui.vistas.reportes_vista.QMessageBox.question",
        lambda *args, **kwargs: pytest.importorskip("PyQt6.QtWidgets").QMessageBox.StandardButton.Yes,
    )
    rep_vista._restaurar_respaldo()
    assert len(repo_inc.listar_incidencias()) == 1
