<!-- markdownlint-disable MD060 -->

# Diccionario de datos

## Propósito

Este documento describe las entidades, columnas y relaciones de la base de datos administrada por el proyecto. Se basa en el esquema original y en los datos de prueba cargados por `consultas_BD.sql`.

## Convenciones

- **PK:** clave primaria.
- **FK:** clave foránea.
- **NN:** columna obligatoria.
- **UNIQUE:** no permite valores repetidos.
- **IDENTITY:** identificador generado automáticamente por PostgreSQL.

## Tabla `rol`

Guarda los perfiles que pueden tener los usuarios.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_rol` | `INTEGER` | PK, IDENTITY | Identificador único del rol. |
| `nombre` | `VARCHAR(50)` | NN, UNIQUE | Nombre del rol. |
| `descripcion` | `VARCHAR(200)` | Opcional | Explicación de las responsabilidades del rol. |

## Tabla `usuario`

Contiene las cuentas utilizadas por administradores, docentes y acudientes.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_usuario` | `INTEGER` | PK, IDENTITY | Identificador único del usuario. |
| `id_rol` | `INTEGER` | FK, NN | Rol asignado al usuario. |
| `nombre` | `VARCHAR(100)` | NN | Nombre completo del usuario. |
| `correo` | `VARCHAR(150)` | NN, UNIQUE | Correo utilizado como identificador de acceso. |
| `contrasena_hash` | `VARCHAR(255)` | NN | Hash de la contraseña. En los datos de prueba contiene valores demostrativos. |
| `activo` | `BOOLEAN` | NN | Indica si la cuenta está habilitada. |

## Tabla `estudiante`

Contiene la información básica de los estudiantes.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_estudiante` | `INTEGER` | PK, IDENTITY | Identificador único del estudiante. |
| `nombre` | `VARCHAR(100)` | NN | Nombre completo del estudiante. |
| `documento` | `VARCHAR(30)` | NN, UNIQUE | Documento de identidad del estudiante. |
| `fecha_nacimiento` | `DATE` | Opcional | Fecha de nacimiento. |
| `activo` | `BOOLEAN` | NN | Indica si el estudiante continúa activo. |

## Tabla `docente`

Relaciona una cuenta de usuario con información propia del docente.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_docente` | `INTEGER` | PK, IDENTITY | Identificador único del docente. |
| `id_usuario` | `INTEGER` | FK, NN, UNIQUE | Usuario asociado al docente. |
| `especialidad` | `VARCHAR(100)` | Opcional | Área o asignatura principal del docente. |

## Tabla `seccion`

Representa una sección o grupo académico dirigido por un docente.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_seccion` | `INTEGER` | PK, IDENTITY | Identificador único de la sección. |
| `id_docente` | `INTEGER` | FK, NN | Docente responsable de la sección. |
| `nombre` | `VARCHAR(80)` | NN | Nombre visible de la sección. |
| `grado` | `VARCHAR(30)` | NN | Grado académico. |
| `turno` | `VARCHAR(20)` | NN | Turno académico. |

## Tabla `matricula`

Relaciona estudiantes con las secciones en las que están inscritos.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_estudiante` | `INTEGER` | PK, FK, NN | Estudiante matriculado. |
| `id_seccion` | `INTEGER` | PK, FK, NN | Sección en la que fue matriculado. |
| `fecha_ingreso` | `DATE` | NN | Fecha en que inició la matrícula. |
| `estado` | `VARCHAR(20)` | NN | Estado de la matrícula, por ejemplo activa. |

## Tabla `asistencia`

Registra la asistencia diaria de un estudiante en una sección.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_asistencia` | `INTEGER` | PK, IDENTITY | Identificador único del registro. |
| `id_estudiante` | `INTEGER` | FK, NN | Estudiante al que corresponde la asistencia. |
| `id_seccion` | `INTEGER` | FK, NN | Sección donde se registró la asistencia. |
| `fecha` | `DATE` | NN | Fecha del registro. |
| `estado` | `VARCHAR(20)` | NN | Estado: presente, ausente u otro definido por el proyecto. |
| `observacion` | `VARCHAR(200)` | Opcional | Comentario sobre la asistencia. |

## Tabla `horario`

Contiene las sesiones académicas programadas para una sección.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_horario` | `INTEGER` | PK, IDENTITY | Identificador único del horario. |
| `id_seccion` | `INTEGER` | FK, NN | Sección asociada al horario. |
| `dia_semana` | `VARCHAR(15)` | NN | Día de la semana. |
| `hora_inicio` | `TIME` | NN | Hora de inicio. |
| `hora_fin` | `TIME` | NN | Hora de finalización. |
| `asignatura` | `VARCHAR(80)` | NN | Asignatura impartida. |

