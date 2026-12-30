"""Implementación en memoria de los repositorios para la Fase 1."""

from datetime import date, datetime
import re
import secrets

from datos.datos_ejemplo import (
    crear_actividades_iniciales,
    crear_asistencias_iniciales,
    crear_avisos_iniciales,
    crear_docentes_iniciales,
    crear_estudiantes_iniciales,
    crear_historial_incidencias_inicial,
    crear_horarios_iniciales,
    crear_incidencias_iniciales,
    crear_matriculas_iniciales,
    crear_secciones_iniciales,
    crear_serie_semanal_inicial,
    crear_usuarios_iniciales,
    hashear_clave,
    verificar_clave,
)
from datos.modelos import (
    ActividadEscolar,
    AvisoInstitucional,
    CATEGORIAS_INCIDENCIA,
    CambioIncidencia,
    Docente,
    ESTADOS_ASISTENCIA,
    ESTADOS_INCIDENCIA,
    Estudiante,
    HorarioClase,
    Incidencia,
    Matricula,
    NOMBRE_INSTITUCION,
    RegistroAsistencia,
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

_PATRON_CEDULA = re.compile(r"^[VE]-\d{6,9}$")
_PATRON_DOC_ESTUDIANTE = re.compile(r"^(?:[VE]-\d{6,9}|CE-\d{8,14})$")
_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_fortaleza_clave(clave: str) -> str | None:
    """Valida requisitos mínimos de contraseña sin almacenar texto plano."""
    limpia = clave.strip()
    if len(limpia) < 8:
        return "La contraseña debe tener al menos 8 caracteres."
    if limpia != clave:
        return "La contraseña no debe tener espacios al inicio o al final."
    if not any(c.isalpha() for c in limpia) or not any(c.isdigit() for c in limpia):
        return "La contraseña debe incluir al menos una letra y un número."
    return None


class AlmacenMemoria:
    """Estado compartido en memoria entre módulos durante la sesión de Fase 1."""

    def __init__(self) -> None:
        usuarios_con_hash = crear_usuarios_iniciales()
        self.usuarios: list[Usuario] = [usr for usr, _ in usuarios_con_hash]
        self.hashes_clave: dict[int, bytes] = {
            usr.id_usuario: clave_hash for usr, clave_hash in usuarios_con_hash
        }
        self.hashes_clave_temporal: dict[int, bytes] = {}
        self.hashes_codigos_coord: list[bytes] = []
        self.docentes: list[Docente] = crear_docentes_iniciales(self.usuarios)
        self.estudiantes: list[Estudiante] = crear_estudiantes_iniciales()
        self.secciones: list[Seccion] = crear_secciones_iniciales()
        self.matriculas: list[Matricula] = crear_matriculas_iniciales()
        self.asistencias: list[RegistroAsistencia] = crear_asistencias_iniciales(self.matriculas)
        self.horarios: list[HorarioClase] = crear_horarios_iniciales()
        self.actividades: list[ActividadEscolar] = crear_actividades_iniciales()
        self.avisos: list[AvisoInstitucional] = crear_avisos_iniciales()
        self.incidencias: list[Incidencia] = crear_incidencias_iniciales()
        self.historial_incidencias: list[CambioIncidencia] = crear_historial_incidencias_inicial(
            self.incidencias
        )
        self.respaldos_simulados: list[dict[str, object]] = []
        self.serie_semanal = crear_serie_semanal_inicial()

    def siguiente_id_usuario(self) -> int:
        return max((u.id_usuario for u in self.usuarios), default=0) + 1

    def siguiente_id_docente(self) -> int:
        return max((d.id_docente for d in self.docentes), default=0) + 1

    def siguiente_id_estudiante(self) -> int:
        return max((e.id_estudiante for e in self.estudiantes), default=0) + 1

    def siguiente_id_seccion(self) -> int:
        return max((s.id_seccion for s in self.secciones), default=0) + 1

    def siguiente_id_asistencia(self) -> int:
        return max((a.id_asistencia for a in self.asistencias), default=0) + 1

    def siguiente_id_horario(self) -> int:
        return max((h.id_horario for h in self.horarios), default=0) + 1

    def siguiente_id_actividad(self) -> int:
        return max((a.id_actividad for a in self.actividades), default=0) + 1

    def siguiente_id_aviso(self) -> int:
        return max((a.id_aviso for a in self.avisos), default=0) + 1

    def siguiente_id_incidencia(self) -> int:
        return max((i.id_incidencia for i in self.incidencias), default=0) + 1

    def siguiente_id_auditoria(self) -> int:
        return max((h.id_auditoria for h in self.historial_incidencias), default=0) + 1

    def secciones_de_usuario(self, usuario: Usuario) -> list[Seccion]:
        if not usuario.permisos.solo_sus_secciones:
            return list(self.secciones)
        docente = self.docente_de_usuario(usuario.id_usuario)
        if docente is None:
            return []
        return [s for s in self.secciones if s.id_docente == docente.id_docente]

    def docente_de_usuario(self, id_usuario: int) -> Docente | None:
        for docente in self.docentes:
            if docente.id_usuario == id_usuario:
                return docente
        return None


class RepositorioAutenticacionMemoria(RepositorioAutenticacionBase):
    """Repositorio ficticio con hashes bcrypt en memoria para acceso, registro y recuperación."""

    def __init__(self, almacen: AlmacenMemoria | None = None) -> None:
        self._almacen = almacen or AlmacenMemoria()

    def autenticar(self, correo: str, clave: str) -> tuple[Usuario | None, str | None]:
        """Valida formato básico, estado de cuenta y hash bcrypt."""
        correo_limpio = correo.strip().lower()
        if not correo_limpio:
            return None, "Ingrese su correo electrónico institucional."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "El formato del correo electrónico no es válido."
        if not clave:
            return None, "Ingrese su contraseña."

        for usuario in self._almacen.usuarios:
            if usuario.correo.lower() == correo_limpio:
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

                hash_temp = self._almacen.hashes_clave_temporal.get(usuario.id_usuario)
                if hash_temp is not None and verificar_clave(clave, hash_temp):
                    usuario.requiere_cambio_clave = True
                    return usuario, None

                hash_principal = self._almacen.hashes_clave.get(usuario.id_usuario)
                if hash_principal is not None and verificar_clave(clave, hash_principal):
                    return usuario, None

                return None, "Correo o contraseña incorrectos."

        return None, "Correo o contraseña incorrectos."

    def listar_cuentas_prueba(self) -> list[Usuario]:
        """Retorna las cuentas de prueba visibles (sin exponer contraseñas)."""
        return [u for u in self._almacen.usuarios if u.id_usuario in (1, 2, 3, 4, 7)]

    def hay_usuarios(self) -> tuple[bool, str | None]:
        return len(self._almacen.usuarios) > 0, None

    def crear_primer_coordinador(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None, str | None]:
        if self._almacen.usuarios:
            return None, None, "Ya existe al menos un usuario registrado."
        nombre_limpio = nombre.strip()
        ced_limpia = cedula.strip().upper()
        correo_limpio = correo.strip().lower()
        if not nombre_limpio:
            return None, None, "El nombre completo es obligatorio."
        if not _PATRON_CEDULA.match(ced_limpia):
            return None, None, "La cédula debe tener formato V-12345678 o E-12345678."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, None, "Ingrese un correo electrónico válido."
        err_clave = validar_fortaleza_clave(clave)
        if err_clave:
            return None, None, err_clave
        if clave != confirmar_clave:
            return None, None, "Las contraseñas no coinciden."

        codigo = f"GRACI-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        coord = Usuario(
            id_usuario=self._almacen.siguiente_id_usuario(),
            cedula=ced_limpia,
            nombre=nombre_limpio,
            correo=correo_limpio,
            rol="Coordinador",
            activo=True,
            especialidad=especialidad.strip() or "Coordinación Académica",
            estado_cuenta="Activo",
            requiere_cambio_clave=False,
        )
        self._almacen.usuarios.append(coord)
        self._almacen.hashes_clave[coord.id_usuario] = hashear_clave(clave)
        self._almacen.hashes_codigos_coord = [hashear_clave(codigo)]
        return coord, codigo, None

    def registrar_solicitud(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None]:
        """Registra una solicitud en estado Pendiente sin acceso hasta aprobación."""
        nombre_limpio = nombre.strip()
        ced_limpia = cedula.strip().upper()
        correo_limpio = correo.strip().lower()

        if not nombre_limpio:
            return None, "El nombre completo es obligatorio."
        if not _PATRON_CEDULA.match(ced_limpia):
            return None, "La cédula debe tener formato V-12345678 o E-12345678."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "Ingrese un correo electrónico válido."

        err_clave = validar_fortaleza_clave(clave)
        if err_clave:
            return None, err_clave
        if clave != confirmar_clave:
            return None, "Las contraseñas no coinciden."

        for usr in self._almacen.usuarios:
            if usr.cedula.upper() == ced_limpia:
                return None, "Ya existe una cuenta o solicitud con esa cédula."
            if usr.correo.lower() == correo_limpio:
                return None, "Ya existe una cuenta o solicitud con ese correo."

        nuevo = Usuario(
            id_usuario=self._almacen.siguiente_id_usuario(),
            cedula=ced_limpia,
            nombre=nombre_limpio,
            correo=correo_limpio,
            rol="Sin asignar",
            activo=False,
            especialidad=especialidad.strip() or "Por definir",
            estado_cuenta="Pendiente",
            requiere_cambio_clave=False,
        )
        self._almacen.usuarios.append(nuevo)
        self._almacen.hashes_clave[nuevo.id_usuario] = hashear_clave(clave)
        return nuevo, None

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

        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_usuario:
                self._almacen.hashes_clave[id_usuario] = hashear_clave(nueva_clave)
                self._almacen.hashes_clave_temporal.pop(id_usuario, None)
                usr.requiere_cambio_clave = False
                return True, None
        return False, "Usuario no encontrado."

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

        coordinador = next(
            (
                u
                for u in self._almacen.usuarios
                if u.correo.lower() == correo_limpio
                and u.rol == "Coordinador"
                and u.activo
            ),
            None,
        )
        if coordinador is None:
            return None, "No existe un Coordinador activo con ese correo electrónico."

        indice_valido = -1
        for idx, h_cod in enumerate(self._almacen.hashes_codigos_coord):
            if verificar_clave(codigo_limpio, h_cod):
                indice_valido = idx
                break

        if indice_valido < 0:
            return (
                None,
                "Código de recuperación inválido o ya utilizado. Genere uno en Usuarios y permisos.",
            )

        # Código de un solo uso: se invalida inmediatamente al consumirlo.
        self._almacen.hashes_codigos_coord.pop(indice_valido)
        self._almacen.hashes_clave[coordinador.id_usuario] = hashear_clave(nueva_clave)
        self._almacen.hashes_clave_temporal.pop(coordinador.id_usuario, None)
        coordinador.requiere_cambio_clave = False
        return coordinador, None


