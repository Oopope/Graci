# Explicación de la base de datos y carga de datos

## Propósito

Este documento explica qué contiene el archivo `consultas_BD.sql`, qué modificaciones realizó sobre la base de datos y qué conceptos básicos debe comprender el responsable del proyecto.

Asumimos que el script ya fue ejecutado correctamente y que las tablas ya existían antes de la ejecución.

## Qué hizo el script

El archivo **no creó ni eliminó tablas**. Su función fue cargar información de prueba en una estructura existente y comprobar algunos datos básicos.

Específicamente, el script realizó estas operaciones:

1. Insertó tres roles.
2. Insertó cuatro usuarios.
3. Insertó dos docentes.
4. Insertó ocho estudiantes.
5. Insertó dos secciones.
6. Matriculó a los ocho estudiantes.
7. Registró asistencia para dos fechas.
8. Insertó horarios, actividades, un aviso y una incidencia.
9. Ejecutó comprobaciones de integridad.
10. Mostró consultas de resumen.

## Roles cargados

Se crearon o reutilizaron estos roles:

- **Administrador:** gestiona usuarios, roles y configuración general.
- **Docente:** administra secciones, asistencia y actividades.
- **Acudiente:** consulta información académica de estudiantes.

El rol es una entidad independiente. Un usuario se relaciona con un rol mediante la clave foránea `id_rol`.

## Usuarios cargados

El script añadió una configuración de prueba para:

- María González: administradora.
- Carlos Ramírez: docente de Matemáticas.
- Laura Martínez: docente de Lenguaje y Comunicación.
- Andrés Pérez: acudiente.

Los usuarios se relacionan con la tabla `rol` y los correos deben ser únicos.

### Importante sobre contraseñas

Los valores guardados en `contrasena_hash` son cadenas de demostración. No son contraseñas reales ni hashes válidos generados por una biblioteca de seguridad.

En una aplicación real:

- No debe almacenarse la contraseña sin cifrado.
- Debe usarse una biblioteca adecuada como `bcrypt`, `Argon2` o `scrypt`.
- Cada usuario debe tener un hash generado individualmente.
- Nunca se deben guardar contraseñas de prueba reales ni compartir usuarios administrativos reales.

## Docentes cargados

Se creó un registro en `docente` para cada docente existente:

- Carlos Ramírez: Matemáticas.
- Laura Martínez: Lenguaje y Comunicación.

La tabla `docente` se relaciona uno a uno con `usuario` mediante `id_usuario`.

Esto significa que un usuario identificado como docente tiene información adicional específica, como su especialidad.

## Estudiantes cargados

Se cargaron ocho estudiantes ficticios. Cada uno tiene:

- Nombre.
- Documento único.
- Fecha de nacimiento.
- Estado activo.

El documento es único para impedir que se registre dos veces la misma persona bajo documentos repetidos.

## Secciones cargadas

Se agregaron:

- `Sección 5-A`, grado Quinto, turno mañana, dirigida por Carlos Ramírez.
- `Sección 5-B`, grado Quinto, turno tarde, dirigida por Laura Martínez.

Una sección pertenece a un docente. Por eso `seccion.id_docente` es una clave foránea.

## Matrículas

Cuatro estudiantes fueron matriculados en la Sección 5-A y otros cuatro en la Sección 5-B.

La tabla `matricula` contiene:

- `id_estudiante`.
- `id_seccion`.
- `fecha_ingreso`.
- `estado`.

Su clave primaria está formada por `id_estudiante` e `id_seccion`. Por eso la combinación determina qué estudiantes están inscritos en qué sección.

## Asistencia

Se insertó asistencia para el 21 y 22 de diciembre de 2026.

Estados utilizados:

- `Presente`.
- `Ausente`.

El 22 de diciembre aparece un estudiante ausente según el dato calculado durante la carga. Además, se añadió una observación indicando que no justificó su ausencia.

La restricción única evita duplicar una asistencia para el mismo estudiante, sección y fecha.

## Horarios

Se añadió un horario de ejemplo:

- Sección 5-A: Matemáticas los lunes, de 07:00 a 08:30.
- Sección 5-B: Lenguaje los martes, de 13:30 a 15:00.

La tabla `horario` relaciona cada horario con una sección.

## Actividades

Se registraron dos actividades:

- Proyecto de fracciones para la Sección 5-A.
- Lectura comprensiva para la Sección 5-B.

Cada actividad se relaciona simultáneamente con:

- Una sección.
- Un usuario que la creó.

## Aviso

Se creó un aviso publicado para recordar la entrega de un proyecto. Se utiliza el canal `Aplicación` y el estado `Publicado`.

