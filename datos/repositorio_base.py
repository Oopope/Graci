"""Contratos base para desacoplar las vistas de la fuente de datos."""

from abc import ABC, abstractmethod

from datos.modelos import (
    ActividadEscolar,
    AvisoInstitucional,
    Docente,
    Estudiante,
    HorarioClase,
    Incidencia,
    ResumenPanel,
    Seccion,
    Usuario,
)


class RepositorioAutenticacionBase(ABC):
    """Contrato para autenticar, registrar y recuperar cuentas del sistema."""

    @abstractmethod
    def autenticar(self, correo: str, clave: str) -> tuple[Usuario | None, str | None]:
        """Valida credenciales y retorna (usuario, mensaje_error)."""

    @abstractmethod
    def listar_cuentas_prueba(self) -> list[Usuario]:
        """Devuelve usuarios ficticios de demostración sin exponer contraseñas."""

    @abstractmethod
    def hay_usuarios(self) -> tuple[bool, str | None]:
        """Indica si existe al menos un usuario registrado y posible error de conexión."""

    @abstractmethod
    def crear_primer_coordinador(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None, str | None]:
        """Crea el primer Coordinador cuando no hay usuarios y retorna su código único."""

    @abstractmethod
    def registrar_solicitud(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        especialidad: str,
        clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None]:
        """Crea una solicitud de registro en estado Pendiente sin acceso."""

    @abstractmethod
    def cambiar_clave_obligatoria(
        self,
        id_usuario: int,
        nueva_clave: str,
        confirmar_clave: str,
    ) -> tuple[bool, str | None]:
        """Sustituye la clave temporal por una nueva contraseña definitiva."""

    @abstractmethod
    def recuperar_coordinador_con_codigo(
        self,
        correo: str,
        codigo: str,
        nueva_clave: str,
        confirmar_clave: str,
    ) -> tuple[Usuario | None, str | None]:
        """Valida código único de Coordinador, lo invalida y actualiza la contraseña."""


class RepositorioPanelBase(ABC):
    """Contrato de consulta para métricas e incidencias recientes del Panel."""

    @abstractmethod
    def obtener_resumen(self, usuario: Usuario) -> ResumenPanel:
        """Retorna las métricas del panel principal."""

    @abstractmethod
    def listar_incidencias_recientes(self, limite: int = 8) -> list[Incidencia]:
        """Retorna las incidencias más recientes ordenadas por fecha."""


class RepositorioUsuariosBase(ABC):
    """Contrato CRUD en memoria para administración de usuarios."""

    @abstractmethod
    def listar_usuarios(self) -> list[Usuario]:
        """Lista todos los usuarios del sistema."""

    @abstractmethod
    def crear_usuario(
        self,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
        clave_ficticia: str,
    ) -> tuple[Usuario | None, str | None]:
        """Crea un nuevo usuario validando cédula y correo único."""

    @abstractmethod
    def editar_usuario(
        self,
        id_usuario: int,
        cedula: str,
        nombre: str,
        correo: str,
        rol: str,
        especialidad: str,
    ) -> tuple[Usuario | None, str | None]:
        """Actualiza los datos de un usuario existente."""

    @abstractmethod
    def cambiar_estado_usuario(
        self,
        id_usuario: int,
        id_usuario_actual: int,
    ) -> tuple[Usuario | None, str | None]:
        """Alterna entre Activo y Suspendido, impidiendo suspender la sesión actual."""

    @abstractmethod
    def aprobar_solicitud(
        self,
        id_usuario: int,
        rol_asignado: str,
    ) -> tuple[Usuario | None, str | None]:
        """Aprueba una cuenta Pendiente asignándole rol y activándola."""

    @abstractmethod
    def rechazar_solicitud(self, id_usuario: int) -> tuple[bool, str | None]:
        """Elimina una solicitud Pendiente rechazada por el Coordinador."""

    @abstractmethod
    def generar_clave_temporal(
        self,
        id_usuario: int,
    ) -> tuple[str | None, str | None]:
        """Genera una contraseña temporal única y guarda solo su hash bcrypt."""

    @abstractmethod
    def generar_codigo_recuperacion_coordinador(
        self,
        id_coordinador: int,
    ) -> tuple[str | None, str | None]:
        """Genera un código único de recuperación offline para el Coordinador."""

    @abstractmethod
    def tiene_codigo_recuperacion_activo(self) -> bool:
        """Indica si existe un código de recuperación sin usar para el Coordinador."""


