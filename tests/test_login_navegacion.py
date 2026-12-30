"""Pruebas de inicio de sesión, registro pendiente, recuperación offline y navegación."""

from PyQt6.QtWidgets import QLineEdit

from datos.bd import PLANTILLA_ENV, asegurar_env_plantilla
from datos.repositorios_memoria import (
    AlmacenMemoria,
    RepositorioAutenticacionMemoria,
    RepositorioUsuariosMemoria,
)
from datos.repositorios_postgres import RepositorioAutenticacionPostgres
from datos.rutas import RUTA_RAIZ_DESARROLLO, ruta_datos_usuario, ruta_recurso
from ui.vistas.login_vista import LoginVista
from ui.vistas.ventana_principal import VentanaPrincipal


def test_login_validaciones_mostrar_clave_y_bloqueos(qtbot) -> None:
    almacen = AlmacenMemoria()
    repo = RepositorioAutenticacionMemoria(almacen)
    login = LoginVista(repo)
    qtbot.addWidget(login)

    # Error con campos vacíos
    login._intentar_ingresar()
    assert not login._banner_estado.isHidden()

    # Mostrar / ocultar contraseña
    assert login._input_clave.echoMode() == QLineEdit.EchoMode.Password
    login._alternar_visibilidad_clave()
    assert login._input_clave.echoMode() == QLineEdit.EchoMode.Normal
    login._alternar_visibilidad_clave()
    assert login._input_clave.echoMode() == QLineEdit.EchoMode.Password

    # Cuenta suspendida bloqueada
    login._input_correo.setText("suspendido@luisacaceres.edu.ve")
    login._input_clave.setText("DemoSusp2026!")
    login._intentar_ingresar()
    assert "suspendida" in login._texto_banner.text().lower()

    # Cuenta pendiente bloqueada hasta aprobación
    login._input_correo.setText("valeria.chirinos@luisacaceres.edu.ve")
    login._input_clave.setText("DemoPend2026!")
    login._intentar_ingresar()
    assert "pendiente" in login._texto_banner.text().lower()


def test_registro_pendiente_y_aprobacion_coordinador(qtbot) -> None:
    almacen = AlmacenMemoria()
    repo_auth = RepositorioAutenticacionMemoria(almacen)
    repo_usr = RepositorioUsuariosMemoria(almacen)
    login = LoginVista(repo_auth)
    qtbot.addWidget(login)

    # Solicitud de registro
    login._reg_nombre.setText("Sofía Briceño")
    login._reg_cedula.setText("V-26123456")
    login._reg_correo.setText("sofia.briceno@luisacaceres.edu.ve")
    login._reg_especialidad.setText("Educación Primaria - 4.º grado")
    login._reg_clave.setText("ClaveSegura2026")
    login._reg_confirmar.setText("ClaveSegura2026")
    login._enviar_registro()
    assert "pendiente" in login._texto_banner.text().lower()

    # No puede iniciar sesión mientras está Pendiente
    usr_bloqueado, err = repo_auth.autenticar(
        "sofia.briceno@luisacaceres.edu.ve",
        "ClaveSegura2026",
    )
    assert usr_bloqueado is None and err is not None
    assert "pendiente" in err.lower()

    # Sin atributos de contraseña en texto plano en AlmacenMemoria
    assert not hasattr(almacen, "claves")
    assert isinstance(almacen.hashes_clave[8], bytes)

    # Coordinador aprueba y asigna rol Docente
    aprobado, err_ap = repo_usr.aprobar_solicitud(8, "Docente")
    assert err_ap is None and aprobado is not None
    assert aprobado.estado_cuenta == "Activo"
    assert aprobado.rol == "Docente"

    # Ahora sí ingresa con la contraseña que registró
    usr_ok, err_ok = repo_auth.autenticar(
        "sofia.briceno@luisacaceres.edu.ve",
        "ClaveSegura2026",
    )
    assert err_ok is None and usr_ok is not None