## Incidencia

Se registró una incidencia de infraestructura:

- Ubicación: Sección 5-A.
- Descripción: lámpara que necesita reemplazo.
- Estado: Abierta.

## Protección contra duplicados

El script utiliza mecanismos para evitar o reducir repeticiones:

- `ON CONFLICT` funciona cuando existe una restricción única.
- `ON CONFLICT (correo) DO NOTHING` evita repetir un usuario con el mismo correo.
- `ON CONFLICT (documento) DO NOTHING` evita repetir un estudiante con el mismo documento.
- `ON CONFLICT (id_estudiante, id_seccion) DO NOTHING` evita repetir una matrícula.
- `ON CONFLICT (id_estudiante, id_seccion, fecha) DO NOTHING` evita repetir asistencia del mismo estudiante en el mismo día y sección.
- `NOT EXISTS` impide repetir las secciones nombradas.

Esto hace que volver a ejecutar muchas partes del archivo no duplique esos datos.

## Comprobaciones incluidas

El bloque `DO $$` ejecuta pruebas dentro de PostgreSQL:

- Verifica al menos tres roles.
- Verifica al menos cuatro usuarios.
- Verifica al menos ocho estudiantes.
- Verifica al menos ocho matrículas.
- Busca matrículas que puedan haber quedado sin estudiante o sección asociada.

Si una comprobación falla, PostgreSQL lanza una excepción indicando cuál dato no cumplió.

## Consultas de resumen

El script también muestra:

- Cantidades por entidad.
- Número de estudiantes matriculados por sección.
- Nombre del docente asociado a cada sección.

Estas consultas permiten visualizar rápidamente si los datos fueron cargados.

## Conceptos básicos utilizados

### Tabla

Una tabla representa una entidad, como `usuario`, `estudiante` o `seccion`.

### Columna

Cada columna representa un atributo de la entidad. Por ejemplo, `nombre`, `correo` y `activo` pertenecen a `usuario`.

### Clave primaria

Una clave primaria identifica de forma única cada registro.

Ejemplos:

- `usuario.id_usuario` identifica un usuario.
- `estudiante.id_estudiante` identifica un estudiante.
- `(id_estudiante, id_seccion)` identifica una matrícula.

### Clave foránea

Una clave foránea relaciona una tabla con otra y evita referencias inexistentes.

Ejemplos:

- `usuario.id_rol` apunta a `rol.id_rol`.
- `docente.id_usuario` apunta a `usuario.id_usuario`.
- `seccion.id_docente` apunta a `docente.id_docente`.

### Restricción única

Impide repetir determinados valores.

Ejemplos:

- El correo de un usuario debe ser único.
- El documento de un estudiante debe ser único.
- Una asistencia no puede repetirse para la misma combinación de estudiante, sección y fecha.

### Identidad

Los campos definidos como `GENERATED ALWAYS AS IDENTITY` permiten que PostgreSQL genere automáticamente los identificadores incrementales.

### Inserción selectiva

Varias instrucciones usan `INSERT ... SELECT` para obtener automáticamente el identificador relacionado:

- Buscar el rol antes de insertar el usuario.
- Buscar el usuario antes de insertar el docente.
- Buscar los estudiantes y secciones antes de insertar la matrícula.

Esto evita codificar identificadores manualmente y usa la relación real existente en la base.

## Qué no debe interpretarse

- El script no realizó una prueba funcional completa de toda la aplicación.
- No verificó contraseñas reales.
- No verificó permisos o seguridad de usuarios.
- No verificó la interfaz ni el consumo de datos desde una aplicación.
- No garantiza que datos anteriores sean coherentes.
- Las comprobaciones esperan cantidades mínimas, no resultados exactos si la base ya tenía información adicional.

## Próximos datos recomendados para pruebas

Se recomienda ampliar la prueba con:

- Usuarios inactivos.
- Estudiantes inactivos.
- Matrículas retiradas o suspendidas.
- Asistencia tardía y justificada.
- Horarios en varios días.
- Incidencias abiertas y resueltas.
- Avisos en canales diferentes.
- Actividades futuras y vencidas.
- Intentos deliberadamente inválidos para probar restricciones.

## Ejemplo de pruebas adicionales

### Estudiantes sin matrícula

```sql
SELECT e.id_estudiante, e.nombre
FROM estudiante e
LEFT JOIN matricula m ON m.id_estudiante = e.id_estudiante
WHERE m.id_estudiante IS NULL;
```

Esta consulta debería mostrar estudiantes que no están matriculados en ninguna sección.

### Matrículas de una sección

