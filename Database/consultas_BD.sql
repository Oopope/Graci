CREATE TABLE rol (
  id_rol INT GENERATED ALWAYS AS IDENTITY,
  nombre VARCHAR(50) NOT NULL UNIQUE,
  descripcion VARCHAR(200),
  PRIMARY KEY (id_rol)
);

CREATE TABLE usuario (
  id_usuario INT GENERATED ALWAYS AS IDENTITY,
  id_rol INT NOT NULL,
  nombre VARCHAR(100) NOT NULL,
  correo VARCHAR(150) NOT NULL UNIQUE,
  contrasena_hash VARCHAR(255) NOT NULL,
  activo BOOLEAN NOT NULL,
  PRIMARY KEY (id_usuario),
  CONSTRAINT fk_usuario_rol
    FOREIGN KEY (id_rol) REFERENCES rol(id_rol)
);

CREATE TABLE estudiante (
  id_estudiante INT GENERATED ALWAYS AS IDENTITY,
  nombre VARCHAR(100) NOT NULL,
  documento VARCHAR(30) NOT NULL UNIQUE,
  fecha_nacimiento DATE,
  activo BOOLEAN NOT NULL,
  PRIMARY KEY (id_estudiante)
);

CREATE TABLE docente (
  id_docente INT GENERATED ALWAYS AS IDENTITY,
  id_usuario INT NOT NULL UNIQUE,
  especialidad VARCHAR(100),
  PRIMARY KEY (id_docente),
  CONSTRAINT fk_docente_usuario
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE seccion (
  id_seccion INT GENERATED ALWAYS AS IDENTITY,
  id_docente INT NOT NULL,
  nombre VARCHAR(80) NOT NULL,
  grado VARCHAR(30) NOT NULL,
  turno VARCHAR(20) NOT NULL,
  PRIMARY KEY (id_seccion),
  CONSTRAINT fk_seccion_docente
    FOREIGN KEY (id_docente) REFERENCES docente(id_docente)
);

CREATE TABLE matricula (
  id_estudiante INT NOT NULL,
  id_seccion INT NOT NULL,
  fecha_ingreso DATE NOT NULL,
  estado VARCHAR(20) NOT NULL,
  PRIMARY KEY (id_estudiante, id_seccion),
  CONSTRAINT fk_matricula_estudiante
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante),
  CONSTRAINT fk_matricula_seccion
    FOREIGN KEY (id_seccion) REFERENCES seccion(id_seccion)
);

CREATE TABLE asistencia (
  id_asistencia INT GENERATED ALWAYS AS IDENTITY,
  id_estudiante INT NOT NULL,
  id_seccion INT NOT NULL,
  fecha DATE NOT NULL,
  estado VARCHAR(20) NOT NULL,
  observacion VARCHAR(200),
  PRIMARY KEY (id_asistencia),
  CONSTRAINT fk_asistencia_estudiante
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante),
  CONSTRAINT fk_asistencia_seccion
    FOREIGN KEY (id_seccion) REFERENCES seccion(id_seccion),
  CONSTRAINT uq_asistencia_dia
    UNIQUE (id_estudiante, id_seccion, fecha)
);

CREATE TABLE horario (
  id_horario INT GENERATED ALWAYS AS IDENTITY,
  id_seccion INT NOT NULL,
  dia_semana VARCHAR(15) NOT NULL,
  hora_inicio TIME NOT NULL,
  hora_fin TIME NOT NULL,
  asignatura VARCHAR(80) NOT NULL,
  PRIMARY KEY (id_horario),
  CONSTRAINT fk_horario_seccion
    FOREIGN KEY (id_seccion) REFERENCES seccion(id_seccion)
);

CREATE TABLE actividad (
  id_actividad INT GENERATED ALWAYS AS IDENTITY,
  id_seccion INT NOT NULL,
  id_usuario INT NOT NULL,
  titulo VARCHAR(120) NOT NULL,
  descripcion TEXT,
  fecha DATE NOT NULL,
  PRIMARY KEY (id_actividad),
  CONSTRAINT fk_actividad_seccion
    FOREIGN KEY (id_seccion) REFERENCES seccion(id_seccion),
  CONSTRAINT fk_actividad_usuario
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE aviso (
  id_aviso INT GENERATED ALWAYS AS IDENTITY,
  id_usuario INT NOT NULL,
  titulo VARCHAR(120) NOT NULL,
  texto_generado TEXT NOT NULL,
  canal VARCHAR(30) NOT NULL,
  estado_compartir VARCHAR(20) NOT NULL,
  PRIMARY KEY (id_aviso),
  CONSTRAINT fk_aviso_usuario
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE incidencia (
  id_incidencia INT GENERATED ALWAYS AS IDENTITY,
  id_usuario INT NOT NULL,
  descripcion TEXT NOT NULL,
  ubicacion VARCHAR(120) NOT NULL,
  categoria VARCHAR(50) NOT NULL,
  fecha DATE NOT NULL,
  estado_seguimiento VARCHAR(30) NOT NULL,
  PRIMARY KEY (id_incidencia),
  CONSTRAINT fk_incidencia_usuario
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);