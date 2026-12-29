"""Datos ficticios iniciales en memoria para el Colegio Luisa Cáceres de Arismendi."""

from datetime import date, timedelta

import bcrypt

from datos.modelos import (
    ActividadEscolar,
    AsistenciaDiaSemana,
    AvisoInstitucional,
    CambioIncidencia,
    Docente,
    Estudiante,
    HorarioClase,
    Incidencia,
    Matricula,
    RegistroAsistencia,
    Seccion,
    Usuario,
)


def hashear_clave(texto: str) -> bytes:
    """Genera un hash bcrypt seguro para almacenamiento en memoria o BD."""
    return bcrypt.hashpw(texto.encode("utf-8"), bcrypt.gensalt(rounds=8))


def verificar_clave(texto: str, hash_guardado: bytes) -> bool:
    """Compara una contraseña o código contra su hash bcrypt."""
    try:
        return bcrypt.checkpw(texto.encode("utf-8"), hash_guardado)
    except ValueError:
        return False


def crear_usuarios_iniciales() -> list[tuple[Usuario, bytes]]:
    """Retorna usuarios ficticios iniciales junto con su hash bcrypt (sin texto plano)."""
    semillas = [
        (
            Usuario(
                id_usuario=1,
                cedula="V-14258963",
                nombre="Carmen Mendoza",
                correo="coordinador@luisacaceres.edu.ve",
                rol="Coordinador",
                activo=True,
                especialidad="Coordinación Académica",
                estado_cuenta="Activo",
            ),
            "DemoCoord2026!",
        ),
        (
            Usuario(
                id_usuario=2,
                cedula="V-18456321",
                nombre="Luisana Rodríguez",
                correo="administracion@luisacaceres.edu.ve",
                rol="Personal administrativo",
                activo=True,
                especialidad="Secretaría y Control Escolar",
                estado_cuenta="Activo",
            ),
            "DemoAdmin2026!",
        ),
        (
            Usuario(
                id_usuario=3,
                cedula="V-21369852",
                nombre="Carlos Ramírez",
                correo="docente@luisacaceres.edu.ve",
                rol="Docente",
                activo=True,
                especialidad="Educación Primaria - 5.º grado",
                estado_cuenta="Activo",
            ),
            "DemoDocente2026!",
        ),
        (
            Usuario(
                id_usuario=4,
                cedula="V-19741258",
                nombre="Rafael Acosta",
                correo="suspendido@luisacaceres.edu.ve",
                rol="Docente",
                activo=False,
                especialidad="Educación Primaria - 3.º grado",
                estado_cuenta="Suspendido",
            ),
            "DemoSusp2026!",
        ),
        (
            Usuario(
                id_usuario=5,
                cedula="V-20554321",
                nombre="Laura Martínez",
                correo="laura.martinez@luisacaceres.edu.ve",
                rol="Docente",
                activo=True,
                especialidad="Lenguaje y Comunicación - 4.º y 6.º grado",
                estado_cuenta="Activo",
            ),
            "DemoDocente2026!",
        ),
        (
            Usuario(
                id_usuario=6,
                cedula="V-17654320",
                nombre="José Gregorio Navarro",
                correo="jose.navarro@luisacaceres.edu.ve",
                rol="Docente",
                activo=True,
                especialidad="Educación Primaria - 1.º y 2.º grado",
                estado_cuenta="Activo",
            ),
            "DemoDocente2026!",
        ),
        (
            Usuario(
                id_usuario=7,
                cedula="V-23891450",
                nombre="Valeria Chirinos",
                correo="valeria.chirinos@luisacaceres.edu.ve",
                rol="Sin asignar",
                activo=False,
                especialidad="Docente de 2.º grado (solicitud)",
                estado_cuenta="Pendiente",
            ),
            "DemoPend2026!",
        ),
    ]
    return [(usr, hashear_clave(clave_demo)) for usr, clave_demo in semillas]


def crear_docentes_iniciales(usuarios: list[Usuario]) -> list[Docente]:
    """Genera registros de docente vinculados a usuarios con rol Docente."""
    docentes: list[Docente] = []
    indice = 1
    for usr in usuarios:
        if usr.rol == "Docente":
            docentes.append(
                Docente(
                    id_docente=indice,
                    id_usuario=usr.id_usuario,
                    nombre=usr.nombre,
                    cedula=usr.cedula,
                    correo=usr.correo,
                    especialidad=usr.especialidad or "Educación Primaria",
                    activo=usr.activo,
                )
            )
            indice += 1
    return docentes


