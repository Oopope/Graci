"""Modelos de dominio, constantes institucionales y matriz de permisos."""

from dataclasses import dataclass

NOMBRE_INSTITUCION = "Colegio Luisa Cáceres de Arismendi"
UBICACION_INSTITUCION = "Paraguaná, estado Falcón, Venezuela"
NOMBRE_SISTEMA = "GRACI"

ROLES_SISTEMA: tuple[str, ...] = (
    "Coordinador",
    "Personal administrativo",
    "Docente",
)

ESTADOS_CUENTA: tuple[str, ...] = (
    "Activo",
    "Pendiente",
    "Suspendido",
)

# Categorías provisionales centralizadas para el módulo de incidencias y el clasificador.
CATEGORIAS_INCIDENCIA: tuple[str, ...] = (
    "Electricidad",
    "Agua y plomería",
    "Mobiliario",
    "Infraestructura física",
    "Otros",
)

ESTADOS_INCIDENCIA: tuple[str, ...] = (
    "Abierta",
    "En revisión",
    "Resuelta",
    "Cerrada",
)

ESTADOS_ASISTENCIA: tuple[str, ...] = (
    "Presente",
    "Ausente",
    "Retardo",
    "Justificado",
)

DIAS_SEMANA: tuple[str, ...] = (
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
)

ESTADOS_AVISO: tuple[str, ...] = (
    "Publicado",
    "Borrador",
)

CANALES_AVISO: tuple[str, ...] = (
    "WhatsApp (copia manual)",
    "Cartelera institucional",
)

# Grados configurables en un solo punto.
GRADOS_DISPONIBLES: tuple[str, ...] = (
    "1.º grado",
    "2.º grado",
    "3.º grado",
    "4.º grado",
    "5.º grado",
    "6.º grado",
)

TURNOS_DISPONIBLES: tuple[str, ...] = ("Mañana", "Tarde")

ESTADOS_MATRICULA: tuple[str, ...] = ("Activa", "Retirada")

MODULOS_ORDENADOS: tuple[tuple[str, str, str], ...] = (
    ("panel", "Panel", "fa5s.tachometer-alt"),
    ("usuarios", "Usuarios y permisos", "fa5s.users-cog"),
    ("datos_escolares", "Datos escolares", "fa5s.school"),
    ("asistencia", "Asistencia", "fa5s.clipboard-check"),
    ("comunicacion", "Comunicación", "fa5s.bullhorn"),
    ("incidencias", "Incidencias", "fa5s.tools"),
    ("reportes", "Reportes y respaldo", "fa5s.file-pdf"),
)


@dataclass(frozen=True)
class PermisosRol:
    """Define los módulos visibles y capacidades operativas según el rol."""

    modulos_visibles: tuple[str, ...]
    gestionar_usuarios: bool
    editar_datos_escolares: bool
    solo_sus_secciones: bool
    crear_respaldo: bool
    descripcion_reportes: str


PERMISOS_POR_ROL: dict[str, PermisosRol] = {
    "Coordinador": PermisosRol(
        modulos_visibles=(
            "panel",
            "usuarios",
            "datos_escolares",
            "asistencia",
            "comunicacion",
            "incidencias",
            "reportes",
        ),
        gestionar_usuarios=True,
        editar_datos_escolares=True,
        solo_sus_secciones=False,
        crear_respaldo=True,
        descripcion_reportes="Acceso total a reportes PDF y creación de respaldos.",
    ),
    "Personal administrativo": PermisosRol(
        modulos_visibles=(
            "panel",
            "datos_escolares",
            "asistencia",
            "comunicacion",
            "incidencias",
            "reportes",
        ),
        gestionar_usuarios=False,
        editar_datos_escolares=True,
        solo_sus_secciones=False,
        crear_respaldo=False,
        descripcion_reportes="Genera reportes institucionales; sin creación de respaldos.",
    ),
    "Docente": PermisosRol(
        modulos_visibles=(
            "panel",
            "datos_escolares",
            "asistencia",
            "comunicacion",
            "incidencias",
            "reportes",
        ),
        gestionar_usuarios=False,
        editar_datos_escolares=False,
        solo_sus_secciones=True,
        crear_respaldo=False,
        descripcion_reportes="Exporta la asistencia de sus secciones asignadas; sin respaldos.",
    ),
}