def test_recuperacion_offline_clave_temporal_y_codigo_coordinador() -> None:
    almacen = AlmacenMemoria()
    repo_auth = RepositorioAutenticacionMemoria(almacen)
    repo_usr = RepositorioUsuariosMemoria(almacen)

    # 1. Contraseña temporal para docente
    clave_temp, err = repo_usr.generar_clave_temporal(3)
    assert err is None and clave_temp is not None

    usr_temp, err_login = repo_auth.autenticar("docente@luisacaceres.edu.ve", clave_temp)
    assert err_login is None and usr_temp is not None
    assert usr_temp.requiere_cambio_clave

    ok_cambio, err_cambio = repo_auth.cambiar_clave_obligatoria(
        usr_temp.id_usuario,
        "NuevaDocente2027",
        "NuevaDocente2027",
    )
    assert ok_cambio and err_cambio is None
    assert not usr_temp.requiere_cambio_clave

    # La clave temporal no vuelve a servir y la nueva sí
    u_vieja, _ = repo_auth.autenticar("docente@luisacaceres.edu.ve", clave_temp)
    assert u_vieja is None
    u_nueva, err_nueva = repo_auth.autenticar("docente@luisacaceres.edu.ve", "NuevaDocente2027")
    assert err_nueva is None and u_nueva is not None

    # 2. Código único de recuperación del Coordinador
    codigo, err_cod = repo_usr.generar_codigo_recuperacion_coordinador(1)
    assert err_cod is None and codigo is not None
    assert repo_usr.tiene_codigo_recuperacion_activo()

    coord, err_rec = repo_auth.recuperar_coordinador_con_codigo(
        "coordinador@luisacaceres.edu.ve",
        codigo,
        "CoordNueva2027",
        "CoordNueva2027",
    )
    assert err_rec is None and coord is not None
    assert not repo_usr.tiene_codigo_recuperacion_activo()

    # El código es de un solo uso: un segundo intento falla
    coord_2, err_rec_2 = repo_auth.recuperar_coordinador_con_codigo(
        "coordinador@luisacaceres.edu.ve",
        codigo,
        "OtraClave2027",
        "OtraClave2027",
    )
    assert coord_2 is None and err_rec_2 is not None

    # Ingresa con la nueva contraseña
    coord_login, err_login_c = repo_auth.autenticar(
        "coordinador@luisacaceres.edu.ve",
        "CoordNueva2027",
    )
    assert err_login_c is None and coord_login is not None


def test_permisos_menu_por_rol_y_rutas_empaquetado(qtbot) -> None:
    almacen = AlmacenMemoria()
    repo = RepositorioAutenticacionMemoria(almacen)

    assert ruta_recurso("ui", "tema.qss").exists()
    assert ruta_recurso("assets", "logo_transparente.png").exists()
    assert ruta_recurso("assets", "logo_libro.png").exists()
    assert ruta_recurso("assets", "graci.ico").exists()
    assert RUTA_RAIZ_DESARROLLO not in ruta_datos_usuario().parents

    casos = [
        ("coordinador@luisacaceres.edu.ve", "DemoCoord2026!", True),
        ("administracion@luisacaceres.edu.ve", "DemoAdmin2026!", False),
        ("docente@luisacaceres.edu.ve", "DemoDocente2026!", False),
    ]

    for correo, clave, debe_ver_usuarios in casos:
        usuario, error = repo.autenticar(correo, clave)
        assert error is None and usuario is not None

        ventana = VentanaPrincipal(usuario, almacen=almacen)
        qtbot.addWidget(ventana)
        assert ("usuarios" in ventana.modulos_visibles) == debe_ver_usuarios

        # Menú inicia estrecho y puede expandirse/contraerse
        assert not ventana.barra_lateral.esta_expandido
        ventana._alternar_menu()
        assert ventana.barra_lateral.esta_expandido
        ventana.close()


def test_primer_coordinador_env_y_error_postgres(monkeypatch, tmp_path, qtbot) -> None:
    # 1. Plantilla .env sin sobrescribir si ya existe
    env_ficticio = tmp_path / ".env"
    monkeypatch.setattr("datos.bd.ruta_archivo_env", lambda: env_ficticio)
    creado = asegurar_env_plantilla()
    assert creado == env_ficticio
    assert env_ficticio.read_text(encoding="utf-8") == PLANTILLA_ENV
    env_ficticio.write_text("DB_PASSWORD=mi_clave_local\n", encoding="utf-8")
    asegurar_env_plantilla()
    assert env_ficticio.read_text(encoding="utf-8") == "DB_PASSWORD=mi_clave_local\n"

    # 2. Creación del primer Coordinador cuando no hay usuarios
    almacen = AlmacenMemoria()
    almacen.usuarios.clear()
    almacen.hashes_clave.clear()
    almacen.hashes_codigos_coord.clear()
    repo_mem = RepositorioAutenticacionMemoria(almacen)
    login = LoginVista(repo_mem)
    qtbot.addWidget(login)
    assert login._stack_acceso.currentIndex() == 1

    coord, codigo, err = repo_mem.crear_primer_coordinador(
        "V-14258963",
        "Carmen Mendoza",
        "coordinador@luisacaceres.edu.ve",
        "Coordinación Académica",
        "CoordSegura2026",
        "CoordSegura2026",
    )
    assert err is None and coord is not None and codigo is not None
    assert repo_mem.hay_usuarios() == (True, None)

    # 3. Mensaje claro si PostgreSQL no conecta
    monkeypatch.setenv("DB_PORT", "59999")
    monkeypatch.setenv("DB_PASSWORD", "x")
    env_vacio = tmp_path / "vacio.env"
    env_vacio.write_text("", encoding="utf-8")
    monkeypatch.setattr("datos.bd.ruta_archivo_env", lambda: env_vacio)
    repo_pg = RepositorioAutenticacionPostgres()
    hay, err_pg = repo_pg.hay_usuarios()
    assert hay is True and err_pg is not None and "PostgreSQL" in err_pg