def crear_estudiantes_iniciales() -> list[Estudiante]:
    """Retorna estudiantes ficticios de 1.º a 6.º grado."""
    return [
        Estudiante(1, "Valentina Colina", "CE-11928374651", "2019-04-12", True),
        Estudiante(2, "Sebastián Primera", "CE-11928374652", "2019-08-25", True),
        Estudiante(3, "Camila Lugo", "CE-11827364510", "2018-02-19", True),
        Estudiante(4, "Diego Chirinos", "CE-11827364511", "2018-11-03", True),
        Estudiante(5, "Sofía Guanipa", "CE-11726354409", "2017-06-14", True),
        Estudiante(6, "Mateo Sánchez", "CE-11726354410", "2017-09-29", True),
        Estudiante(7, "Isabella Perozo", "CE-11625344301", "2016-01-21", True),
        Estudiante(8, "Samuel Bracho", "CE-11625344302", "2016-07-08", True),
        Estudiante(9, "Lucía Hernández", "V-33104521", "2015-03-15", True),
        Estudiante(10, "Gabriel Morales", "V-33104522", "2015-05-27", True),
        Estudiante(11, "Victoria Petit", "V-33104523", "2015-10-11", True),
        Estudiante(12, "Andrés Molina", "V-33104524", "2015-12-04", True),
        Estudiante(13, "Mariana Rojas", "V-32450118", "2014-03-18", True),
        Estudiante(14, "Tomás Quintero", "V-32450119", "2014-09-09", True),
        Estudiante(15, "Daniela Díaz", "V-32450120", "2014-07-22", False),
    ]


def crear_secciones_iniciales() -> list[Seccion]:
    """Retorna secciones ficticias cubriendo de 1.º a 6.º grado."""
    return [
        Seccion(1, "Sección 1-A", "1.º grado", "Mañana", 3),
        Seccion(2, "Sección 2-A", "2.º grado", "Mañana", 3),
        Seccion(3, "Sección 3-A", "3.º grado", "Mañana", 2),
        Seccion(4, "Sección 4-A", "4.º grado", "Tarde", 2),
        Seccion(5, "Sección 5-A", "5.º grado", "Mañana", 1),
        Seccion(6, "Sección 5-B", "5.º grado", "Tarde", 1),
        Seccion(7, "Sección 6-A", "6.º grado", "Mañana", 2),
    ]


def crear_matriculas_iniciales() -> list[Matricula]:
    """Inscribe a los estudiantes ficticios en sus secciones."""
    return [
        Matricula(1, 1, "2026-09-16", "Activa"),
        Matricula(2, 1, "2026-09-16", "Activa"),
        Matricula(3, 2, "2026-09-16", "Activa"),
        Matricula(4, 2, "2026-09-16", "Activa"),
        Matricula(5, 3, "2026-09-16", "Activa"),
        Matricula(6, 3, "2026-09-16", "Activa"),
        Matricula(7, 4, "2026-09-16", "Activa"),
        Matricula(8, 4, "2026-09-16", "Activa"),
        Matricula(9, 5, "2026-09-16", "Activa"),
        Matricula(10, 5, "2026-09-16", "Activa"),
        Matricula(11, 6, "2026-09-16", "Activa"),
        Matricula(12, 6, "2026-09-16", "Activa"),
        Matricula(13, 7, "2026-09-16", "Activa"),
        Matricula(14, 7, "2026-09-16", "Activa"),
        Matricula(15, 7, "2026-09-16", "Retirada"),
    ]


