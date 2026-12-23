<!-- markdownlint-disable MD060 -->

# Diccionario de metadatos

## Propósito

Este documento describe los objetos técnicos de la base de datos que no representan directamente una entidad, pero que controlan integridad, rendimiento y auditoría.

## Índice

### `idx_incidencia_estado_fecha`

| Propiedad | Valor |
|---|---|
| Tabla | `incidencia` |
| Tipo | Índice compuesto b-tree, predeterminado de PostgreSQL |
| Columnas | `estado_seguimiento ASC`, `fecha DESC` |
| Creación segura | `CREATE INDEX IF NOT EXISTS` |
| Propósito | Acelerar filtros por estado y ordenamientos por fecha. |

Definición:

```sql
CREATE INDEX IF NOT EXISTS idx_incidencia_estado_fecha
  ON incidencia (estado_seguimiento, fecha DESC);
```

Objetivo de consulta:

```sql
SELECT *
FROM incidencia
WHERE estado_seguimiento = 'Abierta'
ORDER BY fecha DESC;
```

Metadato en PostgreSQL:

```sql
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND tablename = 'incidencia';
```

## Trigger

### `trg_auditoria_incidencia`

| Propiedad | Valor |
|---|---|
| Tabla | `incidencia` |
| Momento | `AFTER` |
| Eventos | `INSERT`, `UPDATE`, `DELETE` |
| Nivel | `FOR EACH ROW` |
| Función ejecutada | `registrar_cambio_incidencia()` |

Definición:

```sql
CREATE TRIGGER trg_auditoria_incidencia
AFTER INSERT OR UPDATE OR DELETE ON incidencia
FOR EACH ROW
EXECUTE FUNCTION registrar_cambio_incidencia();
```

Metadato en PostgreSQL:

```sql
SELECT trigger_name, event_manipulation, action_timing
FROM information_schema.triggers
WHERE event_object_schema = 'public'
  AND event_object_table = 'incidencia';
```

## Función de trigger

### `registrar_cambio_incidencia()`

| Propiedad | Valor |
|---|---|
| Lenguaje | `plpgsql` |
| Tipo de retorno | `TRIGGER` |
| Eventos compatibles | `INSERT`, `UPDATE`, `DELETE` |
| Función principal | Insertar una fila en `auditoria_incidencia`. |

Variables especiales utilizadas:

- `TG_OP`: operación que originó el trigger.
- `NEW`: fila nueva disponible en `INSERT` y `UPDATE`.
- `OLD`: fila anterior disponible en `UPDATE` y `DELETE`.

Comportamiento:

- `INSERT`: guarda estado anterior como `NULL`, estado nuevo y operación `INSERT`.
- `UPDATE`: guarda estado anterior, estado nuevo y operación `UPDATE`.
- `DELETE`: guarda estado anterior, estado nuevo como `NULL` y operación `DELETE`.

## Tabla de auditoría

### `auditoria_incidencia`

| Propiedad | Valor |
|---|---|
| Tipo | Tabla física de auditoría |
| Clave primaria | `id_auditoria` |
| Generación del identificador | `BIGINT GENERATED ALWAYS AS IDENTITY` |
| Fecha predeterminada | `TIMESTAMP NOT NULL DEFAULT NOW()` |

Esta tabla conserva el histórico producido por el trigger. No reemplaza a `incidencia`; registra los cambios realizados sobre ella.

## Claves primarias

| Tabla | Clave primaria |
|---|---|
| `rol` | `id_rol` |
| `usuario` | `id_usuario` |
| `estudiante` | `id_estudiante` |
| `docente` | `id_docente` |
| `seccion` | `id_seccion` |
| `matricula` | `id_estudiante, id_seccion` |
| `asistencia` | `id_asistencia` |
| `horario` | `id_horario` |
| `actividad` | `id_actividad` |
| `aviso` | `id_aviso` |
| `incidencia` | `id_incidencia` |
| `auditoria_incidencia` | `id_auditoria` |

## Claves foráneas

