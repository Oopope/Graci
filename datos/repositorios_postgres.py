"""Repositorios PostgreSQL (psycopg + bcrypt) para acceso y gestión de usuarios."""

from datetime import date, timedelta
import re
import secrets

import psycopg

from datos.bd import conectar_postgres, mensaje_error_conexion
from datos.datos_ejemplo import hashear_clave, verificar_clave
from datos.modelos import (
    ActividadEscolar,
    AsistenciaDiaSemana,
    AvisoInstitucional,
    CANALES_AVISO,
    CATEGORIAS_INCIDENCIA,
    DIAS_SEMANA,
    Docente,
    ESTADOS_ASISTENCIA,
    ESTADOS_AVISO,
    ESTADOS_INCIDENCIA,
    Estudiante,
    HorarioClase,
    Incidencia,
    NOMBRE_INSTITUCION,
    ROLES_SISTEMA,
    ResumenPanel,
    Seccion,
    Usuario,
)
from datos.repositorio_base import (
    RepositorioAsistenciaBase,
    RepositorioAutenticacionBase,
    RepositorioComunicacionBase,
    RepositorioEscolarBase,
    RepositorioIncidenciasBase,
    RepositorioPanelBase,
    RepositorioReportesBase,
    RepositorioUsuariosBase,
)
from datos.repositorios_memoria import validar_fortaleza_clave

_PATRON_CEDULA = re.compile(r"^[VE]-\d{6,9}$")
_PATRON_DOC_ESTUDIANTE = re.compile(r"^(?:[VE]-\d{6,9}|CE-\d{8,14})$")
_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _hash_texto(valor: str) -> str:
    """Devuelve el hash bcrypt codificado en UTF-8 para guardar en VARCHAR(255)."""
    return hashear_clave(valor).decode("utf-8")


def _verificar_hash_texto(valor: str, hash_bd: str | None) -> bool:
    """Verifica una contraseña o código contra su hash almacenado en PostgreSQL."""
    if not hash_bd:
        return False
    return verificar_clave(valor, hash_bd.encode("utf-8"))


def _fila_a_usuario(fila: tuple) -> Usuario:
    return Usuario(
        id_usuario=int(fila[0]),
        cedula=str(fila[1]),
        nombre=str(fila[2]),
        correo=str(fila[3]),
        rol=str(fila[4]),
        especialidad=str(fila[5] or ""),
        requiere_cambio_clave=bool(fila[6]),
        estado_cuenta=str(fila[7]),
        activo=bool(fila[8]),
    )


def _validar_datos_usuario(
    cedula: str,
    nombre: str,
    correo: str,
) -> tuple[str, str, str, str | None]:
    ced = cedula.strip().upper()
    nom = nombre.strip()
    cor = correo.strip().lower()
    if not nom:
        return ced, nom, cor, "El nombre completo es obligatorio."
    if not _PATRON_CEDULA.match(ced):
        return ced, nom, cor, "La cédula debe tener formato V-12345678 o E-12345678."
    if not _PATRON_CORREO.match(cor):
        return ced, nom, cor, "Ingrese un correo electrónico válido."
    return ced, nom, cor, None