class RepositorioEscolarBase(ABC):
    """Contrato para gestionar estudiantes, docentes, secciones y matrícula."""

    @abstractmethod
    def listar_estudiantes(self, usuario: Usuario) -> list[dict[str, object]]:
        """Lista estudiantes visibles según el alcance del rol."""

    @abstractmethod
    def crear_estudiante(
        self,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool = True,
    ) -> tuple[Estudiante | None, str | None]:
        """Registra un nuevo estudiante."""

    @abstractmethod
    def editar_estudiante(
        self,
        id_estudiante: int,
        nombre: str,
        documento: str,
        fecha_nacimiento: str,
        activo: bool,
    ) -> tuple[Estudiante | None, str | None]:
        """Actualiza un estudiante existente."""

    @abstractmethod
    def listar_docentes(self, usuario: Usuario) -> list[dict[str, object]]:
        """Lista docentes registrados."""

    @abstractmethod
    def crear_docente(
        self,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
    ) -> tuple[Docente | None, str | None]:
        """Registra un nuevo docente ficticio."""

    @abstractmethod
    def editar_docente(
        self,
        id_docente: int,
        nombre: str,
        cedula: str,
        correo: str,
        especialidad: str,
        activo: bool,
    ) -> tuple[Docente | None, str | None]:
        """Actualiza los datos de un docente."""

    @abstractmethod
    def listar_secciones(self, usuario: Usuario) -> list[dict[str, object]]:
        """Lista secciones visibles según el rol del usuario."""

    @abstractmethod
    def crear_seccion(
        self,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        """Crea una nueva sección escolar."""

    @abstractmethod
    def editar_seccion(
        self,
        id_seccion: int,
        nombre: str,
        grado: str,
        turno: str,
        id_docente: int,
    ) -> tuple[Seccion | None, str | None]:
        """Modifica una sección escolar existente."""

    @abstractmethod
    def listar_matricula_seccion(self, id_seccion: int) -> list[dict[str, object]]:
        """Lista los estudiantes matriculados en una sección."""

    @abstractmethod
    def listar_estudiantes_disponibles_seccion(self, id_seccion: int) -> list[Estudiante]:
        """Lista estudiantes activos aún no matriculados activamente en la sección."""

    @abstractmethod
    def matricular_estudiante(
        self,
        id_estudiante: int,
        id_seccion: int,
        fecha_ingreso: str,
    ) -> tuple[bool, str | None]:
        """Inscribe o reactiva la matrícula de un estudiante en una sección."""

    @abstractmethod
    def retirar_matricula(self, id_estudiante: int, id_seccion: int) -> tuple[bool, str | None]:
        """Marca como Retirada la matrícula de un estudiante en la sección."""


class RepositorioAsistenciaBase(ABC):
    """Contrato para registro diario e historial de asistencia."""

    @abstractmethod
    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        """Lista las secciones disponibles según el rol del usuario."""

    @abstractmethod
    def cargar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
    ) -> list[dict[str, object]]:
        """Retorna la lista de estudiantes de la sección con su estado para la fecha."""

    @abstractmethod
    def guardar_planilla_fecha(
        self,
        id_seccion: int,
        fecha: str,
        registros: list[dict[str, object]],
    ) -> tuple[int, str | None]:
        """Guarda o actualiza los registros de asistencia para la sección y fecha."""

    @abstractmethod
    def listar_historial(self, usuario: Usuario) -> list[dict[str, object]]:
        """Retorna el historial completo filtrado según el rol del usuario."""


