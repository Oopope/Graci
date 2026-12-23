-- =============================================
-- CARGA DE DATOS DE PRUEBA
-- Este script solo inserta datos en las tablas existentes.
-- No elimina ni crea tablas.
-- =============================================

-- =============================================
-- DATOS DE PRUEBA
-- =============================================

INSERT INTO rol (nombre, descripcion) VALUES
  ('Administrador', 'Gestiona usuarios, roles y configuración general'),
  ('Docente', 'Administra secciones, asistencia y actividades'),
  ('Acudiente', 'Consulta información académica de estudiantes')
ON CONFLICT (nombre) DO NOTHING;

INSERT INTO usuario (id_rol, nombre, correo, contrasena_hash, activo)
SELECT id_rol, 'María González', 'maria.gonzalez@colegio.edu', '$2b$12$demoAdministradorNoUsarEnProduccion', TRUE
FROM rol WHERE nombre = 'Administrador'
ON CONFLICT (correo) DO NOTHING;

INSERT INTO usuario (id_rol, nombre, correo, contrasena_hash, activo)
SELECT id_rol, 'Carlos Ramírez', 'carlos.ramirez@colegio.edu', '$2b$12$demoDocenteNoUsarEnProduccion', TRUE
FROM rol WHERE nombre = 'Docente'
ON CONFLICT (correo) DO NOTHING;

INSERT INTO usuario (id_rol, nombre, correo, contrasena_hash, activo)
SELECT id_rol, 'Laura Martínez', 'laura.martinez@colegio.edu', '$2b$12$demoDocenteNoUsarEnProduccion', TRUE
FROM rol WHERE nombre = 'Docente'
ON CONFLICT (correo) DO NOTHING;

INSERT INTO usuario (id_rol, nombre, correo, contrasena_hash, activo)
SELECT id_rol, 'Andrés Pérez', 'andres.perez@correo.com', '$2b$12$demoAcudienteNoUsarEnProduccion', TRUE
FROM rol WHERE nombre = 'Acudiente'
ON CONFLICT (correo) DO NOTHING;

INSERT INTO docente (id_usuario, especialidad)
SELECT id_usuario, 'Matemáticas'
FROM usuario WHERE correo = 'carlos.ramirez@colegio.edu'
ON CONFLICT (id_usuario) DO NOTHING;

INSERT INTO docente (id_usuario, especialidad)
SELECT id_usuario, 'Lenguaje y Comunicación'
FROM usuario WHERE correo = 'laura.martinez@colegio.edu'
ON CONFLICT (id_usuario) DO NOTHING;

INSERT INTO estudiante (nombre, documento, fecha_nacimiento, activo) VALUES
  ('Juan Pérez Gómez', 'CC-1001001', '2014-03-15', TRUE),
  ('Sofía López Díaz', 'CC-1001002', '2014-07-22', TRUE),
  ('Mateo Rodríguez Ruiz', 'CC-1001003', '2013-11-04', TRUE),
  ('Valentina Torres Cruz', 'CC-1001004', '2014-01-18', TRUE),
  ('Samuel Herrera Mora', 'CC-1001005', '2013-09-09', TRUE),
  ('Isabella Vargas León', 'CC-1001006', '2014-05-27', TRUE),
  ('Tomás Castro Silva', 'CC-1001007', '2013-12-12', TRUE),
  ('Camila Ríos Peña', 'CC-1001008', '2014-08-30', TRUE)
ON CONFLICT (documento) DO NOTHING;

INSERT INTO seccion (id_docente, nombre, grado, turno)
SELECT d.id_docente, 'Sección 5-A', 'Quinto', 'Mañana'
FROM docente d JOIN usuario u ON u.id_usuario = d.id_usuario
WHERE u.correo = 'carlos.ramirez@colegio.edu'
  AND NOT EXISTS (
    SELECT 1 FROM seccion s
    WHERE s.nombre = 'Sección 5-A'
  );

INSERT INTO seccion (id_docente, nombre, grado, turno)
SELECT d.id_docente, 'Sección 5-B', 'Quinto', 'Tarde'
FROM docente d JOIN usuario u ON u.id_usuario = d.id_usuario
WHERE u.correo = 'laura.martinez@colegio.edu'
  AND NOT EXISTS (
    SELECT 1 FROM seccion s
    WHERE s.nombre = 'Sección 5-B'
  );

INSERT INTO matricula (id_estudiante, id_seccion, fecha_ingreso, estado)
SELECT e.id_estudiante, s.id_seccion, '2026-01-15', 'Activa'
FROM estudiante e CROSS JOIN seccion s
WHERE s.nombre = 'Sección 5-A' AND e.documento IN ('CC-1001001', 'CC-1001002', 'CC-1001003', 'CC-1001004')
ON CONFLICT (id_estudiante, id_seccion) DO NOTHING;