class RepositorioPanelMemoria(RepositorioPanelBase):
    """Provee indicadores del Panel a partir del almacén en memoria."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def obtener_resumen(self, usuario: Usuario) -> ResumenPanel:
        secciones_ids = {s.id_seccion for s in self._almacen.secciones_de_usuario(usuario)}
        estudiantes_activos_ids = {e.id_estudiante for e in self._almacen.estudiantes if e.activo}

        if usuario.permisos.solo_sus_secciones:
            matriculados_ids = {
                m.id_estudiante
                for m in self._almacen.matriculas
                if m.id_seccion in secciones_ids
                and m.estado == "Activa"
                and m.id_estudiante in estudiantes_activos_ids
            }
            total_activos = len(matriculados_ids)
        else:
            total_activos = len(estudiantes_activos_ids)

        hoy = date.today().isoformat()
        registros_hoy = [
            a
            for a in self._almacen.asistencias
            if a.fecha == hoy and a.id_seccion in secciones_ids
        ]

        if registros_hoy:
            presentes = sum(
                1 for r in registros_hoy if r.estado in ("Presente", "Retardo", "Justificado")
            )
            ausentes = sum(1 for r in registros_hoy if r.estado == "Ausente")
            base_porcentaje = len(registros_hoy)
        else:
            ausentes = min(2, total_activos)
            presentes = max(0, total_activos - ausentes)
            base_porcentaje = total_activos

        porcentaje = round((presentes / base_porcentaje) * 100) if base_porcentaje else 0
        if self._repo_incidencias is not None:
            pendientes = sum(
                1
                for inc in self._repo_incidencias.listar_incidencias()
                if inc.get("estado_seguimiento") in ("Abierta", "En revisión")
            )
        else:
            pendientes = sum(
                1
                for inc in self._almacen.incidencias
                if inc.estado_seguimiento in ("Abierta", "En revisión")
            )
        avisos_publicados = sum(
            1 for av in self._almacen.avisos if av.estado_compartir == "Publicado"
        )

        return ResumenPanel(
            asistencia_hoy_porcentaje=porcentaje,
            presentes_hoy=presentes,
            total_estudiantes_activos=total_activos,
            ausentes_hoy=ausentes,
            incidencias_pendientes=pendientes,
            avisos_publicados=avisos_publicados,
            serie_semanal=self._almacen.serie_semanal,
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
        ordenadas = sorted(
            self._almacen.incidencias,
            key=lambda inc: (inc.fecha, inc.id_incidencia),
            reverse=True,
        )
        return ordenadas[:limite]


class RepositorioUsuariosMemoria(RepositorioUsuariosBase):
    """Gestión de usuarios ficticios en memoria (solo Coordinador)."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def listar_usuarios(self) -> list[Usuario]:
        return list(self._almacen.usuarios)

    def _validar_datos(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        id_excluir: int | None = None,
    ) -> str | None:
        cedula_limpia = cedula.strip().upper()
        nombre_limpio = nombre.strip()
        correo_limpio = correo.strip().lower()

        if not nombre_limpio:
            return "El nombre completo es obligatorio."
        if not _PATRON_CEDULA.match(cedula_limpia):
            return "La cédula debe tener formato V-12345678 o E-12345678."
        if not _PATRON_CORREO.match(correo_limpio):
            return "Ingrese un correo electrónico válido."

        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_excluir:
                continue
            if usr.cedula.upper() == cedula_limpia:
                return "Ya existe un usuario con esa cédula."
            if usr.correo.lower() == correo_limpio:
                return "Ya existe un usuario con ese correo electrónico."
        return None

    def crear_usuario(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
        clave_ficticia: str,
    ) -> tuple[Usuario | None, str | None]:
        error = self._validar_datos(cedula, nombre, correo)
        if error:
            return None, error
        err_clave = validar_fortaleza_clave(clave_ficticia)
        if err_clave:
            return None, err_clave

        nuevo = Usuario(
            id_usuario=self._almacen.siguiente_id_usuario(),
            cedula=cedula.strip().upper(),
            nombre=nombre.strip(),
            correo=correo.strip().lower(),
            rol=rol,
            activo=True,
            especialidad=especialidad.strip(),
            estado_cuenta="Activo",
        )
        self._almacen.usuarios.append(nuevo)
        self._almacen.hashes_clave[nuevo.id_usuario] = hashear_clave(clave_ficticia)

        if rol == "Docente":
            self._almacen.docentes.append(
                Docente(
                    id_docente=self._almacen.siguiente_id_docente(),
                    id_usuario=nuevo.id_usuario,
                    nombre=nuevo.nombre,
                    cedula=nuevo.cedula,
                    correo=nuevo.correo,
                    especialidad=nuevo.especialidad or "Educación Primaria",
                    activo=True,
                )
            )
        return nuevo, None

    def editar_usuario(
        self,
        id_usuario: int,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
    ) -> tuple[Usuario | None, str | None]:
        error = self._validar_datos(cedula, nombre, correo, id_excluir=id_usuario)
        if error:
            return None, error

        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_usuario:
                usr.cedula = cedula.strip().upper()
                usr.nombre = nombre.strip()
                usr.correo = correo.strip().lower()
                usr.rol = rol
                usr.especialidad = especialidad.strip()

                docente = self._almacen.docente_de_usuario(id_usuario)
                if rol == "Docente":
                    if docente is None:
                        self._almacen.docentes.append(
                            Docente(
                                id_docente=self._almacen.siguiente_id_docente(),
                                id_usuario=usr.id_usuario,
                                nombre=usr.nombre,
                                cedula=usr.cedula,
                                correo=usr.correo,
                                especialidad=usr.especialidad or "Educación Primaria",
                                activo=usr.activo,
                            )
                        )
                    else:
                        docente.nombre = usr.nombre
                        docente.cedula = usr.cedula
                        docente.correo = usr.correo
                        docente.especialidad = usr.especialidad
                        docente.activo = usr.activo
                elif docente is not None:
                    docente.activo = False
                return usr, None
        return None, "No se encontró el usuario seleccionado."

    def cambiar_estado_usuario(
        self,
        id_usuario: int,
        id_usuario_actual: int,
    ) -> tuple[Usuario | None, str | None]:
        if id_usuario == id_usuario_actual:
            return None, "No puedes suspender la cuenta con la que iniciaste sesión."
        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_usuario:
                if usr.estado_cuenta == "Pendiente":
                    return None, "Las solicitudes pendientes deben aprobarse antes de activar o suspender."
                usr.activo = not usr.activo
                usr.estado_cuenta = "Activo" if usr.activo else "Suspendido"
                docente = self._almacen.docente_de_usuario(id_usuario)
                if docente is not None:
                    docente.activo = usr.activo
                return usr, None
        return None, "Usuario no encontrado."

    def aprobar_solicitud(
        self,
        id_usuario: int,
        rol_asignado: str,
    ) -> tuple[Usuario | None, str | None]:
        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_usuario:
                if usr.estado_cuenta != "Pendiente":
                    return None, "El usuario seleccionado no está pendiente de aprobación."
                usr.rol = rol_asignado
                usr.activo = True
                usr.estado_cuenta = "Activo"
                if rol_asignado == "Docente" and self._almacen.docente_de_usuario(id_usuario) is None:
                    self._almacen.docentes.append(
                        Docente(
                            id_docente=self._almacen.siguiente_id_docente(),
                            id_usuario=usr.id_usuario,
                            nombre=usr.nombre,
                            cedula=usr.cedula,
                            correo=usr.correo,
                            especialidad=usr.especialidad or "Educación Primaria",
                            activo=True,
                        )
                    )
                return usr, None
        return None, "Solicitud de usuario no encontrada."

    def rechazar_solicitud(self, id_usuario: int) -> tuple[bool, str | None]:
        for idx, usr in enumerate(self._almacen.usuarios):
            if usr.id_usuario == id_usuario:
                if usr.estado_cuenta != "Pendiente":
                    return False, "Solo se pueden rechazar solicitudes en estado Pendiente."
                self._almacen.usuarios.pop(idx)
                self._almacen.hashes_clave.pop(id_usuario, None)
                self._almacen.hashes_clave_temporal.pop(id_usuario, None)
                return True, None
        return False, "Solicitud no encontrada."

    def generar_clave_temporal(
        self,
        id_usuario: int,
    ) -> tuple[str | None, str | None]:
        for usr in self._almacen.usuarios:
            if usr.id_usuario == id_usuario:
                if usr.estado_cuenta != "Activo" or not usr.activo:
                    return None, "Solo se puede generar contraseña temporal a cuentas activas."
                sufijo = secrets.token_hex(3).upper()
                clave_temporal = f"Tmp{sufijo}9"
                self._almacen.hashes_clave_temporal[id_usuario] = hashear_clave(clave_temporal)
                usr.requiere_cambio_clave = True
                return clave_temporal, None
        return None, "Usuario no encontrado."

    def generar_codigo_recuperacion_coordinador(
        self,
        id_coordinador: int,
    ) -> tuple[str | None, str | None]:
        coordinador = next(
            (u for u in self._almacen.usuarios if u.id_usuario == id_coordinador and u.rol == "Coordinador"),
            None,
        )
        if coordinador is None:
            return None, "Solo un Coordinador activo puede generar su código de recuperación."
        bloque_a = secrets.token_hex(2).upper()
        bloque_b = secrets.token_hex(2).upper()
        codigo = f"GRACI-{bloque_a}-{bloque_b}"
        # Se reemplaza el código anterior para mantener un único código vigente de un solo uso.
        self._almacen.hashes_codigos_coord = [hashear_clave(codigo)]
        return codigo, None

    def tiene_codigo_recuperacion_activo(self) -> bool:
        return len(self._almacen.hashes_codigos_coord) > 0