| Tabla origen | Columna | Tabla destino | Columna destino |
|---|---|---|---|
| `usuario` | `id_rol` | `rol` | `id_rol` |
| `docente` | `id_usuario` | `usuario` | `id_usuario` |
| `seccion` | `id_docente` | `docente` | `id_docente` |
| `matricula` | `id_estudiante` | `estudiante` | `id_estudiante` |
| `matricula` | `id_seccion` | `seccion` | `id_seccion` |
| `asistencia` | `id_estudiante` | `estudiante` | `id_estudiante` |
| `asistencia` | `id_seccion` | `seccion` | `id_seccion` |
| `horario` | `id_seccion` | `seccion` | `id_seccion` |
| `actividad` | `id_seccion` | `seccion` | `id_seccion` |
| `actividad` | `id_usuario` | `usuario` | `id_usuario` |
| `aviso` | `id_usuario` | `usuario` | `id_usuario` |
| `incidencia` | `id_usuario` | `usuario` | `id_usuario` |

## Restricciones únicas

| Tabla | Restricción |
|---|---|
| `rol` | `nombre` único. |
| `usuario` | `correo` único. |
| `estudiante` | `documento` único. |
| `docente` | `id_usuario` único. |
| `asistencia` | Combinación única de `id_estudiante`, `id_seccion` y `fecha`. |
| `matricula` | Combinación única de `id_estudiante` e `id_seccion`. |

## Identificadores automáticos

Las siguientes tablas usan columnas `GENERATED ALWAYS AS IDENTITY`:

- `rol.id_rol`
- `usuario.id_usuario`
- `estudiante.id_estudiante`
- `docente.id_docente`
- `seccion.id_seccion`
- `asistencia.id_asistencia`
- `horario.id_horario`
- `actividad.id_actividad`
- `aviso.id_aviso`
- `incidencia.id_incidencia`
- `auditoria_incidencia.id_auditoria`

Las tablas `matricula` no tienen un identificador propio; usan una clave primaria compuesta.

## Eliminación recreativa del trigger

El script ejecuta:

```sql
DROP TRIGGER IF EXISTS trg_auditoria_incidencia ON incidencia;
```

Esto elimina únicamente el trigger existente en `incidencia` si ya existe. No elimina la tabla de origen, la función ni el historial de auditoría.

Después vuelve a crear el trigger. Es una medida práctica para ejecutar el script varias veces durante desarrollo.

## Reglas de carga implementadas

### Prevención de duplicados

- `ON CONFLICT (nombre) DO NOTHING` para roles.
- `ON CONFLICT (correo) DO NOTHING` para usuarios.
- `ON CONFLICT (id_usuario) DO NOTHING` para docentes.
- `ON CONFLICT (documento) DO NOTHING` para estudiantes.
- `ON CONFLICT (id_estudiante, id_seccion) DO NOTHING` para matrículas.
- `ON CONFLICT (id_estudiante, id_seccion, fecha) DO NOTHING` para asistencias.
- `NOT EXISTS` para evitar repetir secciones con nombres existentes.

### Comprobaciones ejecutadas

El bloque `DO $$` verifica:

- Al menos 3 roles.
- Al menos 4 usuarios.
- Al menos 8 estudiantes.
- Al menos 8 matrículas.
- Ninguna matrícula huérfana por ausencia de estudiante o sección.

El bloque verifica al menos esas cantidades porque la base pudo contener datos anteriores.

## Pruebas de presencia de objetos

### Verificar el índice

```sql
SELECT 1
FROM pg_indexes
WHERE schemaname = current_schema()
  AND tablename = 'incidencia'
  AND indexname = 'idx_incidencia_estado_fecha';
```

### Verificar el trigger

```sql
SELECT 1
FROM pg_trigger
WHERE tgname = 'trg_auditoria_incidencia'
  AND NOT tgisinternal;
```

### Verificar la función

```sql
SELECT proname
FROM pg_proc
WHERE proname = 'registrar_cambio_incidencia';
```

## Consultas útiles del catálogo

### Índices de incidencias

```sql
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND tablename = 'incidencia';
```

### Triggers de incidencias

```sql
SELECT trigger_name, event_manipulation, action_timing
FROM information_schema.triggers
WHERE event_object_schema = 'public'
  AND event_object_table = 'incidencia';
```

### Plan de ejecución

```sql
EXPLAIN
SELECT *
FROM incidencia
WHERE estado_seguimiento = 'Abierta'
ORDER BY fecha DESC;
```

Si aparece `idx_incidencia_estado_fecha`, PostgreSQL decidió utilizar el índice para esa consulta.