def crear_incidencias_iniciales() -> list[Incidencia]:
    """Incidencias de infraestructura ficticias para el Panel y módulos futuros."""
    return [
        Incidencia(
            id_incidencia=1,
            id_usuario=3,
            reportado_por="Carlos Ramírez",
            descripcion="Dos lámparas del techo parpadean y no alumbran bien.",
            ubicacion="Aula 5-A (Pabellón Norte)",
            categoria="Electricidad",
            fecha="2026-12-27",
            estado_seguimiento="Abierta",
        ),
        Incidencia(
            id_incidencia=2,
            id_usuario=5,
            reportado_por="Laura Martínez",
            descripcion="Fuga continua en la llave del lavamanos derecho.",
            ubicacion="Baños de Primaria - Planta Baja",
            categoria="Agua y plomería",
            fecha="2026-12-26",
            estado_seguimiento="En revisión",
        ),
        Incidencia(
            id_incidencia=3,
            id_usuario=2,
            reportado_por="Luisana Rodríguez",
            descripcion="Tres pupitres tienen la paleta suelta y tornillos faltantes.",
            ubicacion="Aula 3-A",
            categoria="Mobiliario",
            fecha="2026-12-24",
            estado_seguimiento="Abierta",
        ),
        Incidencia(
            id_incidencia=4,
            id_usuario=1,
            reportado_por="Carmen Mendoza",
            descripcion="Filtración leve en el borde de la ventana tras la lluvia.",
            ubicacion="Biblioteca / Sala de Lectura",
            categoria="Infraestructura física",
            fecha="2026-12-22",
            estado_seguimiento="Resuelta",
        ),
        Incidencia(
            id_incidencia=5,
            id_usuario=6,
            reportado_por="José Gregorio Navarro",
            descripcion="Cerradura de la puerta principal del aula se atasca al abrir.",
            ubicacion="Aula 1-A",
            categoria="Infraestructura física",
            fecha="2026-12-20",
            estado_seguimiento="Cerrada",
        ),
    ]


def crear_serie_semanal_inicial() -> tuple[AsistenciaDiaSemana, ...]:
    """Asistencia semanal ficticia (lunes a viernes) para el gráfico del Panel."""
    return (
        AsistenciaDiaSemana("Lun", 13, 1),
        AsistenciaDiaSemana("Mar", 12, 2),
        AsistenciaDiaSemana("Mié", 14, 0),
        AsistenciaDiaSemana("Jue", 11, 3),
        AsistenciaDiaSemana("Vie", 12, 2),
    )


def crear_asistencias_iniciales(matriculas: list[Matricula]) -> list[RegistroAsistencia]:
    """Genera registros de asistencia ficticios para hoy y ayer."""
    hoy = date.today().isoformat()
    ayer = (date.today() - timedelta(days=1)).isoformat()
    registros: list[RegistroAsistencia] = []
    siguiente_id = 1

    for mat in matriculas:
        if mat.estado != "Activa":
            continue
        # Registro de ayer
        estado_ayer = "Ausente" if mat.id_estudiante in (4, 11) else "Presente"
        obs_ayer = "Reposo médico informado por representante" if estado_ayer == "Ausente" else ""
        registros.append(
            RegistroAsistencia(
                id_asistencia=siguiente_id,
                id_estudiante=mat.id_estudiante,
                id_seccion=mat.id_seccion,
                fecha=ayer,
                estado=estado_ayer,
                observacion=obs_ayer,
            )
        )
        siguiente_id += 1

        # Registro de hoy
        if mat.id_estudiante == 10:
            estado_hoy = "Ausente"
            obs_hoy = "Sin notificación previa"
        elif mat.id_estudiante == 12:
            estado_hoy = "Retardo"
            obs_hoy = "Llegó 15 minutos después de la entrada"
        elif mat.id_estudiante == 6:
            estado_hoy = "Justificado"
            obs_hoy = "Constancia de consulta odontológica"
        else:
            estado_hoy = "Presente"
            obs_hoy = ""

        registros.append(
            RegistroAsistencia(
                id_asistencia=siguiente_id,
                id_estudiante=mat.id_estudiante,
                id_seccion=mat.id_seccion,
                fecha=hoy,
                estado=estado_hoy,
                observacion=obs_hoy,
            )
        )
        siguiente_id += 1

    return registros


def crear_horarios_iniciales() -> list[HorarioClase]:
    """Horarios ficticios de ejemplo por sección."""
    return [
        HorarioClase(1, 1, "Lunes", "07:30", "09:00", "Lengua y Comunicación"),
        HorarioClase(2, 2, "Martes", "07:30", "09:00", "Matemática"),
        HorarioClase(3, 3, "Miércoles", "09:15", "10:45", "Ciencias Naturales"),
        HorarioClase(4, 4, "Jueves", "13:30", "15:00", "Ciencias Sociales"),
        HorarioClase(5, 5, "Lunes", "07:30", "09:00", "Matemática"),
        HorarioClase(6, 5, "Miércoles", "09:15", "10:45", "Lengua y Literatura"),
        HorarioClase(7, 6, "Martes", "13:30", "15:00", "Proyecto de Lectura"),
        HorarioClase(8, 7, "Viernes", "07:30", "09:00", "Educación Ciudadana"),
    ]