class RepositorioAutenticacionPostgres(RepositorioAutenticacionBase):
    """Autenticación, registro pendiente y recuperación offline sobre graci_app."""

    def hay_usuarios(self) -> tuple[bool, str | None]:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute("SELECT EXISTS(SELECT 1 FROM usuarios);")
                existe = bool(cur.fetchone()[0])
                return existe, None
        except psycopg.Error as exc:
            return True, mensaje_error_conexion(exc)

    def crear_primer_coordinador(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, None, err
        err_clave = validar_fortaleza_clave(clave)
        if err_clave:
            return None, None, err_clave
        if clave != confirmar_clave:
            return None, None, "Las contraseñas no coinciden."

        codigo = f"GRACI-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        clave_hash = _hash_texto(clave)
        codigo_hash = _hash_texto(codigo)
        esp = especialidad.strip() or "Coordinación Académica"

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM usuarios;")
                    if int(cur.fetchone()[0]) > 0:
                        return None, None, "Ya existe al menos un usuario registrado en la base."
                    cur.execute(
                        """
                        INSERT INTO usuarios (
                            cedula, nombre, correo, rol, especialidad,
                            contrasena_hash, requiere_cambio_clave,
                            codigo_recuperacion_hash, estado_cuenta, activo
                        )
                        VALUES (%s, %s, %s, 'Coordinador', %s, %s, FALSE, %s, 'Activo', TRUE)
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (ced, nom, cor, esp, clave_hash, codigo_hash),
                    )
                    usuario = _fila_a_usuario(cur.fetchone())
                conn.commit()
            return usuario, codigo, None
        except psycopg.Error as exc:
            return None, None, mensaje_error_conexion(exc)

    def autenticar(self, correo: str, clave: str) -> tuple[Usuario | None, str | None]:
        correo_limpio = correo.strip().lower()
        if not correo_limpio:
            return None, "Ingrese su correo electrónico institucional."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "El formato del correo electrónico no es válido."
        if not clave:
            return None, "Ingrese su contraseña."

        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_usuario, cedula, nombre, correo, rol, especialidad,
                           requiere_cambio_clave, estado_cuenta, activo,
                           contrasena_hash, clave_temporal_hash
                    FROM usuarios
                    WHERE LOWER(correo) = %s
                    LIMIT 1;
                    """,
                    (correo_limpio,),
                )
                fila = cur.fetchone()
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

        if fila is None:
            return None, "Correo o contraseña incorrectos."

        usuario = _fila_a_usuario(fila[:9])
        contrasena_hash = fila[9]
        clave_temp_hash = fila[10]

        if usuario.estado_cuenta == "Pendiente":
            return (
                None,
                "Tu solicitud de registro está pendiente de aprobación por el Coordinador.",
            )
        if usuario.estado_cuenta == "Suspendido" or not usuario.activo:
            return (
                None,
                "Esta cuenta se encuentra suspendida. Contacte a Coordinación.",
            )

        if _verificar_hash_texto(clave, clave_temp_hash):
            usuario.requiere_cambio_clave = True
            return usuario, None

        if _verificar_hash_texto(clave, contrasena_hash):
            return usuario, None

        return None, "Correo o contraseña incorrectos."

    def listar_cuentas_prueba(self) -> list[Usuario]:
        """La aplicación conectada a PostgreSQL no expone cuentas de demostración."""
        return []

    def registrar_solicitud(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, err
        err_clave = validar_fortaleza_clave(clave)
        if err_clave:
            return None, err_clave
        if clave != confirmar_clave:
            return None, "Las contraseñas no coinciden."

        clave_hash = _hash_texto(clave)
        esp = especialidad.strip() or "Por definir"

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE UPPER(cedula) = %s LIMIT 1;",
                        (ced,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe una cuenta o solicitud con esa cédula."

                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE LOWER(correo) = %s LIMIT 1;",
                        (cor,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe una cuenta o solicitud con ese correo."

                    cur.execute(
                        """
                        INSERT INTO usuarios (
                            cedula, nombre, correo, rol, especialidad,
                            contrasena_hash, requiere_cambio_clave, estado_cuenta, activo
                        )
                        VALUES (%s, %s, %s, 'Sin asignar', %s, %s, FALSE, 'Pendiente', FALSE)
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (ced, nom, cor, esp, clave_hash),
                    )
                    nuevo = _fila_a_usuario(cur.fetchone())
                conn.commit()
            return nuevo, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def cambiar_clave_obligatoria(
        self,
        id_usuario: int,
        nueva_clave: str,
        confirmar_clave: str,
    ) -> tuple[bool, str | None]:
        err_clave = validar_fortaleza_clave(nueva_clave)
        if err_clave:
            return False, err_clave
        if nueva_clave != confirmar_clave:
            return False, "Las contraseñas no coinciden."

        nuevo_hash = _hash_texto(nueva_clave)
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE usuarios
                        SET contrasena_hash = %s,
                            clave_temporal_hash = NULL,
                            requiere_cambio_clave = FALSE,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s;
                        """,
                        (nuevo_hash, id_usuario),
                    )
                    if cur.rowcount == 0:
                        return False, "Usuario no encontrado."
                conn.commit()
            return True, None
        except psycopg.Error as exc:
            return False, mensaje_error_conexion(exc)

    def recuperar_coordinador_con_codigo(
        self,
        correo: str,
        codigo: str,
        nueva_clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None]:
        correo_limpio = correo.strip().lower()
        codigo_limpio = codigo.strip().upper()
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "Ingrese el correo electrónico del Coordinador."
        if not codigo_limpio:
            return None, "Ingrese el código de recuperación de un solo uso."

        err_clave = validar_fortaleza_clave(nueva_clave)
        if err_clave:
            return None, err_clave
        if nueva_clave != confirmar_clave:
            return None, "Las contraseñas no coinciden."

        nuevo_hash = _hash_texto(nueva_clave)
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT id_usuario, cedula, nombre, correo, rol, especialidad,
                               requiere_cambio_clave, estado_cuenta, activo,
                               codigo_recuperacion_hash
                        FROM usuarios
                        WHERE LOWER(correo) = %s
                          AND rol = 'Coordinador'
                          AND activo = TRUE
                        LIMIT 1;
                        """,
                        (correo_limpio,),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "No existe un Coordinador activo con ese correo electrónico."
                    if not _verificar_hash_texto(codigo_limpio, fila[9]):
                        return (
                            None,
                            "Código de recuperación inválido o ya utilizado. Genere uno en Usuarios y permisos.",
                        )

                    cur.execute(
                        """
                        UPDATE usuarios
                        SET contrasena_hash = %s,
                            clave_temporal_hash = NULL,
                            requiere_cambio_clave = FALSE,
                            codigo_recuperacion_hash = NULL,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (nuevo_hash, int(fila[0])),
                    )
                    coord = _fila_a_usuario(cur.fetchone())
                conn.commit()
            return coord, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)


class RepositorioUsuariosPostgres(RepositorioUsuariosBase):
    """Administración de usuarios, aprobaciones y recuperación sobre graci_app."""

    def __init__(self) -> None:
        self.ultimo_error: str | None = None

    def _sincronizar_docente(
        self,
        cur: psycopg.Cursor,
        id_usuario: int,
        rol: str,
        especialidad: str,
        activo: bool,
    ) -> None:
        if rol == "Docente":
            cur.execute(
                """
                INSERT INTO docentes (id_usuario, especialidad, activo)
                VALUES (%s, %s, %s)
                ON CONFLICT (id_usuario) DO UPDATE
                  SET especialidad = EXCLUDED.especialidad,
                      activo = EXCLUDED.activo;
                """,
                (id_usuario, especialidad or "Educación Primaria", activo),
            )
        else:
            cur.execute(
                "UPDATE docentes SET activo = FALSE WHERE id_usuario = %s;",
                (id_usuario,),
            )

    def listar_usuarios(self) -> list[Usuario]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_usuario, cedula, nombre, correo, rol, especialidad,
                           requiere_cambio_clave, estado_cuenta, activo
                    FROM usuarios
                    ORDER BY id_usuario;
                    """
                )
                return [_fila_a_usuario(fila) for fila in cur.fetchall()]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_usuario(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
        clave_ficticia: str,
    ) -> tuple[Usuario | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, err
        if rol not in ROLES_SISTEMA:
            return None, "Seleccione un rol válido."
        err_clave = validar_fortaleza_clave(clave_ficticia)
        if err_clave:
            return None, err_clave

        clave_hash = _hash_texto(clave_ficticia)
        esp = especialidad.strip()
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE UPPER(cedula) = %s LIMIT 1;",
                        (ced,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un usuario con esa cédula."

                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE LOWER(correo) = %s LIMIT 1;",
                        (cor,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un usuario con ese correo electrónico."

                    cur.execute(
                        """
                        INSERT INTO usuarios (
                            cedula, nombre, correo, rol, especialidad,
                            contrasena_hash, requiere_cambio_clave, estado_cuenta, activo
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, FALSE, 'Activo', TRUE)
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (ced, nom, cor, rol, esp, clave_hash),
                    )
                    nuevo = _fila_a_usuario(cur.fetchone())
                    self._sincronizar_docente(cur, nuevo.id_usuario, rol, esp, True)
                conn.commit()
            return nuevo, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_usuario(
        self,
        id_usuario: int,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
    ) -> tuple[Usuario | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, err
        if rol not in (*ROLES_SISTEMA, "Sin asignar"):
            return None, "Seleccione un rol válido."
        esp = especialidad.strip()

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE UPPER(cedula) = %s AND id_usuario <> %s LIMIT 1;",
                        (ced, id_usuario),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un usuario con esa cédula."

                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE LOWER(correo) = %s AND id_usuario <> %s LIMIT 1;",
                        (cor, id_usuario),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un usuario con ese correo electrónico."

                    cur.execute(
                        """
                        UPDATE usuarios
                        SET cedula = %s,
                            nombre = %s,
                            correo = %s,
                            rol = %s,
                            especialidad = %s,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (ced, nom, cor, rol, esp, id_usuario),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "No se encontró el usuario seleccionado."
                    actualizado = _fila_a_usuario(fila)
                    self._sincronizar_docente(
                        cur,
                        actualizado.id_usuario,
                        actualizado.rol,
                        actualizado.especialidad,
                        actualizado.activo,
                    )
                conn.commit()
            return actualizado, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def cambiar_estado_usuario(
        self,
        id_usuario: int,
        id_usuario_actual: int,
    ) -> tuple[Usuario | None, str | None]:
        if id_usuario == id_usuario_actual:
            return None, "No puedes suspender la cuenta con la que iniciaste sesión."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT activo, estado_cuenta, rol, especialidad FROM usuarios WHERE id_usuario = %s;",
                        (id_usuario,),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "Usuario no encontrado."
                    if fila[1] == "Pendiente":
                        return None, "Las solicitudes pendientes deben aprobarse antes de activar o suspender."
                    nuevo_activo = not bool(fila[0])
                    nuevo_estado = "Activo" if nuevo_activo else "Suspendido"
                    cur.execute(
                        """
                        UPDATE usuarios
                        SET activo = %s,
                            estado_cuenta = %s,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (nuevo_activo, nuevo_estado, id_usuario),
                    )
                    actualizado = _fila_a_usuario(cur.fetchone())
                    self._sincronizar_docente(
                        cur,
                        actualizado.id_usuario,
                        actualizado.rol,
                        actualizado.especialidad,
                        actualizado.activo,
                    )
                conn.commit()
            return actualizado, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def aprobar_solicitud(
        self,
        id_usuario: int,
        rol_asignado: str,
    ) -> tuple[Usuario | None, str | None]:
        if rol_asignado not in ROLES_SISTEMA:
            return None, "Seleccione un rol válido."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE usuarios
                        SET rol = %s,
                            activo = TRUE,
                            estado_cuenta = 'Activo',
                            actualizado_en = NOW()
                        WHERE id_usuario = %s AND estado_cuenta = 'Pendiente'
                        RETURNING id_usuario, cedula, nombre, correo, rol, especialidad,
                                  requiere_cambio_clave, estado_cuenta, activo;
                        """,
                        (rol_asignado, id_usuario),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "El usuario seleccionado no está pendiente de aprobación."
                    aprobado = _fila_a_usuario(fila)
                    self._sincronizar_docente(
                        cur,
                        aprobado.id_usuario,
                        aprobado.rol,
                        aprobado.especialidad,
                        True,
                    )
                conn.commit()
            return aprobado, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def rechazar_solicitud(self, id_usuario: int) -> tuple[bool, str | None]:
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "DELETE FROM usuarios WHERE id_usuario = %s AND estado_cuenta = 'Pendiente';",
                        (id_usuario,),
                    )
                    if cur.rowcount == 0:
                        return False, "Solo se pueden rechazar solicitudes en estado Pendiente."
                conn.commit()
            return True, None
        except psycopg.Error as exc:
            return False, mensaje_error_conexion(exc)

    def generar_clave_temporal(
        self,
        id_usuario: int,
    ) -> tuple[str | None, str | None]:
        sufijo = secrets.token_hex(3).upper()
        clave_temporal = f"Tmp{sufijo}9"
        temp_hash = _hash_texto(clave_temporal)
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE usuarios
                        SET clave_temporal_hash = %s,
                            requiere_cambio_clave = TRUE,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s
                          AND estado_cuenta = 'Activo'
                          AND activo = TRUE;
                        """,
                        (temp_hash, id_usuario),
                    )
                    if cur.rowcount == 0:
                        return None, "Solo se puede generar contraseña temporal a cuentas activas."
                conn.commit()
            return clave_temporal, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def generar_codigo_recuperacion_coordinador(
        self,
        id_coordinador: int,
    ) -> tuple[str | None, str | None]:
        bloque_a = secrets.token_hex(2).upper()
        bloque_b = secrets.token_hex(2).upper()
        codigo = f"GRACI-{bloque_a}-{bloque_b}"
        codigo_hash = _hash_texto(codigo)
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE usuarios
                        SET codigo_recuperacion_hash = %s,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s
                          AND rol = 'Coordinador'
                          AND activo = TRUE;
                        """,
                        (codigo_hash, id_coordinador),
                    )
                    if cur.rowcount == 0:
                        return None, "Solo un Coordinador activo puede generar su código de recuperación."
                conn.commit()
            return codigo, None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def tiene_codigo_recuperacion_activo(self) -> bool:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT EXISTS(
                        SELECT 1 FROM usuarios
                        WHERE rol = 'Coordinador'
                          AND activo = TRUE
                          AND codigo_recuperacion_hash IS NOT NULL
                    );
                    """
                )
                return bool(cur.fetchone()[0])
        except psycopg.Error:
            return False


