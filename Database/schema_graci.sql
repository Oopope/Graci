-- =============================================================================
-- Esquema PostgreSQL de GRACI (alineado con los modelos y repositorios)
-- Colegio Luisa Caceres de Arismendi - Paraguana, estado Falcon
-- Sin mensajeria interna.
-- =============================================================================

SET client_encoding TO 'UTF8';

CREATE TABLE usuarios (
  id_usuario INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cedula VARCHAR(20) NOT NULL UNIQUE,
  nombre VARCHAR(100) NOT NULL,
  correo VARCHAR(150) NOT NULL UNIQUE,
  rol VARCHAR(30) NOT NULL
    CHECK (rol IN ('Coordinador', 'Personal administrativo', 'Docente', 'Sin asignar')),
  especialidad VARCHAR(120) NOT NULL DEFAULT '',
  contrasena_hash VARCHAR(255) NOT NULL,
  clave_temporal_hash VARCHAR(255),
  requiere_cambio_clave BOOLEAN NOT NULL DEFAULT FALSE,
  codigo_recuperacion_hash VARCHAR(255),
  estado_cuenta VARCHAR(20) NOT NULL DEFAULT 'Pendiente'
    CHECK (estado_cuenta IN ('Pendiente', 'Activo', 'Suspendido')),
  activo BOOLEAN NOT NULL DEFAULT FALSE,
  creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE estudiantes (
  id_estudiante INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  documento VARCHAR(30) NOT NULL UNIQUE,
  fecha_nacimiento DATE,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE docentes (
  id_docente INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL UNIQUE
    REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
  especialidad VARCHAR(120) NOT NULL DEFAULT '',
  activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE secciones (
  id_seccion INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_docente INTEGER NOT NULL
    REFERENCES docentes(id_docente) ON DELETE RESTRICT,
  nombre VARCHAR(80) NOT NULL UNIQUE,
  grado VARCHAR(30) NOT NULL,
  turno VARCHAR(20) NOT NULL
    CHECK (turno IN ('Mañana', 'Tarde'))
);

CREATE TABLE matriculas (
  id_estudiante INTEGER NOT NULL
    REFERENCES estudiantes(id_estudiante) ON DELETE RESTRICT,
  id_seccion INTEGER NOT NULL
    REFERENCES secciones(id_seccion) ON DELETE RESTRICT,
  fecha_ingreso DATE NOT NULL,
  estado VARCHAR(20) NOT NULL DEFAULT 'Activa'
    CHECK (estado IN ('Activa', 'Retirada')),
  PRIMARY KEY (id_estudiante, id_seccion)
);

CREATE TABLE asistencias (
  id_asistencia INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_estudiante INTEGER NOT NULL
    REFERENCES estudiantes(id_estudiante) ON DELETE RESTRICT,
  id_seccion INTEGER NOT NULL
    REFERENCES secciones(id_seccion) ON DELETE RESTRICT,
  fecha DATE NOT NULL,
  estado VARCHAR(20) NOT NULL
    CHECK (estado IN ('Presente', 'Ausente', 'Retardo', 'Justificado')),
  observacion VARCHAR(200) NOT NULL DEFAULT '',
  CONSTRAINT uq_asistencias_estudiante_seccion_fecha
    UNIQUE (id_estudiante, id_seccion, fecha)
);

CREATE TABLE horarios (
  id_horario INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_seccion INTEGER NOT NULL
    REFERENCES secciones(id_seccion) ON DELETE RESTRICT,
  dia_semana VARCHAR(15) NOT NULL
    CHECK (dia_semana IN ('Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes')),
  hora_inicio TIME NOT NULL,
  hora_fin TIME NOT NULL,
  asignatura VARCHAR(80) NOT NULL,
  CONSTRAINT ck_horarios_rango_valido
    CHECK (hora_fin > hora_inicio)
);

CREATE TABLE actividades (
  id_actividad INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_seccion INTEGER NOT NULL
    REFERENCES secciones(id_seccion) ON DELETE RESTRICT,
  id_usuario INTEGER NOT NULL
    REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
  titulo VARCHAR(120) NOT NULL,
  descripcion TEXT NOT NULL,
  fecha DATE NOT NULL
);

CREATE TABLE avisos (
  id_aviso INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL
    REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
  titulo VARCHAR(120) NOT NULL,
  texto_generado TEXT NOT NULL,
  canal VARCHAR(40) NOT NULL
    CHECK (canal IN ('WhatsApp (copia manual)', 'Cartelera institucional')),
  estado_compartir VARCHAR(20) NOT NULL DEFAULT 'Borrador'
    CHECK (estado_compartir IN ('Publicado', 'Borrador')),
  fecha DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE categorias_incidencias (
  id_categoria INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL UNIQUE,
  descripcion VARCHAR(200) NOT NULL DEFAULT '',
  activa BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE incidencias (
  id_incidencia INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL
    REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
  id_categoria INTEGER NOT NULL
    REFERENCES categorias_incidencias(id_categoria) ON DELETE RESTRICT,
  descripcion TEXT NOT NULL,
  ubicacion VARCHAR(120) NOT NULL,
  fecha DATE NOT NULL DEFAULT CURRENT_DATE,
  estado_seguimiento VARCHAR(30) NOT NULL DEFAULT 'Abierta'
    CHECK (estado_seguimiento IN ('Abierta', 'En revisión', 'Resuelta', 'Cerrada'))
);

CREATE TABLE historial_incidencias (
  id_auditoria BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_incidencia INTEGER
    REFERENCES incidencias(id_incidencia) ON DELETE SET NULL,
  id_usuario INTEGER NOT NULL
    REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
  id_categoria INTEGER NOT NULL
    REFERENCES categorias_incidencias(id_categoria) ON DELETE RESTRICT,
  estado_anterior VARCHAR(30),
  estado_nuevo VARCHAR(30),
  operacion VARCHAR(10) NOT NULL
    CHECK (operacion IN ('INSERT', 'UPDATE', 'DELETE')),
  fecha_cambio TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_asistencias_seccion_fecha
  ON asistencias (id_seccion, fecha DESC);

CREATE INDEX idx_incidencias_estado_fecha
  ON incidencias (estado_seguimiento, fecha DESC);

CREATE INDEX idx_historial_incidencias_incidencia_fecha
  ON historial_incidencias (id_incidencia, fecha_cambio DESC);