## Tabla `actividad`

Guarda tareas, proyectos o actividades asignadas a una sección.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_actividad` | `INTEGER` | PK, IDENTITY | Identificador único de la actividad. |
| `id_seccion` | `INTEGER` | FK, NN | Sección a la que pertenece la actividad. |
| `id_usuario` | `INTEGER` | FK, NN | Usuario que creó o publicó la actividad. |
| `titulo` | `VARCHAR(120)` | NN | Título de la actividad. |
| `descripcion` | `TEXT` | Opcional | Instrucciones o detalles adicionales. |
| `fecha` | `DATE` | NN | Fecha de la actividad. |

## Tabla `aviso`

Almacena comunicaciones generadas para usuarios o familias.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_aviso` | `INTEGER` | PK, IDENTITY | Identificador único del aviso. |
| `id_usuario` | `INTEGER` | FK, NN | Usuario que creó el aviso. |
| `titulo` | `VARCHAR(120)` | NN | Título del aviso. |
| `texto_generado` | `TEXT` | NN | Contenido del mensaje. |
| `canal` | `VARCHAR(30)` | NN | Medio de publicación. |
| `estado_compartir` | `VARCHAR(20)` | NN | Estado de publicación o distribución. |

## Tabla `incidencia`

Registra problemas, solicitudes o eventos que requieren seguimiento.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_incidencia` | `INTEGER` | PK, IDENTITY | Identificador único de la incidencia. |
| `id_usuario` | `INTEGER` | FK, NN | Usuario que registra la incidencia. |
| `descripcion` | `TEXT` | NN | Descripción del problema o evento. |
| `ubicacion` | `VARCHAR(120)` | NN | Lugar relacionado con la incidencia. |
| `categoria` | `VARCHAR(50)` | NN | Tipo de incidencia. |
| `fecha` | `DATE` | NN | Fecha del registro. |
| `estado_seguimiento` | `VARCHAR(30)` | NN | Estado actual de seguimiento. |

## Tabla `auditoria_incidencia`

Historial automático creado por el trigger de auditoría.

| Campo | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_auditoria` | `BIGINT` | PK, IDENTITY | Identificador único del registro de auditoría. |
| `id_incidencia` | `INTEGER` | Opcional | Incidencia que fue modificada. |
| `id_usuario` | `INTEGER` | Opcional | Usuario asociado a la incidencia. |
| `descripcion` | `TEXT` | Opcional | Descripción capturada en la operación. |
| `ubicacion` | `VARCHAR(120)` | Opcional | Ubicación capturada en la operación. |
| `categoria` | `VARCHAR(50)` | Opcional | Categoría capturada en la operación. |
| `fecha` | `DATE` | Opcional | Fecha original de la incidencia. |
| `estado_anterior` | `VARCHAR(30)` | Opcional | Estado antes de `UPDATE` o estado antes de `DELETE`. |
| `estado_nuevo` | `VARCHAR(30)` | Opcional | Estado después de `INSERT` o `UPDATE`. |
| `operacion` | `VARCHAR(10)` | NN | Tipo de operación: `INSERT`, `UPDATE` o `DELETE`. |
| `fecha_cambio` | `TIMESTAMP` | NN, valor predeterminado `NOW()` | Momento en que se registró el cambio. |

## Relaciones principales

```mermaid
erDiagram
  rol ||--o{ usuario : asigna
  usuario ||--o| docente : corresponde_a
  docente ||--o{ seccion : dirige
  estudiante ||--o{ matricula : posee
  seccion ||--o{ matricula : contiene
  estudiante ||--o{ asistencia : recibe
  seccion ||--o{ asistencia : registra
  seccion ||--o{ horario : tiene
  seccion ||--o{ actividad : incluye
  usuario ||--o{ actividad : crea
  usuario ||--o{ aviso : publica
  usuario ||--o{ incidencia : registra
  incidencia ||--o{ auditoria_incidencia : genera
```

## Datos de prueba cargados

- 3 roles.
- 4 usuarios.
- 2 docentes.
- 8 estudiantes.
- 2 secciones.
- 8 matrículas.
- 16 registros de asistencia para dos fechas.
- 2 horarios.
- 2 actividades.
- 1 aviso.
- 1 incidencia.