class RepositorioComunicacionBase(ABC):
    """Contrato para horarios, actividades, avisos y texto WhatsApp."""

    @abstractmethod
    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        """Retorna secciones permitidas según el rol."""

    @abstractmethod
    def listar_horarios(self, usuario: Usuario) -> list[dict[str, object]]:
        """Lista los bloques de horario visibles para el usuario."""

    @abstractmethod
    def crear_horario(
        self,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        """Crea un bloque de horario validando rango de horas."""

    @abstractmethod
    def editar_horario(
        self,
        id_horario: int,
        id_seccion: int,
        dia_semana: str,
        hora_inicio: str,
        hora_fin: str,
        asignatura: str,
    ) -> tuple[HorarioClase | None, str | None]:
        """Actualiza un bloque de horario existente."""

    @abstractmethod
    def listar_actividades(self, usuario: Usuario) -> list[dict[str, object]]:
        """Lista las actividades escolares visibles para el usuario."""

    @abstractmethod
    def crear_actividad(
        self,
        id_seccion: int,
        id_usuario: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        """Crea una actividad escolar."""

    @abstractmethod
    def editar_actividad(
        self,
        id_actividad: int,
        id_seccion: int,
        titulo: str,
        descripcion: str,
        fecha: str,
    ) -> tuple[ActividadEscolar | None, str | None]:
        """Edita una actividad escolar existente."""

    @abstractmethod
    def listar_avisos(self) -> list[dict[str, object]]:
        """Lista todos los avisos institucionales."""

    @abstractmethod
    def crear_aviso(
        self,
        id_usuario: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        """Crea un aviso institucional."""

    @abstractmethod
    def editar_aviso(
        self,
        id_aviso: int,
        titulo: str,
        texto_generado: str,
        canal: str,
        estado_compartir: str,
    ) -> tuple[AvisoInstitucional | None, str | None]:
        """Actualiza un aviso institucional."""

    @abstractmethod
    def construir_texto_whatsapp_horario(self, id_seccion: int) -> str:
        """Genera un texto plano formateado con el horario de la sección."""

    @abstractmethod
    def construir_texto_whatsapp_actividad(self, id_actividad: int) -> str:
        """Genera un texto plano formateado para compartir una actividad."""

    @abstractmethod
    def construir_texto_whatsapp_aviso(self, id_aviso: int) -> str:
        """Genera un texto plano formateado para compartir un aviso."""


class RepositorioIncidenciasBase(ABC):
    """Contrato para registrar, actualizar y auditar incidencias."""

    @abstractmethod
    def listar_incidencias(self) -> list[dict[str, object]]:
        """Retorna todas las incidencias ordenadas de más reciente a más antigua."""

    @abstractmethod
    def crear_incidencia(
        self,
        usuario: Usuario,
        descripcion: str,
        ubicacion: str,
        categoria: str,
        fecha: str,
        estado_seguimiento: str,
    ) -> tuple[Incidencia | None, str | None]:
        """Registra una nueva incidencia y su evento de auditoría."""

    @abstractmethod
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
        """Actualiza una incidencia existente y registra el cambio en historial."""

    @abstractmethod
    def listar_historial(self, id_incidencia: int | None = None) -> list[dict[str, object]]:
        """Lista el historial de cambios completo o filtrado por incidencia."""


class RepositorioReportesBase(ABC):
    """Contrato para vista previa de reportes y respaldo simulado en Fase 1."""

    @abstractmethod
    def listar_secciones_disponibles(self, usuario: Usuario) -> list[Seccion]:
        """Retorna las secciones accesibles según el rol."""

    @abstractmethod
    def consultar_reporte_asistencia(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        """Prepara filas de asistencia filtradas para vista previa."""

    @abstractmethod
    def consultar_reporte_incidencias(
        self,
        fecha_desde: str = "",
        fecha_hasta: str = "",
    ) -> list[dict[str, object]]:
        """Prepara filas de incidencias filtradas para vista previa."""

    @abstractmethod
    def consultar_reporte_matricula(
        self,
        usuario: Usuario,
        nombre_seccion: str = "",
    ) -> list[dict[str, object]]:
        """Prepara filas de matrícula escolar filtradas para vista previa."""

    @abstractmethod
    def registrar_respaldo_simulado(self, usuario: Usuario) -> tuple[dict[str, object] | None, str | None]:
        """Registra un respaldo simulado en memoria (solo Coordinador)."""

    @abstractmethod
    def listar_respaldos_simulados(self) -> list[dict[str, object]]:
        """Lista los respaldos simulados ejecutados en la sesión."""