class RepositorioEscolarPostgres(RepositorioEscolarBase):
    """Gestión de estudiantes, docentes, secciones y matrículas sobre graci_app."""

    def __init__(self) -> None:
        self.ultimo_error: str | None = None

    def listar_estudiantes(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT e.id_estudiante,
                               e.documento,
                               e.nombre,
                               COALESCE(TO_CHAR(e.fecha_nacimiento, 'YYYY-MM-DD'), ''),
                               COALESCE(
                                   STRING_AGG(DISTINCT s.nombre, ', ' ORDER BY s.nombre),
                                   'Sin matrícula'
                               ) AS secciones,
                               e.activo
                        FROM estudiantes e
                        JOIN matriculas m
                          ON m.id_estudiante = e.id_estudiante AND m.estado = 'Activa'
                        JOIN secciones s ON s.id_seccion = m.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        WHERE d.id_usuario = %s
                        GROUP BY e.id_estudiante, e.documento, e.nombre, e.fecha_nacimiento, e.activo
                        ORDER BY e.nombre;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT e.id_estudiante,
                               e.documento,
                               e.nombre,
                               COALESCE(TO_CHAR(e.fecha_nacimiento, 'YYYY-MM-DD'), ''),
                               COALESCE(
                                   STRING_AGG(DISTINCT s.nombre, ', ' ORDER BY s.nombre)
                                     FILTER (WHERE m.estado = 'Activa'),
                                   'Sin matrícula'
                               ) AS secciones,
                               e.activo
                        FROM estudiantes e
                        LEFT JOIN matriculas m ON m.id_estudiante = e.id_estudiante
                        LEFT JOIN secciones s ON s.id_seccion = m.id_seccion
                        GROUP BY e.id_estudiante, e.documento, e.nombre, e.fecha_nacimiento, e.activo
                        ORDER BY e.nombre;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_estudiante": int(f[0]),
                    "documento": str(f[1]),
                    "nombre": str(f[2]),
                    "fecha_nacimiento": str(f[3]),
                    "secciones": str(f[4]),
                    "estado": "Activo" if bool(f[5]) else "Inactivo",
                    "activo": bool(f[5]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def _validar_estudiante(self, nombre: str, documento: str) -> tuple[str, str, str | None]:
        nom = nombre.strip()
        doc = documento.strip().upper()
        if not nom:
            return nom, doc, "El nombre del estudiante es obligatorio."
        if not _PATRON_DOC_ESTUDIANTE.match(doc):
            return nom, doc, "Use formato de cédula (V-12345678) o cédula escolar (CE-11928374651)."
        return nom, doc, None

    def crear_estudiante(
        self,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool = True,
    ) -> tuple[Estudiante | None, str | None]:
        nom, doc, err = self._validar_estudiante(nombre, documento)
        if err:
            return None, err
        fecha = fecha_nacimiento.strip() or None
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM estudiantes WHERE UPPER(documento) = %s LIMIT 1;",
                        (doc,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un estudiante registrado con ese documento."
                    cur.execute(
                        """
                        INSERT INTO estudiantes (nombre, documento, fecha_nacimiento, activo)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id_estudiante, nombre, documento,
                                  COALESCE(TO_CHAR(fecha_nacimiento, 'YYYY-MM-DD'), ''), activo;
                        """,
                        (nom, doc, fecha, activo),
                    )
                    f = cur.fetchone()
                conn.commit()
            return Estudiante(int(f[0]), str(f[1]), str(f[2]), str(f[3]), bool(f[4])), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_estudiante(
        self,
        id_estudiante: int,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool,
    ) -> tuple[Estudiante | None, str | None]:
        nom, doc, err = self._validar_estudiante(nombre, documento)
        if err:
            return None, err
        fecha = fecha_nacimiento.strip() or None
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM estudiantes WHERE UPPER(documento) = %s AND id_estudiante <> %s LIMIT 1;",
                        (doc, id_estudiante),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un estudiante registrado con ese documento."
                    cur.execute(
                        """
                        UPDATE estudiantes
                        SET nombre = %s,
                            documento = %s,
                            fecha_nacimiento = %s,
                            activo = %s
                        WHERE id_estudiante = %s
                        RETURNING id_estudiante, nombre, documento,
                                  COALESCE(TO_CHAR(fecha_nacimiento, 'YYYY-MM-DD'), ''), activo;
                        """,
                        (nom, doc, fecha, activo, id_estudiante),
                    )
                    f = cur.fetchone()
                    if f is None:
                        return None, "Estudiante no encontrado."
                conn.commit()
            return Estudiante(int(f[0]), str(f[1]), str(f[2]), str(f[3]), bool(f[4])), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_docentes(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT d.id_docente, u.cedula, u.nombre, u.correo,
                               d.especialidad, COUNT(s.id_seccion) AS secciones_asignadas, d.activo
                        FROM docentes d
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        LEFT JOIN secciones s ON s.id_docente = d.id_docente
                        WHERE d.id_usuario = %s
                        GROUP BY d.id_docente, u.cedula, u.nombre, u.correo, d.especialidad, d.activo
                        ORDER BY u.nombre;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT d.id_docente, u.cedula, u.nombre, u.correo,
                               d.especialidad, COUNT(s.id_seccion) AS secciones_asignadas, d.activo
                        FROM docentes d
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        LEFT JOIN secciones s ON s.id_docente = d.id_docente
                        GROUP BY d.id_docente, u.cedula, u.nombre, u.correo, d.especialidad, d.activo
                        ORDER BY u.nombre;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_docente": int(f[0]),
                    "cedula": str(f[1]),
                    "nombre": str(f[2]),
                    "correo": str(f[3]),
                    "especialidad": str(f[4] or ""),
                    "secciones_asignadas": int(f[5]),
                    "estado": "Activo" if bool(f[6]) else "Suspendido",
                    "activo": bool(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_docente(
        self,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
    ) -> tuple[Docente | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, err
        esp = especialidad.strip() or "Educación Primaria"
        clave_inicial_hash = _hash_texto(f"Doc{secrets.token_hex(6)}9")
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM usuarios WHERE UPPER(cedula) = %s OR LOWER(correo) = %s LIMIT 1;",
                        (ced, cor),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe un usuario o docente con esa cédula o correo."
                    cur.execute(
                        """
                        INSERT INTO usuarios (
                            cedula, nombre, correo, rol, especialidad,
                            contrasena_hash, requiere_cambio_clave, estado_cuenta, activo
                        )
                        VALUES (%s, %s, %s, 'Docente', %s, %s, TRUE, 'Activo', TRUE)
                        RETURNING id_usuario;
                        """,
                        (ced, nom, cor, esp, clave_inicial_hash),
                    )
                    id_usuario = int(cur.fetchone()[0])
                    cur.execute(
                        """
                        INSERT INTO docentes (id_usuario, especialidad, activo)
                        VALUES (%s, %s, TRUE)
                        RETURNING id_docente;
                        """,
                        (id_usuario, esp),
                    )
                    id_docente = int(cur.fetchone()[0])
                conn.commit()
            return Docente(id_docente, id_usuario, nom, ced, cor, esp, True), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_docente(
        self,
        id_docente: int,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
        activo: bool,
    ) -> tuple[Docente | None, str | None]:
        ced, nom, cor, err = _validar_datos_usuario(cedula, nombre, correo)
        if err:
            return None, err
        esp = especialidad.strip()
        estado_cuenta = "Activo" if activo else "Suspendido"
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT id_usuario FROM docentes WHERE id_docente = %s;",
                        (id_docente,),
                    )
                    fila_doc = cur.fetchone()
                    if fila_doc is None:
                        return None, "Docente no encontrado."
                    id_usuario = int(fila_doc[0])

                    cur.execute(
                        """
                        SELECT 1 FROM usuarios
                        WHERE (UPPER(cedula) = %s OR LOWER(correo) = %s)
                          AND id_usuario <> %s
                        LIMIT 1;
                        """,
                        (ced, cor, id_usuario),
                    )
                    if cur.fetchone() is not None:
                        return None, "Otro usuario ya tiene esa cédula o correo."

                    cur.execute(
                        """
                        UPDATE usuarios
                        SET nombre = %s,
                            cedula = %s,
                            correo = %s,
                            especialidad = %s,
                            activo = %s,
                            estado_cuenta = %s,
                            actualizado_en = NOW()
                        WHERE id_usuario = %s;
                        """,
                        (nom, ced, cor, esp, activo, estado_cuenta, id_usuario),
                    )
                    cur.execute(
                        """
                        UPDATE docentes
                        SET especialidad = %s,
                            activo = %s
                        WHERE id_docente = %s;
                        """,
                        (esp, activo, id_docente),
                    )
                conn.commit()
            return Docente(id_docente, id_usuario, nom, ced, cor, esp, activo), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_secciones(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT s.id_seccion, s.nombre, s.grado, s.turno, s.id_docente,
                               u.nombre AS docente,
                               COUNT(m.id_estudiante) FILTER (WHERE m.estado = 'Activa') AS matriculados
                        FROM secciones s
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        LEFT JOIN matriculas m ON m.id_seccion = s.id_seccion
                        WHERE d.id_usuario = %s
                        GROUP BY s.id_seccion, s.nombre, s.grado, s.turno, s.id_docente, u.nombre
                        ORDER BY s.nombre;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT s.id_seccion, s.nombre, s.grado, s.turno, s.id_docente,
                               u.nombre AS docente,
                               COUNT(m.id_estudiante) FILTER (WHERE m.estado = 'Activa') AS matriculados
                        FROM secciones s
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        LEFT JOIN matriculas m ON m.id_seccion = s.id_seccion
                        GROUP BY s.id_seccion, s.nombre, s.grado, s.turno, s.id_docente, u.nombre
                        ORDER BY s.nombre;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_seccion": int(f[0]),
                    "nombre": str(f[1]),
                    "grado": str(f[2]),
                    "turno": str(f[3]),
                    "id_docente": int(f[4]),
                    "docente": str(f[5]),
                    "matriculados": int(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_seccion(
        self,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        nom = nombre.strip()
        if not nom:
            return None, "El nombre de la sección es obligatorio."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM secciones WHERE LOWER(nombre) = LOWER(%s) LIMIT 1;",
                        (nom,),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe una sección con ese nombre."
                    cur.execute(
                        """
                        INSERT INTO secciones (nombre, grado, turno, id_docente)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id_seccion, nombre, grado, turno, id_docente;
                        """,
                        (nom, grado, turno, id_docente),
                    )
                    f = cur.fetchone()
                conn.commit()
            return Seccion(int(f[0]), str(f[1]), str(f[2]), str(f[3]), int(f[4])), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_seccion(
        self,
        id_seccion: int,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        nom = nombre.strip()
        if not nom:
            return None, "El nombre de la sección es obligatorio."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM secciones WHERE LOWER(nombre) = LOWER(%s) AND id_seccion <> %s LIMIT 1;",
                        (nom, id_seccion),
                    )
                    if cur.fetchone() is not None:
                        return None, "Ya existe otra sección con ese nombre."
                    cur.execute(
                        """
                        UPDATE secciones
                        SET nombre = %s,
                            grado = %s,
                            turno = %s,
                            id_docente = %s
                        WHERE id_seccion = %s
                        RETURNING id_seccion, nombre, grado, turno, id_docente;
                        """,
                        (nom, grado, turno, id_docente, id_seccion),
                    )
                    f = cur.fetchone()
                    if f is None:
                        return None, "Sección no encontrada."
                conn.commit()
            return Seccion(int(f[0]), str(f[1]), str(f[2]), str(f[3]), int(f[4])), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_matricula_seccion(self, id_seccion: int) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT e.id_estudiante, m.id_seccion, e.documento, e.nombre,
                           TO_CHAR(m.fecha_ingreso, 'YYYY-MM-DD'), m.estado
                    FROM matriculas m
                    JOIN estudiantes e ON e.id_estudiante = m.id_estudiante
                    WHERE m.id_seccion = %s
                    ORDER BY e.nombre;
                    """,
                    (id_seccion,),
                )
                filas = cur.fetchall()
            return [
                {
                    "id_estudiante": int(f[0]),
                    "id_seccion": int(f[1]),
                    "documento": str(f[2]),
                    "nombre": str(f[3]),
                    "fecha_ingreso": str(f[4]),
                    "estado": str(f[5]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def listar_estudiantes_disponibles_seccion(self, id_seccion: int) -> list[Estudiante]:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT e.id_estudiante, e.nombre, e.documento,
                           COALESCE(TO_CHAR(e.fecha_nacimiento, 'YYYY-MM-DD'), ''), e.activo
                    FROM estudiantes e
                    WHERE e.activo = TRUE
                      AND NOT EXISTS (
                        SELECT 1 FROM matriculas m
                        WHERE m.id_estudiante = e.id_estudiante
                          AND m.id_seccion = %s
                          AND m.estado = 'Activa'
                      )
                    ORDER BY e.nombre;
                    """,
                    (id_seccion,),
                )
                filas = cur.fetchall()
            return [
                Estudiante(int(f[0]), str(f[1]), str(f[2]), str(f[3]), bool(f[4]))
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def matricular_estudiante(
        self,
        id_estudiante: int,
        id_seccion: int,
        fecha_ingreso: str,
    ) -> tuple[bool, str | None]:
        fecha = fecha_ingreso.strip()
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO matriculas (id_estudiante, id_seccion, fecha_ingreso, estado)
                        VALUES (%s, %s, %s, 'Activa')
                        ON CONFLICT (id_estudiante, id_seccion) DO UPDATE
                          SET estado = 'Activa',
                              fecha_ingreso = EXCLUDED.fecha_ingreso;
                        """,
                        (id_estudiante, id_seccion, fecha),
                    )
                conn.commit()
            return True, None
        except psycopg.Error as exc:
            return False, mensaje_error_conexion(exc)

    def retirar_matricula(self, id_estudiante: int, id_seccion: int) -> tuple[bool, str | None]:
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE matriculas
                        SET estado = 'Retirada'
                        WHERE id_estudiante = %s AND id_seccion = %s;
                        """,
                        (id_estudiante, id_seccion),
                    )
                    if cur.rowcount == 0:
                        return False, "No se encontró el registro de matrícula."
                conn.commit()
            return True, None
        except psycopg.Error as exc:
            return False, mensaje_error_conexion(exc)


class RepositorioIncidenciasPostgres(RepositorioIncidenciasBase):
    """Gestión de categorías, incidencias e historial de cambios sobre graci_app."""

    def __init__(self) -> None:
        self.ultimo_error: str | None = None
        self._categorias_aseguradas = False

    def _asegurar_categorias(self, cur: psycopg.Cursor) -> None:
        if self._categorias_aseguradas:
            return
        for categoria in CATEGORIAS_INCIDENCIA:
            cur.execute(
                """
                INSERT INTO categorias_incidencias (nombre)
                VALUES (%s)
                ON CONFLICT (nombre) DO NOTHING;
                """,
                (categoria,),
            )
        self._categorias_aseguradas = True

    def _obtener_id_categoria(self, cur: psycopg.Cursor, categoria: str) -> int | None:
        cur.execute(
            "SELECT id_categoria FROM categorias_incidencias WHERE nombre = %s LIMIT 1;",
            (categoria,),
        )
        fila = cur.fetchone()
        return int(fila[0]) if fila is not None else None

    def _validar(
        self,
        descripcion: str,
        ubicacion: str,
        categoria: str,
        estado_seguimiento: str,
    ) -> str | None:
        if not descripcion.strip():
            return "La descripción de la incidencia es obligatoria."
        if not ubicacion.strip():
            return "La ubicación de la falla es obligatoria."
        if categoria not in CATEGORIAS_INCIDENCIA:
            return "Seleccione una categoría válida."
        if estado_seguimiento not in ESTADOS_INCIDENCIA:
            return "Seleccione un estado de seguimiento válido."
        return None

    def listar_incidencias(self) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    self._asegurar_categorias(cur)
                    cur.execute(
                        """
                        SELECT i.id_incidencia,
                               TO_CHAR(i.fecha, 'YYYY-MM-DD'),
                               i.ubicacion,
                               c.nombre AS categoria,
                               i.descripcion,
                               u.nombre AS reportado_por,
                               i.estado_seguimiento
                        FROM incidencias i
                        JOIN categorias_incidencias c ON c.id_categoria = i.id_categoria
                        JOIN usuarios u ON u.id_usuario = i.id_usuario
                        ORDER BY i.fecha DESC, i.id_incidencia DESC;
                        """
                    )
                    filas = cur.fetchall()
                conn.commit()
            return [
                {
                    "id_incidencia": int(f[0]),
                    "fecha": str(f[1]),
                    "ubicacion": str(f[2]),
                    "categoria": str(f[3]),
                    "descripcion": str(f[4]),
                    "reportado_por": str(f[5]),
                    "estado_seguimiento": str(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_incidencia(
        self,
        usuario: Usuario,
        descripcion: str,
        ubicacion: str,
        categoria: str,
        fecha: str,
        estado_seguimiento: str,
    ) -> tuple[Incidencia | None, str | None]:
        error = self._validar(descripcion, ubicacion, categoria, estado_seguimiento)
        if error:
            return None, error
        desc = descripcion.strip()
        ubic = ubicacion.strip()
        fecha_limpia = fecha.strip()

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    self._asegurar_categorias(cur)
                    id_cat = self._obtener_id_categoria(cur, categoria)
                    if id_cat is None:
                        return None, "No se encontró la categoría seleccionada."
                    cur.execute(
                        """
                        INSERT INTO incidencias (
                            id_usuario, id_categoria, descripcion, ubicacion, fecha, estado_seguimiento
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id_incidencia, TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (usuario.id_usuario, id_cat, desc, ubic, fecha_limpia, estado_seguimiento),
                    )
                    fila = cur.fetchone()
                    id_inc = int(fila[0])
                    fecha_bd = str(fila[1])
                    cur.execute(
                        """
                        INSERT INTO historial_incidencias (
                            id_incidencia, id_usuario, id_categoria,
                            estado_anterior, estado_nuevo, operacion
                        )
                        VALUES (%s, %s, %s, %s, %s, 'INSERT');
                        """,
                        (id_inc, usuario.id_usuario, id_cat, "-", estado_seguimiento),
                    )
                conn.commit()
            return (
                Incidencia(
                    id_incidencia=id_inc,
                    id_usuario=usuario.id_usuario,
                    reportado_por=usuario.nombre,
                    descripcion=desc,
                    ubicacion=ubic,
                    categoria=categoria,
                    fecha=fecha_bd,
                    estado_seguimiento=estado_seguimiento,
                ),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def actualizar_incidencia(
        self,
        id_incidencia: int,
        usuario: Usuario,
        descripcion: str,
        ubicacion: str,
        categoria: str,
        fecha: str,
        estado_seguimiento: str,
    ) -> tuple[Incidencia | None, str | None]:
        error = self._validar(descripcion, ubicacion, categoria, estado_seguimiento)
        if error:
            return None, error
        desc = descripcion.strip()
        ubic = ubicacion.strip()
        fecha_limpia = fecha.strip()

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    self._asegurar_categorias(cur)
                    cur.execute(
                        "SELECT estado_seguimiento FROM incidencias WHERE id_incidencia = %s;",
                        (id_incidencia,),
                    )
                    prev = cur.fetchone()
                    if prev is None:
                        return None, "No se encontró la incidencia seleccionada."
                    estado_previo = str(prev[0])

                    id_cat = self._obtener_id_categoria(cur, categoria)
                    if id_cat is None:
                        return None, "No se encontró la categoría seleccionada."

                    cur.execute(
                        """
                        UPDATE incidencias
                        SET id_categoria = %s,
                            descripcion = %s,
                            ubicacion = %s,
                            fecha = %s,
                            estado_seguimiento = %s
                        WHERE id_incidencia = %s
                        RETURNING TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (id_cat, desc, ubic, fecha_limpia, estado_seguimiento, id_incidencia),
                    )
                    fecha_bd = str(cur.fetchone()[0])

                    cur.execute(
                        """
                        INSERT INTO historial_incidencias (
                            id_incidencia, id_usuario, id_categoria,
                            estado_anterior, estado_nuevo, operacion
                        )
                        VALUES (%s, %s, %s, %s, %s, 'UPDATE');
                        """,
                        (
                            id_incidencia,
                            usuario.id_usuario,
                            id_cat,
                            estado_previo,
                            estado_seguimiento,
                        ),
                    )
                conn.commit()
            return (
                Incidencia(
                    id_incidencia=id_incidencia,
                    id_usuario=usuario.id_usuario,
                    reportado_por=usuario.nombre,
                    descripcion=desc,
                    ubicacion=ubic,
                    categoria=categoria,
                    fecha=fecha_bd,
                    estado_seguimiento=estado_seguimiento,
                ),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_historial(self, id_incidencia: int | None = None) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if id_incidencia is not None:
                    cur.execute(
                        """
                        SELECT h.id_auditoria,
                               h.id_incidencia,
                               TO_CHAR(h.fecha_cambio, 'YYYY-MM-DD HH24:MI'),
                               h.operacion,
                               c.nombre AS categoria,
                               COALESCE(h.estado_anterior, '-'),
                               COALESCE(h.estado_nuevo, '-'),
                               u.nombre AS usuario
                        FROM historial_incidencias h
                        JOIN categorias_incidencias c ON c.id_categoria = h.id_categoria
                        JOIN usuarios u ON u.id_usuario = h.id_usuario
                        WHERE h.id_incidencia = %s
                        ORDER BY h.id_auditoria DESC;
                        """,
                        (id_incidencia,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT h.id_auditoria,
                               h.id_incidencia,
                               TO_CHAR(h.fecha_cambio, 'YYYY-MM-DD HH24:MI'),
                               h.operacion,
                               c.nombre AS categoria,
                               COALESCE(h.estado_anterior, '-'),
                               COALESCE(h.estado_nuevo, '-'),
                               u.nombre AS usuario
                        FROM historial_incidencias h
                        JOIN categorias_incidencias c ON c.id_categoria = h.id_categoria
                        JOIN usuarios u ON u.id_usuario = h.id_usuario
                        ORDER BY h.id_auditoria DESC;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_auditoria": int(f[0]),
                    "id_incidencia": int(f[1]) if f[1] is not None else "-",
                    "fecha_cambio": str(f[2]),
                    "operacion": str(f[3]),
                    "categoria": str(f[4]),
                    "estado_anterior": str(f[5]),
                    "estado_nuevo": str(f[6]),
                    "usuario": str(f[7]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []



def _secciones_disponibles_pg(usuario: Usuario) -> list[Seccion]:
    """Consulta secciones visibles en PostgreSQL según permisos del usuario."""
    try:
        with conectar_postgres() as conn, conn.cursor() as cur:
            if usuario.permisos.solo_sus_secciones:
                cur.execute(
                    """
                    SELECT s.id_seccion, s.nombre, s.grado, s.turno, s.id_docente
                    FROM secciones s
                    JOIN docentes d ON d.id_docente = s.id_docente
                    WHERE d.id_usuario = %s
                    ORDER BY s.nombre;
                    """,
                    (usuario.id_usuario,),
                )
            else:
                cur.execute(
                    """
                    SELECT id_seccion, nombre, grado, turno, id_docente
                    FROM secciones
                    ORDER BY nombre;
                    """
                )
            filas = cur.fetchall()
        return [
            Seccion(
                id_seccion=int(f[0]),
                nombre=str(f[1]),
                grado=str(f[2]),
                turno=str(f[3]),
                id_docente=int(f[4]),
            )
            for f in filas
        ]
    except psycopg.Error:
        return []


class RepositorioAsistenciaPostgres(RepositorioAsistenciaBase):
    """Gestión de planillas diarias e historial de asistencia sobre PostgreSQL."""

    def __init__(self) -> None:
        self.ultimo_error: str | None = None

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        return _secciones_disponibles_pg(usuario)

    def cargar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
    ) -> list[dict[str, object]]:
        self.ultimo_error = None
        fecha_limpia = fecha.strip()
        try:
            fecha_date = date.fromisoformat(fecha_limpia)
        except ValueError:
            return []
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT e.id_estudiante,
                           e.documento,
                           e.nombre,
                           COALESCE(a.estado, 'Presente') AS estado,
                           COALESCE(a.observacion, '') AS observacion
                    FROM matriculas m
                    JOIN estudiantes e ON e.id_estudiante = m.id_estudiante
                    LEFT JOIN asistencias a
                      ON a.id_estudiante = e.id_estudiante
                     AND a.id_seccion = m.id_seccion
                     AND a.fecha = %s
                    WHERE m.id_seccion = %s
                      AND m.estado = 'Activa'
                      AND e.activo = TRUE
                    ORDER BY e.nombre;
                    """,
                    (fecha_date, id_seccion),
                )
                filas = cur.fetchall()
            return [
                {
                    "id_estudiante": int(f[0]),
                    "documento": str(f[1]),
                    "nombre": str(f[2]),
                    "estado": str(f[3]),
                    "observacion": str(f[4]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def guardar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
        registros: list[dict[str, object]],
    ) -> tuple[int, str | None]:
        if not registros:
            return 0, "No hay estudiantes activos en la sección para guardar."
        fecha_limpia = fecha.strip()
        try:
            fecha_date = date.fromisoformat(fecha_limpia)
        except ValueError:
            return 0, "Seleccione una fecha válida."

        lote: list[tuple[int, int, date, str, str]] = []
        for fila in registros:
            id_est = int(fila["id_estudiante"])
            estado = str(fila.get("estado", "Presente"))
            if estado not in ESTADOS_ASISTENCIA:
                return 0, f"Estado de asistencia no válido: {estado}"
            obs = str(fila.get("observacion", "")).strip()[:200]
            lote.append((id_est, id_seccion, fecha_date, estado, obs))

        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.executemany(
                        """
                        INSERT INTO asistencias (
                            id_estudiante, id_seccion, fecha, estado, observacion
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (id_estudiante, id_seccion, fecha)
                        DO UPDATE SET
                            estado = EXCLUDED.estado,
                            observacion = EXCLUDED.observacion;
                        """,
                        lote,
                    )
                conn.commit()
            return len(lote), None
        except psycopg.Error as exc:
            return 0, mensaje_error_conexion(exc)

    def listar_historial(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT a.id_asistencia,
                               TO_CHAR(a.fecha, 'YYYY-MM-DD') AS fecha,
                               s.nombre AS seccion,
                               e.documento,
                               e.nombre AS estudiante,
                               a.estado,
                               COALESCE(NULLIF(a.observacion, ''), '-') AS observacion
                        FROM asistencias a
                        JOIN secciones s ON s.id_seccion = a.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN estudiantes e ON e.id_estudiante = a.id_estudiante
                        WHERE d.id_usuario = %s
                        ORDER BY a.fecha DESC, s.nombre, e.nombre;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT a.id_asistencia,
                               TO_CHAR(a.fecha, 'YYYY-MM-DD') AS fecha,
                               s.nombre AS seccion,
                               e.documento,
                               e.nombre AS estudiante,
                               a.estado,
                               COALESCE(NULLIF(a.observacion, ''), '-') AS observacion
                        FROM asistencias a
                        JOIN secciones s ON s.id_seccion = a.id_seccion
                        JOIN estudiantes e ON e.id_estudiante = a.id_estudiante
                        ORDER BY a.fecha DESC, s.nombre, e.nombre;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_asistencia": int(f[0]),
                    "fecha": str(f[1]),
                    "seccion": str(f[2]),
                    "documento": str(f[3]),
                    "estudiante": str(f[4]),
                    "estado": str(f[5]),
                    "observacion": str(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []


class RepositorioComunicacionPostgres(RepositorioComunicacionBase):
    """Gestión de horarios, actividades, avisos y textos WhatsApp sobre PostgreSQL."""

    _PATRON_HORA = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

    def __init__(self) -> None:
        self.ultimo_error: str | None = None

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        return _secciones_disponibles_pg(usuario)

    def _validar_horario(
        self,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> str | None:
        if dia_semana not in DIAS_SEMANA:
            return "Seleccione un día de la semana válido."
        if not asignatura.strip():
            return "El nombre de la asignatura es obligatorio."
        h_ini = hora_inicio.strip()
        h_fin = hora_fin.strip()
        if not self._PATRON_HORA.match(h_ini) or not self._PATRON_HORA.match(h_fin):
            return "Use formato de 24 horas HH:MM (por ejemplo 07:30 y 09:00)."
        if h_fin <= h_ini:
            return "La hora de fin debe ser posterior a la hora de inicio."
        return None

    def listar_horarios(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT h.id_horario,
                               h.id_seccion,
                               s.nombre AS seccion,
                               h.dia_semana,
                               TO_CHAR(h.hora_inicio, 'HH24:MI'),
                               TO_CHAR(h.hora_fin, 'HH24:MI'),
                               h.asignatura,
                               u.nombre AS docente
                        FROM horarios h
                        JOIN secciones s ON s.id_seccion = h.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        WHERE d.id_usuario = %s
                        ORDER BY s.nombre,
                                 CASE h.dia_semana
                                   WHEN 'Lunes' THEN 1
                                   WHEN 'Martes' THEN 2
                                   WHEN 'Miércoles' THEN 3
                                   WHEN 'Jueves' THEN 4
                                   ELSE 5
                                 END,
                                 h.hora_inicio;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT h.id_horario,
                               h.id_seccion,
                               s.nombre AS seccion,
                               h.dia_semana,
                               TO_CHAR(h.hora_inicio, 'HH24:MI'),
                               TO_CHAR(h.hora_fin, 'HH24:MI'),
                               h.asignatura,
                               u.nombre AS docente
                        FROM horarios h
                        JOIN secciones s ON s.id_seccion = h.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN usuarios u ON u.id_usuario = d.id_usuario
                        ORDER BY s.nombre,
                                 CASE h.dia_semana
                                   WHEN 'Lunes' THEN 1
                                   WHEN 'Martes' THEN 2
                                   WHEN 'Miércoles' THEN 3
                                   WHEN 'Jueves' THEN 4
                                   ELSE 5
                                 END,
                                 h.hora_inicio;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_horario": int(f[0]),
                    "id_seccion": int(f[1]),
                    "seccion": str(f[2]),
                    "dia_semana": str(f[3]),
                    "hora_inicio": str(f[4]),
                    "hora_fin": str(f[5]),
                    "asignatura": str(f[6]),
                    "docente": str(f[7]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_horario(
        self,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        error = self._validar_horario(dia_semana, hora_inicio, hora_fin, asignatura)
        if error:
            return None, error
        h_ini = hora_inicio.strip()
        h_fin = hora_fin.strip()
        asig = asignatura.strip()
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO horarios (
                            id_seccion, dia_semana, hora_inicio, hora_fin, asignatura
                        )
                        VALUES (%s, %s, %s::time, %s::time, %s)
                        RETURNING id_horario;
                        """,
                        (id_seccion, dia_semana, h_ini, h_fin, asig),
                    )
                    id_horario = int(cur.fetchone()[0])
                conn.commit()
            return HorarioClase(id_horario, id_seccion, dia_semana, h_ini, h_fin, asig), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_horario(
        self,
        id_horario: int,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        error = self._validar_horario(dia_semana, hora_inicio, hora_fin, asignatura)
        if error:
            return None, error
        h_ini = hora_inicio.strip()
        h_fin = hora_fin.strip()
        asig = asignatura.strip()
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE horarios
                        SET id_seccion = %s,
                            dia_semana = %s,
                            hora_inicio = %s::time,
                            hora_fin = %s::time,
                            asignatura = %s
                        WHERE id_horario = %s
                        RETURNING id_horario;
                        """,
                        (id_seccion, dia_semana, h_ini, h_fin, asig, id_horario),
                    )
                    if cur.fetchone() is None:
                        return None, "Horario no encontrado."
                conn.commit()
            return HorarioClase(id_horario, id_seccion, dia_semana, h_ini, h_fin, asig), None
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_actividades(self, usuario: Usuario) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT a.id_actividad,
                               a.id_seccion,
                               TO_CHAR(a.fecha, 'YYYY-MM-DD') AS fecha,
                               s.nombre AS seccion,
                               a.titulo,
                               a.descripcion,
                               u.nombre AS responsable
                        FROM actividades a
                        JOIN secciones s ON s.id_seccion = a.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN usuarios u ON u.id_usuario = a.id_usuario
                        WHERE d.id_usuario = %s
                        ORDER BY a.fecha DESC, a.id_actividad DESC;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT a.id_actividad,
                               a.id_seccion,
                               TO_CHAR(a.fecha, 'YYYY-MM-DD') AS fecha,
                               s.nombre AS seccion,
                               a.titulo,
                               a.descripcion,
                               u.nombre AS responsable
                        FROM actividades a
                        JOIN secciones s ON s.id_seccion = a.id_seccion
                        JOIN usuarios u ON u.id_usuario = a.id_usuario
                        ORDER BY a.fecha DESC, a.id_actividad DESC;
                        """
                    )
                filas = cur.fetchall()
            return [
                {
                    "id_actividad": int(f[0]),
                    "id_seccion": int(f[1]),
                    "fecha": str(f[2]),
                    "seccion": str(f[3]),
                    "titulo": str(f[4]),
                    "descripcion": str(f[5]),
                    "responsable": str(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_actividad(
        self,
        id_seccion: int,
        id_usuario: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        tit = titulo.strip()
        desc = descripcion.strip()
        if not tit:
            return None, "El título de la actividad es obligatorio."
        if not desc:
            return None, "La descripción de la actividad es obligatoria."
        try:
            fecha_date = date.fromisoformat(fecha.strip())
        except ValueError:
            return None, "Seleccione una fecha válida para la actividad."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO actividades (
                            id_seccion, id_usuario, titulo, descripcion, fecha
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id_actividad, TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (id_seccion, id_usuario, tit, desc, fecha_date),
                    )
                    fila = cur.fetchone()
                conn.commit()
            return (
                ActividadEscolar(int(fila[0]), id_seccion, id_usuario, tit, desc, str(fila[1])),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_actividad(
        self,
        id_actividad: int,
        id_seccion: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        tit = titulo.strip()
        desc = descripcion.strip()
        if not tit:
            return None, "El título de la actividad es obligatorio."
        if not desc:
            return None, "La descripción de la actividad es obligatoria."
        try:
            fecha_date = date.fromisoformat(fecha.strip())
        except ValueError:
            return None, "Seleccione una fecha válida para la actividad."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE actividades
                        SET id_seccion = %s,
                            titulo = %s,
                            descripcion = %s,
                            fecha = %s
                        WHERE id_actividad = %s
                        RETURNING id_usuario, TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (id_seccion, tit, desc, fecha_date, id_actividad),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "Actividad no encontrada."
                conn.commit()
            return (
                ActividadEscolar(
                    id_actividad, id_seccion, int(fila[0]), tit, desc, str(fila[1])
                ),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def listar_avisos(self) -> list[dict[str, object]]:
        self.ultimo_error = None
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT av.id_aviso,
                           TO_CHAR(av.fecha, 'YYYY-MM-DD') AS fecha,
                           av.titulo,
                           av.texto_generado,
                           av.canal,
                           av.estado_compartir,
                           u.nombre AS autor
                    FROM avisos av
                    JOIN usuarios u ON u.id_usuario = av.id_usuario
                    ORDER BY av.fecha DESC, av.id_aviso DESC;
                    """
                )
                filas = cur.fetchall()
            return [
                {
                    "id_aviso": int(f[0]),
                    "fecha": str(f[1]),
                    "titulo": str(f[2]),
                    "texto_generado": str(f[3]),
                    "canal": str(f[4]),
                    "estado_compartir": str(f[5]),
                    "autor": str(f[6]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def crear_aviso(
        self,
        id_usuario: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        tit = titulo.strip()
        txt = texto_generado.strip()
        if not tit:
            return None, "El título del aviso es obligatorio."
        if not txt:
            return None, "El contenido del aviso es obligatorio."
        if canal not in CANALES_AVISO:
            return None, "Seleccione un canal de difusión válido."
        if estado_compartir not in ESTADOS_AVISO:
            return None, "Seleccione un estado válido para el aviso."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO avisos (
                            id_usuario, titulo, texto_generado, canal, estado_compartir, fecha
                        )
                        VALUES (%s, %s, %s, %s, %s, CURRENT_DATE)
                        RETURNING id_aviso, TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (id_usuario, tit, txt, canal, estado_compartir),
                    )
                    fila = cur.fetchone()
                conn.commit()
            return (
                AvisoInstitucional(
                    int(fila[0]), id_usuario, tit, txt, canal, estado_compartir, str(fila[1])
                ),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def editar_aviso(
        self,
        id_aviso: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        tit = titulo.strip()
        txt = texto_generado.strip()
        if not tit:
            return None, "El título del aviso es obligatorio."
        if not txt:
            return None, "El contenido del aviso es obligatorio."
        if canal not in CANALES_AVISO:
            return None, "Seleccione un canal de difusión válido."
        if estado_compartir not in ESTADOS_AVISO:
            return None, "Seleccione un estado válido para el aviso."
        try:
            with conectar_postgres() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE avisos
                        SET titulo = %s,
                            texto_generado = %s,
                            canal = %s,
                            estado_compartir = %s
                        WHERE id_aviso = %s
                        RETURNING id_usuario, TO_CHAR(fecha, 'YYYY-MM-DD');
                        """,
                        (tit, txt, canal, estado_compartir, id_aviso),
                    )
                    fila = cur.fetchone()
                    if fila is None:
                        return None, "Aviso no encontrado."
                conn.commit()
            return (
                AvisoInstitucional(
                    id_aviso, int(fila[0]), tit, txt, canal, estado_compartir, str(fila[1])
                ),
                None,
            )
        except psycopg.Error as exc:
            return None, mensaje_error_conexion(exc)

    def construir_texto_whatsapp_horario(self, id_seccion: int) -> str:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT nombre, grado, turno FROM secciones WHERE id_seccion = %s;",
                    (id_seccion,),
                )
                sec = cur.fetchone()
                if sec is None:
                    return ""
                cur.execute(
                    """
                    SELECT dia_semana,
                           TO_CHAR(hora_inicio, 'HH24:MI'),
                           TO_CHAR(hora_fin, 'HH24:MI'),
                           asignatura
                    FROM horarios
                    WHERE id_seccion = %s
                    ORDER BY CASE dia_semana
                               WHEN 'Lunes' THEN 1
                               WHEN 'Martes' THEN 2
                               WHEN 'Miércoles' THEN 3
                               WHEN 'Jueves' THEN 4
                               ELSE 5
                             END,
                             hora_inicio;
                    """,
                    (id_seccion,),
                )
                bloques = cur.fetchall()
        except psycopg.Error:
            return ""

        lineas = [
            f"*{NOMBRE_INSTITUCION}*",
            f"Horario escolar - {sec[0]} ({sec[1]}, turno {sec[2]})",
            "----------------------------------------",
        ]
        if not bloques:
            lineas.append("Sin bloques de horario registrados para esta sección.")
        else:
            for b in bloques:
                lineas.append(f"- {b[0]} | {b[1]} - {b[2]}: {b[3]}")
        lineas.append("----------------------------------------")
        lineas.append("Mensaje informativo generado en GRACI para difusión manual.")
        return "\n".join(lineas)

    def construir_texto_whatsapp_actividad(self, id_actividad: int) -> str:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT TO_CHAR(a.fecha, 'YYYY-MM-DD'),
                           a.titulo,
                           a.descripcion,
                           s.nombre
                    FROM actividades a
                    JOIN secciones s ON s.id_seccion = a.id_seccion
                    WHERE a.id_actividad = %s;
                    """,
                    (id_actividad,),
                )
                act = cur.fetchone()
        except psycopg.Error:
            return ""
        if act is None:
            return ""
        return "\n".join(
            [
                f"*{NOMBRE_INSTITUCION}*",
                f"Actividad escolar - {act[3]}",
                f"Fecha: {act[0]}",
                f"Tema: {act[1]}",
                "----------------------------------------",
                str(act[2]),
                "----------------------------------------",
                "Por favor acompañar la preparación de la actividad.",
            ]
        )

    def construir_texto_whatsapp_aviso(self, id_aviso: int) -> str:
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT titulo, TO_CHAR(fecha, 'YYYY-MM-DD'), texto_generado
                    FROM avisos
                    WHERE id_aviso = %s;
                    """,
                    (id_aviso,),
                )
                av = cur.fetchone()
        except psycopg.Error:
            return ""
        if av is None:
            return ""
        return "\n".join(
            [
                f"*{NOMBRE_INSTITUCION}*",
                f"Aviso: {av[0]}",
                f"Fecha: {av[1]}",
                "----------------------------------------",
                str(av[2]),
                "----------------------------------------",
                "Comunicado institucional.",
            ]
        )


class RepositorioPanelPostgres(RepositorioPanelBase):
    """Métricas e incidencias recientes del Panel consultadas directamente en PostgreSQL."""

    _DIAS_CORTOS = ("Lun", "Mar", "Mié", "Jue", "Vie")

    def __init__(self, repo_incidencias: RepositorioIncidenciasBase | None = None) -> None:
        self._repo_incidencias = repo_incidencias
        self.ultimo_error: str | None = None

    def obtener_resumen(self, usuario: Usuario) -> ResumenPanel:
        self.ultimo_error = None
        hoy = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())
        viernes = lunes + timedelta(days=4)
        desde_mes = hoy - timedelta(days=27)
        fecha_inicio = min(lunes, desde_mes)

        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT COUNT(DISTINCT m.id_estudiante)
                        FROM matriculas m
                        JOIN secciones s ON s.id_seccion = m.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        JOIN estudiantes e ON e.id_estudiante = m.id_estudiante
                        WHERE d.id_usuario = %s
                          AND m.estado = 'Activa'
                          AND e.activo = TRUE;
                        """,
                        (usuario.id_usuario,),
                    )
                else:
                    cur.execute(
                        "SELECT COUNT(*) FROM estudiantes WHERE activo = TRUE;"
                    )
                total_activos = int(cur.fetchone()[0])

                if usuario.permisos.solo_sus_secciones:
                    cur.execute(
                        """
                        SELECT a.fecha,
                               COUNT(*) FILTER (
                                   WHERE a.estado IN ('Presente', 'Retardo', 'Justificado')
                               ) AS presentes,
                               COUNT(*) FILTER (WHERE a.estado = 'Ausente') AS ausentes
                        FROM asistencias a
                        JOIN secciones s ON s.id_seccion = a.id_seccion
                        JOIN docentes d ON d.id_docente = s.id_docente
                        WHERE d.id_usuario = %s
                          AND a.fecha BETWEEN %s AND %s
                        GROUP BY a.fecha;
                        """,
                        (usuario.id_usuario, fecha_inicio, max(hoy, viernes)),
                    )
                else:
                    cur.execute(
                        """
                        SELECT a.fecha,
                               COUNT(*) FILTER (
                                   WHERE a.estado IN ('Presente', 'Retardo', 'Justificado')
                               ) AS presentes,
                               COUNT(*) FILTER (WHERE a.estado = 'Ausente') AS ausentes
                        FROM asistencias a
                        WHERE a.fecha BETWEEN %s AND %s
                        GROUP BY a.fecha;
                        """,
                        (fecha_inicio, max(hoy, viernes)),
                    )
                por_fecha = {f[0]: (int(f[1]), int(f[2])) for f in cur.fetchall()}

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM incidencias
                    WHERE estado_seguimiento IN ('Abierta', 'En revisión');
                    """
                )
                inc_pendientes = int(cur.fetchone()[0])

                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM avisos
                    WHERE estado_compartir = 'Publicado';
                    """
                )
                avisos_pub = int(cur.fetchone()[0])
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            vacia = tuple(AsistenciaDiaSemana(d, 0, 0) for d in self._DIAS_CORTOS)
            return ResumenPanel(0, 0, 0, 0, 0, 0, vacia, (), ())

        presentes_hoy, ausentes_hoy = por_fecha.get(hoy, (0, 0))
        total_hoy = presentes_hoy + ausentes_hoy
        porcentaje = round((presentes_hoy / total_hoy) * 100) if total_hoy else 0

        serie_5d = tuple(
            AsistenciaDiaSemana(
                self._DIAS_CORTOS[i],
                por_fecha.get(lunes + timedelta(days=i), (0, 0))[0],
                por_fecha.get(lunes + timedelta(days=i), (0, 0))[1],
            )
            for i in range(5)
        )

        # Serie 15D en 5 bloques de 3 días hasta hoy
        serie_15d_lista: list[AsistenciaDiaSemana] = []
        for idx in range(5):
            ini = hoy - timedelta(days=14 - (idx * 3))
            fin = ini + timedelta(days=2)
            etiqueta = "Hoy" if idx == 4 else ini.strftime("%d/%m")
            pres = sum(por_fecha.get(ini + timedelta(days=d), (0, 0))[0] for d in range(3))
            aus = sum(por_fecha.get(ini + timedelta(days=d), (0, 0))[1] for d in range(3))
            if fin > hoy:
                pres = sum(
                    por_fecha.get(ini + timedelta(days=d), (0, 0))[0]
                    for d in range((hoy - ini).days + 1)
                )
                aus = sum(
                    por_fecha.get(ini + timedelta(days=d), (0, 0))[1]
                    for d in range((hoy - ini).days + 1)
                )
            serie_15d_lista.append(AsistenciaDiaSemana(etiqueta, pres, aus))

        # Serie Mes en 4 semanas móviles
        serie_mes_lista: list[AsistenciaDiaSemana] = []
        for idx in range(4):
            ini = hoy - timedelta(days=27 - (idx * 7))
            pres = sum(por_fecha.get(ini + timedelta(days=d), (0, 0))[0] for d in range(7))
            aus = sum(por_fecha.get(ini + timedelta(days=d), (0, 0))[1] for d in range(7))
            serie_mes_lista.append(AsistenciaDiaSemana(f"Sem {idx + 1}", pres, aus))

        return ResumenPanel(
            asistencia_hoy_porcentaje=porcentaje,
            presentes_hoy=presentes_hoy,
            total_estudiantes_activos=total_activos,
            ausentes_hoy=ausentes_hoy,
            incidencias_pendientes=inc_pendientes,
            avisos_publicados=avisos_pub,
            serie_semanal=serie_5d,
            serie_15d=tuple(serie_15d_lista),
            serie_mes=tuple(serie_mes_lista),
        )

    def listar_incidencias_recientes(self, limite: int = 8) -> list[Incidencia]:
        if self._repo_incidencias is not None:
            filas = self._repo_incidencias.listar_incidencias()[:limite]
            return [
                Incidencia(
                    id_incidencia=int(f["id_incidencia"]),
                    id_usuario=0,
                    reportado_por=str(f["reportado_por"]),
                    descripcion=str(f["descripcion"]),
                    ubicacion=str(f["ubicacion"]),
                    categoria=str(f["categoria"]),
                    fecha=str(f["fecha"]),
                    estado_seguimiento=str(f["estado_seguimiento"]),
                )
                for f in filas
            ]
        return []


class RepositorioReportesPostgres(RepositorioReportesBase):
    """Consultas en PostgreSQL para reportes y exportación PDF."""

    def __init__(self) -> None:
        self.ultimo_error: str | None = None

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        return _secciones_disponibles_pg(usuario)

    def consultar_reporte_asistencia(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        self.ultimo_error = None
        filtros = ["1 = 1"]
        params: list[object] = []
        if usuario.permisos.solo_sus_secciones:
            filtros.append("d.id_usuario = %s")
            params.append(usuario.id_usuario)
        if nombre_seccion:
            filtros.append("s.nombre = %s")
            params.append(nombre_seccion)
        if fecha_desde:
            try:
                params.append(date.fromisoformat(fecha_desde))
                filtros.append("a.fecha >= %s")
            except ValueError:
                pass
        if fecha_hasta:
            try:
                params.append(date.fromisoformat(fecha_hasta))
                filtros.append("a.fecha <= %s")
            except ValueError:
                pass

        consulta = f"""
            SELECT TO_CHAR(a.fecha, 'YYYY-MM-DD') AS fecha,
                   s.nombre AS seccion,
                   e.documento,
                   e.nombre AS estudiante,
                   a.estado,
                   COALESCE(NULLIF(a.observacion, ''), '-') AS observacion
            FROM asistencias a
            JOIN secciones s ON s.id_seccion = a.id_seccion
            JOIN docentes d ON d.id_docente = s.id_docente
            JOIN estudiantes e ON e.id_estudiante = a.id_estudiante
            WHERE {' AND '.join(filtros)}
            ORDER BY a.fecha DESC, s.nombre, e.nombre;
        """
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(consulta, tuple(params))
                filas = cur.fetchall()
            return [
                {
                    "fecha": str(f[0]),
                    "seccion": str(f[1]),
                    "documento": str(f[2]),
                    "estudiante": str(f[3]),
                    "estado": str(f[4]),
                    "observacion": str(f[5]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def consultar_reporte_incidencias(
        self,
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        self.ultimo_error = None
        filtros = ["1 = 1"]
        params: list[object] = []
        if fecha_desde:
            try:
                params.append(date.fromisoformat(fecha_desde))
                filtros.append("i.fecha >= %s")
            except ValueError:
                pass
        if fecha_hasta:
            try:
                params.append(date.fromisoformat(fecha_hasta))
                filtros.append("i.fecha <= %s")
            except ValueError:
                pass

        consulta = f"""
            SELECT TO_CHAR(i.fecha, 'YYYY-MM-DD') AS fecha,
                   i.ubicacion,
                   c.nombre AS categoria,
                   i.descripcion,
                   u.nombre AS reportado_por,
                   i.estado_seguimiento
            FROM incidencias i
            JOIN categorias_incidencias c ON c.id_categoria = i.id_categoria
            JOIN usuarios u ON u.id_usuario = i.id_usuario
            WHERE {' AND '.join(filtros)}
            ORDER BY i.fecha DESC, i.id_incidencia DESC;
        """
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(consulta, tuple(params))
                filas = cur.fetchall()
            return [
                {
                    "fecha": str(f[0]),
                    "ubicacion": str(f[1]),
                    "categoria": str(f[2]),
                    "descripcion": str(f[3]),
                    "reportado_por": str(f[4]),
                    "estado": str(f[5]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def consultar_reporte_matricula(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
    ) -> list[dict[str, object]]:
        self.ultimo_error = None
        filtros = ["1 = 1"]
        params: list[object] = []
        if usuario.permisos.solo_sus_secciones:
            filtros.append("d.id_usuario = %s")
            params.append(usuario.id_usuario)
        if nombre_seccion:
            filtros.append("s.nombre = %s")
            params.append(nombre_seccion)

        consulta = f"""
            SELECT s.nombre AS seccion,
                   s.grado,
                   e.documento,
                   e.nombre AS estudiante,
                   TO_CHAR(m.fecha_ingreso, 'YYYY-MM-DD') AS fecha_ingreso,
                   m.estado
            FROM matriculas m
            JOIN secciones s ON s.id_seccion = m.id_seccion
            JOIN docentes d ON d.id_docente = s.id_docente
            JOIN estudiantes e ON e.id_estudiante = m.id_estudiante
            WHERE {' AND '.join(filtros)}
            ORDER BY s.nombre, e.nombre;
        """
        try:
            with conectar_postgres() as conn, conn.cursor() as cur:
                cur.execute(consulta, tuple(params))
                filas = cur.fetchall()
            return [
                {
                    "seccion": str(f[0]),
                    "grado": str(f[1]),
                    "documento": str(f[2]),
                    "estudiante": str(f[3]),
                    "fecha_ingreso": str(f[4]),
                    "estado": str(f[5]),
                }
                for f in filas
            ]
        except psycopg.Error as exc:
            self.ultimo_error = mensaje_error_conexion(exc)
            return []

    def registrar_respaldo_simulado(
        self,
        usuario: Usuario,
    ) -> tuple[dict[str, object] | None, str | None]:
        return None, "Use respaldo PostgreSQL real."

    def listar_respaldos_simulados(self) -> list[dict[str, object]]:
        return []