```sql
SELECT s.nombre,
       e.nombre AS estudiante,
       m.estado
FROM matricula m
JOIN estudiante e ON e.id_estudiante = m.id_estudiante
JOIN seccion s ON s.id_seccion = m.id_seccion
ORDER BY s.nombre, e.nombre;
```

### Porcentaje de asistencia por estudiante

```sql
SELECT e.nombre,
       COUNT(*) AS dias_registrados,
       COUNT(*) FILTER (WHERE a.estado = 'Presente') AS dias_presentes
FROM asistencia a
JOIN estudiante e ON e.id_estudiante = a.id_estudiante
GROUP BY e.id_estudiante, e.nombre
ORDER BY e.nombre;
```

## Recomendación

Para una base de datos real:

- Mantenga reglas de integridad en la estructura.
- Use datos reales solo con autorización y medidas de protección.
- Separe datos de prueba y producción.
- Guarde contraseñas solo mediante hashes seguros.
- Replique las pruebas después de cada migración.
- Controle cambios de estructura mediante migraciones versionadas.

## Índices agregados

Se creó el índice:

```sql
CREATE INDEX IF NOT EXISTS idx_incidencia_estado_fecha
  ON incidencia (estado_seguimiento, fecha DESC);
```

Un índice es una estructura auxiliar que acelera búsquedas. Funciona de forma semejante al índice de un libro: permite localizar registros sin revisar físicamente todas las filas de la tabla.

El índice se creó con las columnas `estado_seguimiento` y `fecha` porque el proyecto probablemente necesita consultar frecuentemente qué incidencias están abiertas, cerradas o resueltas y en qué fechas ocurrieron.

Utilícelo cuando:

- Filtre datos con `WHERE estado_seguimiento = 'Abierta'`.
- Ordene resultados por fecha.
- Combine el filtro de estado con una restricción de fecha.
- La tabla ya tiene suficientes registros para que la búsqueda secuencial sea costosa.

Evite crear índices para todas las columnas:

- Ocuparán espacio adicional.
- Las operaciones `INSERT`, `UPDATE` y `DELETE` tendrán más trabajo.
- Demasiados índices pueden no mejorar el rendimiento real.

Consulte el plan de ejecución con:

```sql
EXPLAIN
SELECT *
FROM incidencia
WHERE estado_seguimiento = 'Abierta'
ORDER BY fecha DESC;
```

Si PostgreSQL utiliza `idx_incidencia_estado_fecha`, el índice es útil para esa consulta.

### Cómo ejecutar y comprobar el índice

El índice no se ejecuta manualmente. PostgreSQL lo utiliza automáticamente cuando una consulta se beneficia de él. Para comprobarlo:

1. Ejecute el archivo `consultas_BD.sql` completo o al menos la sentencia `CREATE INDEX IF NOT EXISTS`.
2. Ejecute la consulta `EXPLAIN` anterior.
3. Busque en el resultado una línea con `Index Scan` o `Bitmap Index Scan` y el nombre `idx_incidencia_estado_fecha`.
4. Si el resultado muestra `Seq Scan`, PostgreSQL decidió que leer todas las filas era más eficiente. Esto puede ocurrir cuando existen pocos registros; el índice seguirá disponible cuando la tabla crezca.

Para ver cómo se creó el índice:

```sql
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = current_schema()
  AND tablename = 'incidencia';
```

## Trigger agregado

Se creó una tabla de auditoría llamada `auditoria_incidencia` y un trigger llamado `trg_auditoria_incidencia`.

Un trigger es una acción automática que PostgreSQL ejecuta después de un evento sobre una tabla.

El trigger se ejecutó con:

```sql
AFTER INSERT OR UPDATE OR DELETE ON incidencia
FOR EACH ROW
EXECUTE FUNCTION registrar_cambio_incidencia();
```

Esto significa:

- Después de insertar una incidencia, registra una operación `INSERT`.
- Después de modificar una incidencia, registra una operación `UPDATE`.
- Después de eliminar una incidencia, registra una operación `DELETE`.
- `FOR EACH ROW` ejecuta la función una vez por cada fila afectada.

## Función del trigger

PostgreSQL no ejecuta directamente el trigger: ejecuta una función definida previamente.

La función `registrar_cambio_incidencia()` usa variables especiales:

- `TG_OP`: operación que ocurrió, como `INSERT`, `UPDATE` o `DELETE`.
- `NEW`: valores nuevos después de un `INSERT` o `UPDATE`.
- `OLD`: valores anteriores antes de un `UPDATE` o `DELETE`.

En cada operación, la función guarda:

- Identificador de la incidencia.
- Usuario asociado.
- Descripción, ubicación, categoría y fecha.
- Estado anterior y estado nuevo.
- Tipo de operación.
- Fecha y hora del cambio.

## Ejemplo de auditoría

Primero, cambie el estado de una incidencia existente:

```sql
UPDATE incidencia
SET estado_seguimiento = 'En revisión'
WHERE id_incidencia = 1;
```

Luego consulte la auditoría:

```sql
SELECT *
FROM auditoria_incidencia
WHERE id_incidencia = 1
ORDER BY fecha_cambio DESC;
```

El registro deberá mostrar el estado anterior y el nuevo. En el ejemplo anterior aparecería `Abierta` como estado anterior y `En revisión` como estado nuevo.

Para insertar una nueva incidencia y observar el trigger:

```sql
INSERT INTO incidencia (
  id_usuario,
  descripcion,
  ubicacion,
  categoria,
  fecha,
  estado_seguimiento
)
VALUES (
  1,
  'Prueba automática del trigger',
  'Sección 5-A',
  'Prueba',
  '2026-12-23',
  'Abierta'
);
```

El trigger debe crear automáticamente una fila `INSERT` en `auditoria_incidencia`.

## Cómo ejecutar y comprobar el trigger

El trigger tampoco se ejecuta manualmente. Se activa automáticamente al insertar, actualizar o eliminar una fila en `incidencia`.

### Paso 1: confirmar que existe

Ejecute:

```sql
SELECT tgname
FROM pg_trigger
WHERE tgname = 'trg_auditoria_incidencia'
  AND NOT tgisinternal;
```

Si devuelve una fila, el trigger está registrado.

### Paso 2: modificar una incidencia

Seleccione primero una incidencia real:

```sql
SELECT id_incidencia, estado_seguimiento
FROM incidencia
LIMIT 5;
```

Después cambie el estado usando el identificador obtenido:

```sql
UPDATE incidencia
SET estado_seguimiento = 'En revisión'
WHERE id_incidencia = 1;
```

La actualización activa `registrar_cambio_incidencia()` y crea automáticamente una fila de auditoría.

### Paso 3: consultar el resultado del trigger

Ejecute:

```sql
SELECT id_auditoria,
       id_incidencia,
       estado_anterior,
       estado_nuevo,
       operacion,
       fecha_cambio
FROM auditoria_incidencia
WHERE id_incidencia = 1
ORDER BY fecha_cambio DESC;
```

Debe aparecer una fila con `operacion = 'UPDATE'`, el estado anterior en `estado_anterior` y `En revisión` en `estado_nuevo`.

### Paso 4 opcional: probar un insert

```sql
INSERT INTO incidencia (
  id_usuario,
  descripcion,
  ubicacion,
  categoria,
  fecha,
  estado_seguimiento
)
VALUES (
  1,
  'Prueba automática del trigger',
  'Sección 5-A',
  'Prueba',
  '2026-12-23',
  'Abierta'
)
RETURNING id_incidencia;
```

Use el identificador devuelto y consulte:

```sql
SELECT *
FROM auditoria_incidencia
ORDER BY fecha_cambio DESC
LIMIT 5;
```

Debe aparecer una fila con `operacion = 'INSERT'` y el estado nuevo `Abierta`.

## No confundir estas consultas

- `EXPLAIN` verifica qué plan usa el índice.
- `pg_indexes` verifica que el índice esté creado.
- `pg_trigger` verifica que el trigger esté registrado.
- `auditoria_incidencia` contiene los cambios producidos por el trigger.

## Pruebas agregadas

El script ahora verifica:

- Que el índice `idx_incidencia_estado_fecha` exista.
- Que el trigger `trg_auditoria_incidencia` exista.

No se crearon modificaciones ficticias durante esas comprobaciones. Para probar el contenido real del trigger debe ejecutar una operación controlada sobre una incidencia de prueba y consultar `auditoria_incidencia`.

### Eliminación previa del trigger

El archivo ejecuta primero esta instrucción:

```sql
DROP TRIGGER IF EXISTS trg_auditoria_incidencia ON incidencia;
```

Su significado es: elimina el trigger llamado `trg_auditoria_incidencia` si existe sobre la tabla `incidencia`.

- `DROP TRIGGER`: elimina el trigger.
- `IF EXISTS`: evita un error si el trigger todavía no existe.
- `trg_auditoria_incidencia`: nombre del trigger.
- `ON incidencia`: tabla sobre la cual está registrado el trigger.

Esta operación **no elimina**:

- La tabla `incidencia`.
- Los registros almacenados en `incidencia`.
- La función `registrar_cambio_incidencia()`.
