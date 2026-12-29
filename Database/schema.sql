-- Tablas reconstruidas a partir de DICCIONARIO_DE_DATOS.md (PostgreSQL)
CREATE TABLE rol (
  id_rol INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL UNIQUE,
  descripcion VARCHAR(200)
);
CREATE TABLE usuario (
  id_usuario INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_rol INTEGER NOT NULL REFERENCES rol,
  nombre VARCHAR(100) NOT NULL,
  correo VARCHAR(150) NOT NULL UNIQUE,
  contrasena_hash VARCHAR(255) NOT NULL,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE estudiante (
  id_estudiante INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  documento VARCHAR(30) NOT NULL UNIQUE,
  fecha_nacimiento DATE,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE docente (
  id_docente INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL UNIQUE REFERENCES usuario,
  especialidad VARCHAR(100)
);
CREATE TABLE seccion (
  id_seccion INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_docente INTEGER NOT NULL REFERENCES docente,
  nombre VARCHAR(80) NOT NULL,
  grado VARCHAR(30) NOT NULL,
  turno VARCHAR(20) NOT NULL
);
CREATE TABLE matricula (
  id_estudiante INTEGER NOT NULL REFERENCES estudiante,
  id_seccion INTEGER NOT NULL REFERENCES seccion,
  fecha_ingreso DATE NOT NULL,
  estado VARCHAR(20) NOT NULL,
  PRIMARY KEY (id_estudiante, id_seccion)
);
CREATE TABLE asistencia (
  id_asistencia INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_estudiante INTEGER NOT NULL REFERENCES estudiante,
  id_seccion INTEGER NOT NULL REFERENCES seccion,
  fecha DATE NOT NULL,
  estado VARCHAR(20) NOT NULL,
  observacion VARCHAR(200),
  UNIQUE (id_estudiante, id_seccion, fecha)
);
CREATE TABLE horario (
  id_horario INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_seccion INTEGER NOT NULL REFERENCES seccion,
  dia_semana VARCHAR(15) NOT NULL,
  hora_inicio TIME NOT NULL,
  hora_fin TIME NOT NULL,
  asignatura VARCHAR(80) NOT NULL
);
CREATE TABLE actividad (
  id_actividad INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_seccion INTEGER NOT NULL REFERENCES seccion,
  id_usuario INTEGER NOT NULL REFERENCES usuario,
  titulo VARCHAR(120) NOT NULL,
  descripcion TEXT,
  fecha DATE NOT NULL
);
CREATE TABLE aviso (
  id_aviso INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL REFERENCES usuario,
  titulo VARCHAR(120) NOT NULL,
  texto_generado TEXT NOT NULL,
  canal VARCHAR(30) NOT NULL,
  estado_compartir VARCHAR(20) NOT NULL
);
CREATE TABLE incidencia (
  id_incidencia INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_usuario INTEGER NOT NULL REFERENCES usuario,
  descripcion TEXT NOT NULL,
  ubicacion VARCHAR(120) NOT NULL,
  categoria VARCHAR(50) NOT NULL,
  fecha DATE NOT NULL,
  estado_seguimiento VARCHAR(30) NOT NULL
);