class RepositorioEscolarMemoria(RepositorioEscolarBase):
    """Gestión en memoria de estudiantes, docentes, secciones y matrícula."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def _secciones_visibles_obj(self, usuario: Usuario) -> list[Seccion]:
        if not usuario.permisos.solo_sus_secciones:
            return list(self._almacen.secciones)
        docente = self._almacen.docente_de_usuario(usuario.id_usuario)
        if docente is None:
            return []
        return [s for s in self._almacen.secciones if s.id_docente == docente.id_docente]

    def _mapa_secciones_estudiante(self) -> dict[int, list[str]]:
        secciones_por_id = {s.id_seccion: s.nombre for s in self._almacen.secciones}
        mapa: dict[int, list[str]] = {}
        for mat in self._almacen.matriculas:
            if mat.estado == "Activa":
                nombre_sec = secciones_por_id.get(mat.id_seccion)
                if nombre_sec:
                    mapa.setdefault(mat.id_estudiante, []).append(nombre_sec)
        return mapa

    def listar_estudiantes(self, usuario: Usuario) -> list[dict[str, object]]:
        secciones_map = self._mapa_secciones_estudiante()
        if usuario.permisos.solo_sus_secciones:
            ids_sec = {s.id_seccion for s in self._secciones_visibles_obj(usuario)}
            ids_est_permitidos = {
                m.id_estudiante
                for m in self._almacen.matriculas
                if m.id_seccion in ids_sec and m.estado == "Activa"
            }
            fuente = [e for e in self._almacen.estudiantes if e.id_estudiante in ids_est_permitidos]
        else:
            fuente = self._almacen.estudiantes

        resultado: list[dict[str, object]] = []
        for est in fuente:
            secciones = ", ".join(secciones_map.get(est.id_estudiante, [])) or "Sin matrícula"
            resultado.append(
                {
                    "id_estudiante": est.id_estudiante,
                    "documento": est.documento,
                    "nombre": est.nombre,
                    "fecha_nacimiento": est.fecha_nacimiento,
                    "secciones": secciones,
                    "estado": "Activo" if est.activo else "Inactivo",
                    "activo": est.activo,
                }
            )
        return resultado

    def _validar_estudiante(
        self,
        nombre: str,
        documento: str,
        id_excluir: int | None = None,
    ) -> str | None:
        if not nombre.strip():
            return "El nombre del estudiante es obligatorio."
        doc_limpio = documento.strip().upper()
        if not _PATRON_DOC_ESTUDIANTE.match(doc_limpio):
            return "Use formato de cédula (V-12345678) o cédula escolar (CE-11928374651)."
        for est in self._almacen.estudiantes:
            if est.id_estudiante == id_excluir:
                continue
            if est.documento.upper() == doc_limpio:
                return "Ya existe un estudiante registrado con ese documento."
        return None

    def crear_estudiante(
        self,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool = True,
    ) -> tuple[Estudiante | None, str | None]:
        error = self._validar_estudiante(nombre, documento)
        if error:
            return None, error
        nuevo = Estudiante(
            id_estudiante=self._almacen.siguiente_id_estudiante(),
            nombre=nombre.strip(),
            documento=documento.strip().upper(),
            fecha_nacimiento=fecha_nacimiento.strip(),
            activo=activo,
        )
        self._almacen.estudiantes.append(nuevo)
        return nuevo, None

    def editar_estudiante(
        self,
        id_estudiante: int,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool,
    ) -> tuple[Estudiante | None, str | None]:
        error = self._validar_estudiante(nombre, documento, id_excluir=id_estudiante)
        if error:
            return None, error
        for est in self._almacen.estudiantes:
            if est.id_estudiante == id_estudiante:
                est.nombre = nombre.strip()
                est.documento = documento.strip().upper()
                est.fecha_nacimiento = fecha_nacimiento.strip()
                est.activo = activo
                return est, None
        return None, "Estudiante no encontrado."

    def listar_docentes(self, usuario: Usuario) -> list[dict[str, object]]:
        conteo_secciones: dict[int, int] = {}
        for sec in self._almacen.secciones:
            conteo_secciones[sec.id_docente] = conteo_secciones.get(sec.id_docente, 0) + 1

        fuente = self._almacen.docentes
        if usuario.permisos.solo_sus_secciones:
            fuente = [d for d in fuente if d.id_usuario == usuario.id_usuario]

        return [
            {
                "id_docente": doc.id_docente,
                "cedula": doc.cedula,
                "nombre": doc.nombre,
                "correo": doc.correo,
                "especialidad": doc.especialidad,
                "secciones_asignadas": conteo_secciones.get(doc.id_docente, 0),
                "estado": "Activo" if doc.activo else "Suspendido",
                "activo": doc.activo,
            }
            for doc in fuente
        ]

    def crear_docente(
        self,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
    ) -> tuple[Docente | None, str | None]:
        ced_limpia = cedula.strip().upper()
        correo_limpio = correo.strip().lower()
        if not nombre.strip():
            return None, "El nombre del docente es obligatorio."
        if not _PATRON_CEDULA.match(ced_limpia):
            return None, "La cédula debe tener formato V-12345678 o E-12345678."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "El correo electrónico del docente no es válido."

        for doc in self._almacen.docentes:
            if doc.cedula.upper() == ced_limpia or doc.correo.lower() == correo_limpio:
                return None, "Ya existe un docente con esa cédula o correo."

        id_usuario = self._almacen.siguiente_id_usuario()
        usuario = Usuario(
            id_usuario=id_usuario,
            cedula=ced_limpia,
            nombre=nombre.strip(),
            correo=correo_limpio,
            rol="Docente",
            activo=True,
            especialidad=especialidad.strip(),
        )
        self._almacen.usuarios.append(usuario)
        self._almacen.hashes_clave[id_usuario] = hashear_clave(
            f"Doc{secrets.token_hex(3)}9"
        )

        nuevo = Docente(
            id_docente=self._almacen.siguiente_id_docente(),
            id_usuario=id_usuario,
            nombre=usuario.nombre,
            cedula=usuario.cedula,
            correo=usuario.correo,
            especialidad=especialidad.strip() or "Educación Primaria",
            activo=True,
        )
        self._almacen.docentes.append(nuevo)
        return nuevo, None

    def editar_docente(
        self,
        id_docente: int,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
        activo: bool,
    ) -> tuple[Docente | None, str | None]:
        ced_limpia = cedula.strip().upper()
        correo_limpio = correo.strip().lower()
        if not nombre.strip():
            return None, "El nombre del docente es obligatorio."
        if not _PATRON_CEDULA.match(ced_limpia):
            return None, "La cédula debe tener formato V-12345678 o E-12345678."
        if not _PATRON_CORREO.match(correo_limpio):
            return None, "El correo electrónico del docente no es válido."

        for doc in self._almacen.docentes:
            if doc.id_docente != id_docente and (
                doc.cedula.upper() == ced_limpia or doc.correo.lower() == correo_limpio
            ):
                return None, "Otro docente ya tiene esa cédula o correo."

        for doc in self._almacen.docentes:
            if doc.id_docente == id_docente:
                doc.nombre = nombre.strip()
                doc.cedula = ced_limpia
                doc.correo = correo_limpio
                doc.especialidad = especialidad.strip()
                doc.activo = activo
                for usr in self._almacen.usuarios:
                    if usr.id_usuario == doc.id_usuario:
                        usr.nombre = doc.nombre
                        usr.cedula = doc.cedula
                        usr.correo = doc.correo
                        usr.especialidad = doc.especialidad
                        usr.activo = activo
                        break
                return doc, None
        return None, "Docente no encontrado."

    def listar_secciones(self, usuario: Usuario) -> list[dict[str, object]]:
        docentes_map = {d.id_docente: d.nombre for d in self._almacen.docentes}
        conteo_mat: dict[int, int] = {}
        for mat in self._almacen.matriculas:
            if mat.estado == "Activa":
                conteo_mat[mat.id_seccion] = conteo_mat.get(mat.id_seccion, 0) + 1

        resultado: list[dict[str, object]] = []
        for sec in self._secciones_visibles_obj(usuario):
            resultado.append(
                {
                    "id_seccion": sec.id_seccion,
                    "nombre": sec.nombre,
                    "grado": sec.grado,
                    "turno": sec.turno,
                    "id_docente": sec.id_docente,
                    "docente": docentes_map.get(sec.id_docente, "Sin asignar"),
                    "matriculados": conteo_mat.get(sec.id_seccion, 0),
                }
            )
        return resultado

    def crear_seccion(
        self,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            return None, "El nombre de la sección es obligatorio."
        for sec in self._almacen.secciones:
            if sec.nombre.lower() == nombre_limpio.lower():
                return None, "Ya existe una sección con ese nombre."
        nueva = Seccion(
            id_seccion=self._almacen.siguiente_id_seccion(),
            nombre=nombre_limpio,
            grado=grado,
            turno=turno,
            id_docente=id_docente,
        )
        self._almacen.secciones.append(nueva)
        return nueva, None

    def editar_seccion(
        self,
        id_seccion: int,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            return None, "El nombre de la sección es obligatorio."
        for sec in self._almacen.secciones:
            if sec.id_seccion != id_seccion and sec.nombre.lower() == nombre_limpio.lower():
                return None, "Ya existe otra sección con ese nombre."
        for sec in self._almacen.secciones:
            if sec.id_seccion == id_seccion:
                sec.nombre = nombre_limpio
                sec.grado = grado
                sec.turno = turno
                sec.id_docente = id_docente
                return sec, None
        return None, "Sección no encontrada."

    def listar_matricula_seccion(self, id_seccion: int) -> list[dict[str, object]]:
        estudiantes_map = {e.id_estudiante: e for e in self._almacen.estudiantes}
        resultado: list[dict[str, object]] = []
        for mat in self._almacen.matriculas:
            if mat.id_seccion != id_seccion:
                continue
            est = estudiantes_map.get(mat.id_estudiante)
            if est is None:
                continue
            resultado.append(
                {
                    "id_estudiante": est.id_estudiante,
                    "id_seccion": id_seccion,
                    "documento": est.documento,
                    "nombre": est.nombre,
                    "fecha_ingreso": mat.fecha_ingreso,
                    "estado": mat.estado,
                }
            )
        return resultado

    def listar_estudiantes_disponibles_seccion(self, id_seccion: int) -> list[Estudiante]:
        ya_activos = {
            m.id_estudiante
            for m in self._almacen.matriculas
            if m.id_seccion == id_seccion and m.estado == "Activa"
        }
        return [
            e
            for e in self._almacen.estudiantes
            if e.activo and e.id_estudiante not in ya_activos
        ]

    def matricular_estudiante(
        self,
        id_estudiante: int,
        id_seccion: int,
        fecha_ingreso: str,
    ) -> tuple[bool, str | None]:
        for mat in self._almacen.matriculas:
            if mat.id_estudiante == id_estudiante and mat.id_seccion == id_seccion:
                mat.estado = "Activa"
                mat.fecha_ingreso = fecha_ingreso.strip()
                return True, None
        self._almacen.matriculas.append(
            Matricula(
                id_estudiante=id_estudiante,
                id_seccion=id_seccion,
                fecha_ingreso=fecha_ingreso.strip(),
                estado="Activa",
            )
        )
        return True, None

    def retirar_matricula(self, id_estudiante: int, id_seccion: int) -> tuple[bool, str | None]:
        for mat in self._almacen.matriculas:
            if mat.id_estudiante == id_estudiante and mat.id_seccion == id_seccion:
                mat.estado = "Retirada"
                return True, None
        return False, "No se encontró el registro de matrícula."


class RepositorioAsistenciaMemoria(RepositorioAsistenciaBase):
    """Gestión de planillas diarias e historial de asistencia en memoria."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        return self._almacen.secciones_de_usuario(usuario)

    def cargar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
    ) -> list[dict[str, object]]:
        estudiantes_map = {e.id_estudiante: e for e in self._almacen.estudiantes}
        existentes = {
            (a.id_estudiante, a.id_seccion, a.fecha): a
            for a in self._almacen.asistencias
            if a.id_seccion == id_seccion and a.fecha == fecha
        }
        filas: list[dict[str, object]] = []
        for mat in self._almacen.matriculas:
            if mat.id_seccion != id_seccion or mat.estado != "Activa":
                continue
            est = estudiantes_map.get(mat.id_estudiante)
            if est is None or not est.activo:
                continue
            previo = existentes.get((est.id_estudiante, id_seccion, fecha))
            filas.append(
                {
                    "id_estudiante": est.id_estudiante,
                    "documento": est.documento,
                    "nombre": est.nombre,
                    "estado": previo.estado if previo else "Presente",
                    "observacion": previo.observacion if previo else "",
                }
            )
        filas.sort(key=lambda r: str(r["nombre"]))
        return filas

    def guardar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
        registros: list[dict[str, object]],
    ) -> tuple[int, str | None]:
        if not registros:
            return 0, "No hay estudiantes activos en la sección para guardar."
        fecha_limpia = fecha.strip()
        if not fecha_limpia:
            return 0, "Seleccione una fecha válida."

        existentes = {
            (a.id_estudiante, a.id_seccion, a.fecha): a
            for a in self._almacen.asistencias
        }
        guardados = 0
        for fila in registros:
            id_est = int(fila["id_estudiante"])
            estado = str(fila.get("estado", "Presente"))
            if estado not in ESTADOS_ASISTENCIA:
                return 0, f"Estado de asistencia no válido: {estado}"
            obs = str(fila.get("observacion", "")).strip()

            actual = existentes.get((id_est, id_seccion, fecha_limpia))
            if actual is not None:
                actual.estado = estado
                actual.observacion = obs
            else:
                self._almacen.asistencias.append(
                    RegistroAsistencia(
                        id_asistencia=self._almacen.siguiente_id_asistencia(),
                        id_estudiante=id_est,
                        id_seccion=id_seccion,
                        fecha=fecha_limpia,
                        estado=estado,
                        observacion=obs,
                    )
                )
            guardados += 1
        return guardados, None

    def listar_historial(self, usuario: Usuario) -> list[dict[str, object]]:
        secciones_visibles = {
            s.id_seccion: s.nombre for s in self._almacen.secciones_de_usuario(usuario)
        }
        estudiantes_map = {e.id_estudiante: e for e in self._almacen.estudiantes}
        resultado: list[dict[str, object]] = []
        for reg in self._almacen.asistencias:
            nombre_seccion = secciones_visibles.get(reg.id_seccion)
            if nombre_seccion is None:
                continue
            est = estudiantes_map.get(reg.id_estudiante)
            if est is None:
                continue
            resultado.append(
                {
                    "id_asistencia": reg.id_asistencia,
                    "fecha": reg.fecha,
                    "seccion": nombre_seccion,
                    "documento": est.documento,
                    "estudiante": est.nombre,
                    "estado": reg.estado,
                    "observacion": reg.observacion or "-",
                }
            )
        resultado.sort(
            key=lambda r: (str(r["fecha"]), str(r["seccion"]), str(r["estudiante"])),
            reverse=True,
        )
        return resultado