INSERT INTO matricula (id_estudiante, id_seccion, fecha_ingreso, estado)
SELECT e.id_estudiante, s.id_seccion, '2026-01-15', 'Activa'
FROM estudiante e CROSS JOIN seccion s
WHERE s.nombre = 'Sección 5-B' AND e.documento IN ('CC-1001005', 'CC-1001006', 'CC-1001007', 'CC-1001008')
ON CONFLICT (id_estudiante, id_seccion) DO NOTHING;

INSERT INTO asistencia (id_estudiante, id_seccion, fecha, estado, observacion)
SELECT m.id_estudiante, m.id_seccion, '2026-12-21', 'Presente', NULL
FROM matricula m
ON CONFLICT (id_estudiante, id_seccion, fecha) DO NOTHING;

INSERT INTO asistencia (id_estudiante, id_seccion, fecha, estado, observacion)
SELECT m.id_estudiante, m.id_seccion, '2026-12-22',
       CASE WHEN m.id_estudiante % 4 = 0 THEN 'Ausente' ELSE 'Presente' END,
       CASE WHEN m.id_estudiante % 4 = 0 THEN 'No asistió sin justificar' ELSE NULL END
FROM matricula m
ON CONFLICT (id_estudiante, id_seccion, fecha) DO NOTHING;

INSERT INTO horario (id_seccion, dia_semana, hora_inicio, hora_fin, asignatura)
SELECT id_seccion, 'Lunes', '07:00', '08:30', 'Matemáticas'
FROM seccion WHERE nombre = 'Sección 5-A';

INSERT INTO horario (id_seccion, dia_semana, hora_inicio, hora_fin, asignatura)
SELECT id_seccion, 'Martes', '13:30', '15:00', 'Lenguaje'
FROM seccion WHERE nombre = 'Sección 5-B';

INSERT INTO actividad (id_seccion, id_usuario, titulo, descripcion, fecha)
SELECT s.id_seccion, u.id_usuario, 'Proyecto de fracciones',
       'Resolver ejercicios de fracciones propias e impropias.', '2026-12-23'
FROM seccion s
JOIN docente d ON d.id_docente = s.id_docente
JOIN usuario u ON u.id_usuario = d.id_usuario
WHERE s.nombre = 'Sección 5-A';

INSERT INTO actividad (id_seccion, id_usuario, titulo, descripcion, fecha)
SELECT s.id_seccion, u.id_usuario, 'Lectura comprensiva',
       'Leer el cuento asignado y responder las preguntas.', '2026-12-24'
FROM seccion s
JOIN docente d ON d.id_docente = s.id_docente
JOIN usuario u ON u.id_usuario = d.id_usuario
WHERE s.nombre = 'Sección 5-B';

INSERT INTO aviso (id_usuario, titulo, texto_generado, canal, estado_compartir)
SELECT id_usuario, 'Entrega de proyecto',
       'Se recuerda a las familias que el proyecto debe entregarse el viernes.',
       'Aplicación', 'Publicado'
FROM usuario WHERE correo = 'carlos.ramirez@colegio.edu';

INSERT INTO incidencia (id_usuario, descripcion, ubicacion, categoria, fecha, estado_seguimiento)
SELECT id_usuario, 'Lámpara del aula que requiere reemplazo.',
       'Sección 5-A', 'Infraestructura', '2026-12-22', 'Abierta'
FROM usuario WHERE correo = 'maria.gonzalez@colegio.edu';

-- =============================================
-- PRUEBAS DE INTEGRIDAD Y CONSULTAS DE VERIFICACIÓN
-- =============================================

DO $$
BEGIN
  IF (SELECT COUNT(*) FROM rol) < 3 THEN
    RAISE EXCEPTION 'Prueba fallida: se esperaban al menos 3 roles';
  END IF;

  IF (SELECT COUNT(*) FROM usuario) < 4 THEN
    RAISE EXCEPTION 'Prueba fallida: se esperaban al menos 4 usuarios';
  END IF;

  IF (SELECT COUNT(*) FROM estudiante) < 8 THEN
    RAISE EXCEPTION 'Prueba fallida: se esperaban al menos 8 estudiantes';
  END IF;

  IF (SELECT COUNT(*) FROM matricula) < 8 THEN
    RAISE EXCEPTION 'Prueba fallida: se esperaban al menos 8 matrículas';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM matricula m
    LEFT JOIN estudiante e ON e.id_estudiante = m.id_estudiante
    LEFT JOIN seccion s ON s.id_seccion = m.id_seccion
    WHERE e.id_estudiante IS NULL OR s.id_seccion IS NULL
  ) THEN
    RAISE EXCEPTION 'Prueba fallida: existe una matrícula huérfana';
  END IF;
END $$;

SELECT 'Resumen de registros cargados' AS prueba;