PERMISOS_SIN_ACCESO = PermisosRol(
    modulos_visibles=(),
    gestionar_usuarios=False,
    editar_datos_escolares=False,
    solo_sus_secciones=True,
    crear_respaldo=False,
    descripcion_reportes="Cuenta sin rol asignado.",
)


@dataclass
class Usuario:
    """Cuenta de usuario autorizada dentro del sistema."""

    id_usuario: int
    cedula: str
    nombre: str
    correo: str
    rol: str
    activo: bool = True
    especialidad: str = ""
    estado_cuenta: str = "Activo"
    requiere_cambio_clave: bool = False

    @property
    def permisos(self) -> PermisosRol:
        """Devuelve la configuración de permisos asociada al rol del usuario."""
        return PERMISOS_POR_ROL.get(self.rol, PERMISOS_SIN_ACCESO)

    @property
    def iniciales(self) -> str:
        """Obtiene hasta dos iniciales del nombre para avatares sin foto."""
        partes = [p for p in self.nombre.strip().split() if p]
        if not partes:
            return "GR"
        if len(partes) == 1:
            return partes[0][:2].upper()
        return f"{partes[0][0]}{partes[-1][0]}".upper()


@dataclass
class Estudiante:
    """Registro escolar de un estudiante ficticio."""

    id_estudiante: int
    nombre: str
    documento: str
    fecha_nacimiento: str
    activo: bool = True


@dataclass
class Docente:
    """Perfil docente vinculado a un usuario del sistema."""

    id_docente: int
    id_usuario: int
    nombre: str
    cedula: str
    correo: str
    especialidad: str
    activo: bool = True


@dataclass
class Seccion:
    """Sección escolar dirigida por un docente."""

    id_seccion: int
    nombre: str
    grado: str
    turno: str
    id_docente: int


@dataclass
class Matricula:
    """Inscripción de un estudiante en una sección."""

    id_estudiante: int
    id_seccion: int
    fecha_ingreso: str
    estado: str = "Activa"


@dataclass
class Incidencia:
    """Reporte de falla de infraestructura."""

    id_incidencia: int
    id_usuario: int
    reportado_por: str
    descripcion: str
    ubicacion: str
    categoria: str
    fecha: str
    estado_seguimiento: str


@dataclass
class CambioIncidencia:
    """Registro de auditoría de cambios sobre una incidencia."""

    id_auditoria: int
    id_incidencia: int
    usuario_nombre: str
    categoria: str
    estado_anterior: str
    estado_nuevo: str
    operacion: str
    fecha_cambio: str


@dataclass
class RegistroAsistencia:
    """Registro diario de asistencia de un estudiante en una sección."""

    id_asistencia: int
    id_estudiante: int
    id_seccion: int
    fecha: str
    estado: str
    observacion: str = ""


@dataclass
class HorarioClase:
    """Bloque de horario académico asociado a una sección."""

    id_horario: int
    id_seccion: int
    dia_semana: str
    hora_inicio: str
    hora_fin: str
    asignatura: str


@dataclass
class ActividadEscolar:
    """Actividad académica asignada a una sección."""

    id_actividad: int
    id_seccion: int
    id_usuario: int
    titulo: str
    descripcion: str
    fecha: str


@dataclass
class AvisoInstitucional:
    """Aviso institucional listo para revisión o copia manual a WhatsApp."""

    id_aviso: int
    id_usuario: int
    titulo: str
    texto_generado: str
    canal: str
    estado_compartir: str
    fecha: str


@dataclass(frozen=True)
class AsistenciaDiaSemana:
    """Totales diarios para el gráfico semanal del Panel."""

    dia: str
    presentes: int
    ausentes: int


@dataclass(frozen=True)
class ResumenPanel:
    """Indicadores principales mostrados en el Panel."""

    asistencia_hoy_porcentaje: int
    presentes_hoy: int
    total_estudiantes_activos: int
    ausentes_hoy: int
    incidencias_pendientes: int
    avisos_publicados: int
    serie_semanal: tuple[AsistenciaDiaSemana, ...]
    serie_15d: tuple[AsistenciaDiaSemana, ...] = ()
    serie_mes: tuple[AsistenciaDiaSemana, ...] = ()