class RepositorioComunicacionMemoria(RepositorioComunicacionBase):
    """Gestión de horarios, actividades, avisos y generación de texto WhatsApp."""

    _PATRON_HORA = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        return self._almacen.secciones_de_usuario(usuario)

    def _mapa_docentes_por_id(self) -> dict[int, str]:
        return {d.id_docente: d.nombre for d in self._almacen.docentes}

    def _mapa_usuarios_por_id(self) -> dict[int, str]:
        return {u.id_usuario: u.nombre for u in self._almacen.usuarios}

    def listar_horarios(self, usuario: Usuario) -> list[dict[str, object]]:
        secciones_visibles = {
            s.id_seccion: s for s in self._almacen.secciones_de_usuario(usuario)
        }
        docentes_map = self._mapa_docentes_por_id()
        filas: list[dict[str, object]] = []
        for hor in self._almacen.horarios:
            sec = secciones_visibles.get(hor.id_seccion)
            if sec is None:
                continue
            filas.append(
                {
                    "id_horario": hor.id_horario,
                    "id_seccion": hor.id_seccion,
                    "seccion": sec.nombre,
                    "dia_semana": hor.dia_semana,
                    "hora_inicio": hor.hora_inicio,
                    "hora_fin": hor.hora_fin,
                    "asignatura": hor.asignatura,
                    "docente": docentes_map.get(sec.id_docente, "Sin asignar"),
                }
            )
        return filas

    def _validar_horario(
        self,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> str | None:
        if not asignatura.strip():
            return "El nombre de la asignatura es obligatorio."
        h_ini = hora_inicio.strip()
        h_fin = hora_fin.strip()
        if not self._PATRON_HORA.match(h_ini) or not self._PATRON_HORA.match(h_fin):
            return "Use formato de 24 horas HH:MM (por ejemplo 07:30 y 09:00)."
        if h_fin <= h_ini:
            return "La hora de fin debe ser posterior a la hora de inicio."
        return None

    def crear_horario(
        self,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        error = self._validar_horario(hora_inicio, hora_fin, asignatura)
        if error:
            return None, error
        nuevo = HorarioClase(
            id_horario=self._almacen.siguiente_id_horario(),
            id_seccion=id_seccion,
            dia_semana=dia_semana,
            hora_inicio=hora_inicio.strip(),
            hora_fin=hora_fin.strip(),
            asignatura=asignatura.strip(),
        )
        self._almacen.horarios.append(nuevo)
        return nuevo, None

    def editar_horario(
        self,
        id_horario: int,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        error = self._validar_horario(hora_inicio, hora_fin, asignatura)
        if error:
            return None, error
        for hor in self._almacen.horarios:
            if hor.id_horario == id_horario:
                hor.id_seccion = id_seccion
                hor.dia_semana = dia_semana
                hor.hora_inicio = hora_inicio.strip()
                hor.hora_fin = hora_fin.strip()
                hor.asignatura = asignatura.strip()
                return hor, None
        return None, "Horario no encontrado."

    def listar_actividades(self, usuario: Usuario) -> list[dict[str, object]]:
        secciones_visibles = {
            s.id_seccion: s.nombre for s in self._almacen.secciones_de_usuario(usuario)
        }
        usuarios_map = self._mapa_usuarios_por_id()
        filas: list[dict[str, object]] = []
        for act in self._almacen.actividades:
            nombre_sec = secciones_visibles.get(act.id_seccion)
            if nombre_sec is None:
                continue
            filas.append(
                {
                    "id_actividad": act.id_actividad,
                    "id_seccion": act.id_seccion,
                    "fecha": act.fecha,
                    "seccion": nombre_sec,
                    "titulo": act.titulo,
                    "descripcion": act.descripcion,
                    "responsable": usuarios_map.get(act.id_usuario, "Docente"),
                }
            )
        filas.sort(key=lambda r: str(r["fecha"]), reverse=True)
        return filas

    def crear_actividad(
        self,
        id_seccion: int,
        id_usuario: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        if not titulo.strip():
            return None, "El título de la actividad es obligatorio."
        if not descripcion.strip():
            return None, "La descripción de la actividad es obligatoria."
        nueva = ActividadEscolar(
            id_actividad=self._almacen.siguiente_id_actividad(),
            id_seccion=id_seccion,
            id_usuario=id_usuario,
            titulo=titulo.strip(),
            descripcion=descripcion.strip(),
            fecha=fecha.strip(),
        )
        self._almacen.actividades.append(nueva)
        return nueva, None

    def editar_actividad(
        self,
        id_actividad: int,
        id_seccion: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        if not titulo.strip():
            return None, "El título de la actividad es obligatorio."
        if not descripcion.strip():
            return None, "La descripción de la actividad es obligatoria."
        for act in self._almacen.actividades:
            if act.id_actividad == id_actividad:
                act.id_seccion = id_seccion
                act.titulo = titulo.strip()
                act.descripcion = descripcion.strip()
                act.fecha = fecha.strip()
                return act, None
        return None, "Actividad no encontrada."

    def listar_avisos(self) -> list[dict[str, object]]:
        usuarios_map = self._mapa_usuarios_por_id()
        filas = [
            {
                "id_aviso": av.id_aviso,
                "fecha": av.fecha,
                "titulo": av.titulo,
                "texto_generado": av.texto_generado,
                "canal": av.canal,
                "estado_compartir": av.estado_compartir,
                "autor": usuarios_map.get(av.id_usuario, "Personal"),
            }
            for av in self._almacen.avisos
        ]
        filas.sort(key=lambda r: (str(r["fecha"]), int(r["id_aviso"])), reverse=True)
        return filas

    def crear_aviso(
        self,
        id_usuario: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        if not titulo.strip():
            return None, "El título del aviso es obligatorio."
        if not texto_generado.strip():
            return None, "El contenido del aviso es obligatorio."
        nuevo = AvisoInstitucional(
            id_aviso=self._almacen.siguiente_id_aviso(),
            id_usuario=id_usuario,
            titulo=titulo.strip(),
            texto_generado=texto_generado.strip(),
            canal=canal,
            estado_compartir=estado_compartir,
            fecha=date.today().isoformat(),
        )
        self._almacen.avisos.append(nuevo)
        return nuevo, None

    def editar_aviso(
        self,
        id_aviso: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        if not titulo.strip():
            return None, "El título del aviso es obligatorio."
        if not texto_generado.strip():
            return None, "El contenido del aviso es obligatorio."
        for av in self._almacen.avisos:
            if av.id_aviso == id_aviso:
                av.titulo = titulo.strip()
                av.texto_generado = texto_generado.strip()
                av.canal = canal
                av.estado_compartir = estado_compartir
                return av, None
        return None, "Aviso no encontrado."

    def construir_texto_whatsapp_horario(self, id_seccion: int) -> str:
        sec = next((s for s in self._almacen.secciones if s.id_seccion == id_seccion), None)
        if sec is None:
            return ""
        bloques = [h for h in self._almacen.horarios if h.id_seccion == id_seccion]
        lineas = [
            f"*{NOMBRE_INSTITUCION}*",
            f"Horario escolar - {sec.nombre} ({sec.grado}, turno {sec.turno})",
            "----------------------------------------",
        ]
        if not bloques:
            lineas.append("Sin bloques de horario registrados para esta sección.")
        else:
            for h in bloques:
                lineas.append(f"- {h.dia_semana} | {h.hora_inicio} - {h.hora_fin}: {h.asignatura}")
        lineas.append("----------------------------------------")
        lineas.append("Mensaje informativo generado en GRACI para difusión manual.")
        return "\n".join(lineas)

    def construir_texto_whatsapp_actividad(self, id_actividad: int) -> str:
        act = next(
            (a for a in self._almacen.actividades if a.id_actividad == id_actividad),
            None,
        )
        if act is None:
            return ""
        sec = next((s for s in self._almacen.secciones if s.id_seccion == act.id_seccion), None)
        nombre_sec = sec.nombre if sec else "Sección asignada"
        return "\n".join(
            [
                f"*{NOMBRE_INSTITUCION}*",
                f"Actividad escolar - {nombre_sec}",
                f"Fecha: {act.fecha}",
                f"Tema: {act.titulo}",
                "----------------------------------------",
                act.descripcion,
                "----------------------------------------",
                "Por favor acompañar la preparación de la actividad.",
            ]
        )

    def construir_texto_whatsapp_aviso(self, id_aviso: int) -> str:
        av = next((a for a in self._almacen.avisos if a.id_aviso == id_aviso), None)
        if av is None:
            return ""
        return "\n".join(
            [
                f"*{NOMBRE_INSTITUCION}*",
                f"Aviso: {av.titulo}",
                f"Fecha: {av.fecha}",
                "----------------------------------------",
                av.texto_generado,
                "----------------------------------------",
                "Comunicado institucional.",
            ]
        )


class RepositorioIncidenciasMemoria(RepositorioIncidenciasBase):
    """Gestión de incidencias de infraestructura y su historial en memoria."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias

    def listar_incidencias(self) -> list[dict[str, object]]:
        ordenadas = sorted(
            self._almacen.incidencias,
            key=lambda i: (i.fecha, i.id_incidencia),
            reverse=True,
        )
        return [
            {
                "id_incidencia": inc.id_incidencia,
                "fecha": inc.fecha,
                "ubicacion": inc.ubicacion,
                "categoria": inc.categoria,
                "descripcion": inc.descripcion,
                "reportado_por": inc.reportado_por,
                "estado_seguimiento": inc.estado_seguimiento,
            }
            for inc in ordenadas
        ]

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

        nueva = Incidencia(
            id_incidencia=self._almacen.siguiente_id_incidencia(),
            id_usuario=usuario.id_usuario,
            reportado_por=usuario.nombre,
            descripcion=descripcion.strip(),
            ubicacion=ubicacion.strip(),
            categoria=categoria,
            fecha=fecha.strip(),
            estado_seguimiento=estado_seguimiento,
        )
        self._almacen.incidencias.append(nueva)
        self._almacen.historial_incidencias.append(
            CambioIncidencia(
                id_auditoria=self._almacen.siguiente_id_auditoria(),
                id_incidencia=nueva.id_incidencia,
                usuario_nombre=usuario.nombre,
                categoria=nueva.categoria,
                estado_anterior="-",
                estado_nuevo=nueva.estado_seguimiento,
                operacion="INSERT",
                fecha_cambio=datetime.now().strftime("%Y-%m-%d %H:%M"),
            )
        )
        return nueva, None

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

        for inc in self._almacen.incidencias:
            if inc.id_incidencia == id_incidencia:
                estado_previo = inc.estado_seguimiento
                inc.descripcion = descripcion.strip()
                inc.ubicacion = ubicacion.strip()
                inc.categoria = categoria
                inc.fecha = fecha.strip()
                inc.estado_seguimiento = estado_seguimiento

                self._almacen.historial_incidencias.append(
                    CambioIncidencia(
                        id_auditoria=self._almacen.siguiente_id_auditoria(),
                        id_incidencia=inc.id_incidencia,
                        usuario_nombre=usuario.nombre,
                        categoria=inc.categoria,
                        estado_anterior=estado_previo,
                        estado_nuevo=inc.estado_seguimiento,
                        operacion="UPDATE",
                        fecha_cambio=datetime.now().strftime("%Y-%m-%d %H:%M"),
                    )
                )
                return inc, None
        return None, "No se encontró la incidencia seleccionada."

    def listar_historial(self, id_incidencia: int | None = None) -> list[dict[str, object]]:
        cambios = [
            c
            for c in self._almacen.historial_incidencias
            if id_incidencia is None or c.id_incidencia == id_incidencia
        ]
        cambios.sort(key=lambda c: c.id_auditoria, reverse=True)
        return [
            {
                "id_auditoria": c.id_auditoria,
                "id_incidencia": c.id_incidencia,
                "fecha_cambio": c.fecha_cambio,
                "operacion": c.operacion,
                "categoria": c.categoria,
                "estado_anterior": c.estado_anterior,
                "estado_nuevo": c.estado_nuevo,
                "usuario": c.usuario_nombre,
            }
            for c in cambios
        ]


class RepositorioReportesMemoria(RepositorioReportesBase):
    """Consultas para vista previa de reportes combinando PostgreSQL y datos en memoria."""

    def __init__(
        self,
        almacen: AlmacenMemoria,
        repo_incidencias: RepositorioIncidenciasBase | None = None,
        repo_escolar: RepositorioEscolarBase | None = None,
    ) -> None:
        self._almacen = almacen
        self._repo_incidencias = repo_incidencias
        self._repo_escolar = repo_escolar

    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        secciones = list(self._almacen.secciones_de_usuario(usuario))
        if self._repo_escolar is None:
            return secciones
        nombres_vistos = {s.nombre for s in secciones}
        for fila in self._repo_escolar.listar_secciones(usuario):
            nombre = str(fila.get("nombre", ""))
            if nombre and nombre not in nombres_vistos:
                nombres_vistos.add(nombre)
                secciones.append(
                    Seccion(
                        id_seccion=int(fila.get("id_seccion", 0)),
                        nombre=nombre,
                        grado=str(fila.get("grado", "")),
                        turno=str(fila.get("turno", "")),
                        id_docente=int(fila.get("id_docente", 0)),
                    )
                )
        return secciones

    def consultar_reporte_asistencia(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        secciones_map = {
            s.id_seccion: s.nombre for s in self._almacen.secciones_de_usuario(usuario)
        }
        estudiantes_map = {e.id_estudiante: e for e in self._almacen.estudiantes}
        filas: list[dict[str, object]] = []

        for reg in self._almacen.asistencias:
            sec_nombre = secciones_map.get(reg.id_seccion)
            if sec_nombre is None:
                continue
            if nombre_seccion and sec_nombre != nombre_seccion:
                continue
            if fecha_desde and reg.fecha < fecha_desde:
                continue
            if fecha_hasta and reg.fecha > fecha_hasta:
                continue
            est = estudiantes_map.get(reg.id_estudiante)
            if est is None:
                continue
            filas.append(
                {
                    "fecha": reg.fecha,
                    "seccion": sec_nombre,
                    "documento": est.documento,
                    "estudiante": est.nombre,
                    "estado": reg.estado,
                    "observacion": reg.observacion or "-",
                }
            )
        filas.sort(key=lambda r: (str(r["fecha"]), str(r["seccion"])), reverse=True)
        return filas

    def consultar_reporte_incidencias(
        self,
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        filas: list[dict[str, object]] = []
        if self._repo_incidencias is not None:
            for inc in self._repo_incidencias.listar_incidencias():
                fecha = str(inc.get("fecha", ""))
                if fecha_desde and fecha < fecha_desde:
                    continue
                if fecha_hasta and fecha > fecha_hasta:
                    continue
                filas.append(
                    {
                        "fecha": fecha,
                        "ubicacion": str(inc.get("ubicacion", "")),
                        "categoria": str(inc.get("categoria", "")),
                        "descripcion": str(inc.get("descripcion", "")),
                        "reportado_por": str(inc.get("reportado_por", "")),
                        "estado": str(inc.get("estado_seguimiento", "")),
                    }
                )
        else:
            for inc in self._almacen.incidencias:
                if fecha_desde and inc.fecha < fecha_desde:
                    continue
                if fecha_hasta and inc.fecha > fecha_hasta:
                    continue
                filas.append(
                    {
                        "fecha": inc.fecha,
                        "ubicacion": inc.ubicacion,
                        "categoria": inc.categoria,
                        "descripcion": inc.descripcion,
                        "reportado_por": inc.reportado_por,
                        "estado": inc.estado_seguimiento,
                    }
                )
        filas.sort(key=lambda r: str(r["fecha"]), reverse=True)
        return filas

    def consultar_reporte_matricula(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
    ) -> list[dict[str, object]]:
        if self._repo_escolar is not None:
            filas: list[dict[str, object]] = []
            for sec in self._repo_escolar.listar_secciones(usuario):
                sec_nombre = str(sec.get("nombre", ""))
                if nombre_seccion and sec_nombre != nombre_seccion:
                    continue
                id_seccion = int(sec.get("id_seccion", 0))
                grado = str(sec.get("grado", ""))
                for mat in self._repo_escolar.listar_matricula_seccion(id_seccion):
                    filas.append(
                        {
                            "seccion": sec_nombre,
                            "grado": grado,
                            "documento": str(mat.get("documento", "")),
                            "estudiante": str(mat.get("nombre", "")),
                            "fecha_ingreso": str(mat.get("fecha_ingreso", "")),
                            "estado": str(mat.get("estado", "")),
                        }
                    )
            filas.sort(key=lambda r: (str(r["seccion"]), str(r["estudiante"])))
            return filas

        secciones_map = {
            s.id_seccion: s for s in self._almacen.secciones_de_usuario(usuario)
        }
        estudiantes_map = {e.id_estudiante: e for e in self._almacen.estudiantes}
        filas: list[dict[str, object]] = []
        for mat in self._almacen.matriculas:
            sec = secciones_map.get(mat.id_seccion)
            if sec is None:
                continue
            if nombre_seccion and sec.nombre != nombre_seccion:
                continue
            est = estudiantes_map.get(mat.id_estudiante)
            if est is None:
                continue
            filas.append(
                {
                    "seccion": sec.nombre,
                    "grado": sec.grado,
                    "documento": est.documento,
                    "estudiante": est.nombre,
                    "fecha_ingreso": mat.fecha_ingreso,
                    "estado": mat.estado,
                }
            )
        filas.sort(key=lambda r: (str(r["seccion"]), str(r["estudiante"])))
        return filas

    def registrar_respaldo_simulado(
        self,
        usuario: Usuario,
    ) -> tuple[dict[str, object] | None, str | None]:
        if not usuario.permisos.crear_respaldo:
            return None, "Solo el Coordinador puede crear respaldos."
        ahora = datetime.now()
        archivo = f"respaldo_simulado_graci_{ahora.strftime('%Y%m%d_%H%M%S')}.sql"
        registro = {
            "fecha_hora": ahora.strftime("%Y-%m-%d %H:%M:%S"),
            "archivo": archivo,
            "usuario": usuario.nombre,
            "tablas": 11,
            "estado": "Simulado",
        }
        self._almacen.respaldos_simulados.insert(0, registro)
        return registro, None

    def listar_respaldos_simulados(self) -> list[dict[str, object]]:
        return list(self._almacen.respaldos_simulados)