def crear_actividades_iniciales() -> list[ActividadEscolar]:
    """Actividades académicas ficticias de ejemplo."""
    hoy = date.today().isoformat()
    en_dos_dias = (date.today() + timedelta(days=2)).isoformat()
    en_cuatro_dias = (date.today() + timedelta(days=4)).isoformat()
    return [
        ActividadEscolar(
            id_actividad=1,
            id_seccion=5,
            id_usuario=3,
            titulo="Taller práctico de fracciones",
            descripcion="Resolver en el cuaderno los 6 ejercicios de fracciones equivalentes.",
            fecha=en_dos_dias,
        ),
        ActividadEscolar(
            id_actividad=2,
            id_seccion=6,
            id_usuario=3,
            titulo="Lectura comprensiva guiada",
            descripcion="Traer el libro de lectura asignado para la actividad grupal en el aula.",
            fecha=en_cuatro_dias,
        ),
        ActividadEscolar(
            id_actividad=3,
            id_seccion=1,
            id_usuario=6,
            titulo="Recorte y reconocimiento de sílabas",
            descripcion="Traer revistas o periódicos usados y tijera punta roma.",
            fecha=hoy,
        ),
        ActividadEscolar(
            id_actividad=4,
            id_seccion=7,
            id_usuario=5,
            titulo="Exposición sobre geografía de Falcón",
            descripcion="Preparar lámina breve en equipos de tres estudiantes.",
            fecha=en_cuatro_dias,
        ),
    ]


def crear_avisos_iniciales() -> list[AvisoInstitucional]:
    """Avisos institucionales ficticios para difusión manual por WhatsApp."""
    hoy = date.today().isoformat()
    ayer = (date.today() - timedelta(days=1)).isoformat()
    return [
        AvisoInstitucional(
            id_aviso=1,
            id_usuario=1,
            titulo="Jornada de mantenimiento preventivo",
            texto_generado=(
                "Se informa a los representantes que el viernes se realizará revisión "
                "eléctrica en el pabellón norte al finalizar el turno de la tarde."
            ),
            canal="WhatsApp (copia manual)",
            estado_compartir="Publicado",
            fecha=hoy,
        ),
        AvisoInstitucional(
            id_aviso=2,
            id_usuario=3,
            titulo="Entrega de cuadernos de Matemática",
            texto_generado=(
                "Estimados representantes de 5.º grado, recordar enviar mañana el "
                "cuaderno de Matemática firmado para la revisión semanal."
            ),
            canal="WhatsApp (copia manual)",
            estado_compartir="Publicado",
            fecha=hoy,
        ),
        AvisoInstitucional(
            id_aviso=3,
            id_usuario=2,
            titulo="Actualización de datos de contacto",
            texto_generado=(
                "Se recuerda pasar por secretaría para confirmar números telefónicos "
                "de emergencia en caso de cambios recientes."
            ),
            canal="Cartelera institucional",
            estado_compartir="Borrador",
            fecha=ayer,
        ),
    ]


def crear_historial_incidencias_inicial(
    incidencias: list[Incidencia],
) -> list[CambioIncidencia]:
    """Genera registros iniciales de auditoría simulando el trigger de PostgreSQL."""
    historial: list[CambioIncidencia] = []
    siguiente_id = 1
    for inc in incidencias:
        historial.append(
            CambioIncidencia(
                id_auditoria=siguiente_id,
                id_incidencia=inc.id_incidencia,
                usuario_nombre=inc.reportado_por,
                categoria=inc.categoria,
                estado_anterior="-",
                estado_nuevo="Abierta",
                operacion="INSERT",
                fecha_cambio=f"{inc.fecha} 08:15",
            )
        )
        siguiente_id += 1
        if inc.estado_seguimiento != "Abierta":
            historial.append(
                CambioIncidencia(
                    id_auditoria=siguiente_id,
                    id_incidencia=inc.id_incidencia,
                    usuario_nombre="Carmen Mendoza",
                    categoria=inc.categoria,
                    estado_anterior="Abierta",
                    estado_nuevo=inc.estado_seguimiento,
                    operacion="UPDATE",
                    fecha_cambio=f"{inc.fecha} 14:30",
                )
            )
            siguiente_id += 1
    return historial