SELECT 'roles' AS entidad, COUNT(*) AS cantidad FROM rol
UNION ALL SELECT 'usuarios', COUNT(*) FROM usuario
UNION ALL SELECT 'docentes', COUNT(*) FROM docente
UNION ALL SELECT 'estudiantes', COUNT(*) FROM estudiante
UNION ALL SELECT 'secciones', COUNT(*) FROM seccion
UNION ALL SELECT 'matriculas', COUNT(*) FROM matricula
UNION ALL SELECT 'asistencias', COUNT(*) FROM asistencia
UNION ALL SELECT 'horarios', COUNT(*) FROM horario
UNION ALL SELECT 'actividades', COUNT(*) FROM actividad
UNION ALL SELECT 'avisos', COUNT(*) FROM aviso
UNION ALL SELECT 'incidencias', COUNT(*) FROM incidencia;

SELECT s.nombre AS seccion,
       s.grado,
       s.turno,
       u.nombre AS docente,
       COUNT(m.id_estudiante) AS estudiantes_matriculados
FROM seccion s
JOIN docente d ON d.id_docente = s.id_docente
JOIN usuario u ON u.id_usuario = d.id_usuario
LEFT JOIN matricula m ON m.id_seccion = s.id_seccion
GROUP BY s.nombre, s.grado, s.turno, u.nombre
ORDER BY s.nombre;

-- =============================================
-- ÍNDICE PARA CONSULTAS DE INCIDENCIAS
-- =============================================

CREATE INDEX IF NOT EXISTS idx_incidencia_estado_fecha
  ON incidencia (estado_seguimiento, fecha DESC);

-- =============================================
-- AUDITORÍA MEDIANTE TRIGGER
-- =============================================

CREATE TABLE IF NOT EXISTS auditoria_incidencia (
  id_auditoria BIGINT GENERATED ALWAYS AS IDENTITY,
  id_incidencia INT,
  id_usuario INT,
  descripcion TEXT,
  ubicacion VARCHAR(120),
  categoria VARCHAR(50),
  fecha DATE,
  estado_anterior VARCHAR(30),
  estado_nuevo VARCHAR(30),
  operacion VARCHAR(10) NOT NULL,
  fecha_cambio TIMESTAMP NOT NULL DEFAULT NOW(),
  PRIMARY KEY (id_auditoria)
);

CREATE OR REPLACE FUNCTION registrar_cambio_incidencia()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    INSERT INTO auditoria_incidencia (
      id_incidencia, id_usuario, descripcion, ubicacion, categoria,
      fecha, estado_anterior, estado_nuevo, operacion
    ) VALUES (
      NEW.id_incidencia, NEW.id_usuario, NEW.descripcion, NEW.ubicacion,
      NEW.categoria, NEW.fecha, NULL, NEW.estado_seguimiento, 'INSERT'
    );
    RETURN NEW;

  ELSIF TG_OP = 'UPDATE' THEN
    INSERT INTO auditoria_incidencia (
      id_incidencia, id_usuario, descripcion, ubicacion, categoria,
      fecha, estado_anterior, estado_nuevo, operacion
    ) VALUES (
      NEW.id_incidencia, NEW.id_usuario, NEW.descripcion, NEW.ubicacion,
      NEW.categoria, NEW.fecha, OLD.estado_seguimiento,
      NEW.estado_seguimiento, 'UPDATE'
    );
    RETURN NEW;

  ELSE
    INSERT INTO auditoria_incidencia (
      id_incidencia, id_usuario, descripcion, ubicacion, categoria,
      fecha, estado_anterior, estado_nuevo, operacion
    ) VALUES (
      OLD.id_incidencia, OLD.id_usuario, OLD.descripcion, OLD.ubicacion,
      OLD.categoria, OLD.fecha, OLD.estado_seguimiento,
      NULL, 'DELETE'
    );
    RETURN OLD;
  END IF;
END;
$$;

DROP TRIGGER IF EXISTS trg_auditoria_incidencia ON incidencia;

CREATE TRIGGER trg_auditoria_incidencia
AFTER INSERT OR UPDATE OR DELETE ON incidencia
FOR EACH ROW
EXECUTE FUNCTION registrar_cambio_incidencia();

-- =============================================
-- PRUEBAS DEL ÍNDICE Y DEL TRIGGER
-- =============================================

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_indexes
    WHERE schemaname = current_schema()
      AND tablename = 'incidencia'
      AND indexname = 'idx_incidencia_estado_fecha'
  ) THEN
    RAISE EXCEPTION 'Prueba fallida: no existe el índice de incidencias';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM pg_trigger
    WHERE tgname = 'trg_auditoria_incidencia'
      AND NOT tgisinternal
  ) THEN
    RAISE EXCEPTION 'Prueba fallida: no existe el trigger de auditoría';
  END IF;
END $$;

-- Índices creados en incidencia
SELECT indexname, indexdef
FROM pg_indexes
WHERE schemaname = 'public'
  AND tablename = 'incidencia';

-- Triggers de incidencia
SELECT trigger_name, event_manipulation, action_timing
FROM information_schema.triggers
WHERE event_object_schema = 'public'
  AND event_object_table = 'incidencia';