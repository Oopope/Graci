# Registro de avances

## 2026-12-27 — Estado inicial

### Hecho
- Base de datos documentada en el repositorio (diccionarios y explicación).
- `consultas_BD.sql`: datos de prueba, índice y trigger de auditoría de incidencias.
- `schema.sql`: reconstrucción de las tablas del repositorio. Probado junto con `consultas_BD.sql` en PostgreSQL 16 sobre una base vacía.
- Análisis del anteproyecto y prompt para la interfaz (`PROMPT_GEMINI.md`).

### Pendiente
- [ ] Unificar el modelo de datos del repositorio con el del anteproyecto
- [x] Interfaz gráfica en PyQt6 (Fase 1 navegable en memoria; pendiente conexión real con PostgreSQL, IA entrenada y PDF)
- [ ] Usuarios, inicio de sesión y permisos
- [ ] Datos escolares
- [ ] Asistencia
- [ ] Comunicación
- [ ] Incidencias
- [ ] Datos de entrenamiento y clasificador
- [ ] Reportes PDF y respaldo
- [ ] Pruebas funcionales y evaluación del clasificador

## Plantilla para cada avance
### AAAA-MM-DD — Título
- Qué se hizo:
- Archivos:
- Cómo probarlo:
- Qué se probó:
- Errores conocidos:
- Siguiente paso:

---

## 2026-12-28 — Etapa 2: Base gráfica, tema, animaciones, inicio de sesión y ventana principal

### Qué se hizo
- Se movió `Cosas/AVANCES.md` a la raíz del proyecto (`AVANCES.md`), dejando una sola copia dentro del repositorio.
- Se comparó `Database/schema.sql` con los `CREATE TABLE` del commit `b333d96` (sin modificar `Database/`):
  - Ambos definen exactamente las mismas 11 tablas (`rol`, `usuario`, `estudiante`, `docente`, `seccion`, `matricula`, `asistencia`, `horario`, `actividad`, `aviso`, `incidencia`) y columnas, usando `INTEGER` en `schema.sql` frente a `INT` en `b333d96` (equivalentes en PostgreSQL).
  - `schema.sql` agrega `DEFAULT TRUE` en `usuario.activo` y `estudiante.activo`, mientras que `b333d96` los declara `BOOLEAN NOT NULL` sin valor por defecto.
  - `b333d96` declara `PRIMARY KEY`, `CONSTRAINT fk_...` y `CONSTRAINT uq_asistencia_dia` al final de cada tabla con nombres explícitos; `schema.sql` usa `PRIMARY KEY` y `REFERENCES tabla` en línea (sin columna explícita ni nombre explícito de restricción) y `UNIQUE (id_estudiante, id_seccion, fecha)` sin nombre explícito en `asistencia`.
  - Ninguno de los dos incluye `auditoria_incidencia`, `idx_incidencia_estado_fecha`, `registrar_cambio_incidencia()` ni `trg_auditoria_incidencia`, ya que esos objetos están en `Database/consultas_BD.sql`.
- Se instalaron las dependencias de interfaz y pruebas de Fase 1 (`PyQt6==6.12.2`, `PyQt6-Charts==6.12.1`, `QtAwesome==1.4.2`, `pytest==9.2.0`, `pytest-qt==4.5.0`) y se creó `requirements.txt` con versiones fijas.
- Se implementó el tema único `ui/tema.qss` y el módulo centralizado de animaciones `ui/animaciones.py` (`QPropertyAnimation` y `QEasingCurve` entre 160 y 220 ms).
- Se creó la capa base en memoria (`datos/modelos.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`) con roles (`Coordinador`, `Personal administrativo`, `Docente`), constantes configurables (categorías provisionales, estados, grados de 1.º a 6.º) y usuarios ficticios de prueba.
- Se implementaron los componentes `BarraLateral` (menú plegable con indicador animado) y `NotificacionToast`, además de `LoginVista` (mostrar/ocultar clave, validación y errores) y `VentanaPrincipal` (barra superior, menú filtrado por rol, cierre de sesión y vistas de respaldo para módulos de Etapas 3 a 5).

### Archivos
- Creados: `main.py`, `requirements.txt`, `README.md`, `datos/__init__.py`, `datos/modelos.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/__init__.py`, `ui/tema.qss`, `ui/animaciones.py`, `ui/componentes/__init__.py`, `ui/componentes/barra_lateral.py`, `ui/componentes/notificacion.py`, `ui/vistas/__init__.py`, `ui/vistas/login_vista.py`, `ui/vistas/ventana_principal.py`.
- Movido: `Cosas/AVANCES.md` -> `AVANCES.md`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- Ejecutar `python main.py` desde la raíz de `Graci`.
- Probar errores de login (vacío, clave inválida, cuenta suspendida), mostrar/ocultar contraseña, ingreso con cada rol, plegado del menú lateral, navegación entre opciones y cierre de sesión.

### Qué se probó
- Se ejecutó `python main.py` en Windows; la aplicación inició y se mantuvo en ejecución sin errores en salida estándar ni de error.
- Se ejecutó una verificación automatizada sobre `QApplication` validando: mensajes de error de login, alternancia de `EchoMode` al mostrar/ocultar contraseña, bloqueo de cuenta suspendida, ingreso y módulos visibles por cada rol (`Coordinador`, `Personal administrativo`, `Docente`), cambio de pantalla, plegado del menú lateral y regreso al login al cerrar sesión.

### Errores conocidos
- Los módulos de Panel, Usuarios y permisos, Datos escolares, Asistencia, Comunicación, Incidencias y Reportes y respaldo muestran aún vistas informativas de respaldo con notificación simulada (se implementarán entre las Etapas 3 y 5).
- No existe conexión a PostgreSQL ni modelo de IA entrenado en esta Fase 1; todo opera con datos ficticios en memoria.
- Sigue pendiente la unificación del esquema SQL de `Database/` con el modelo definitivo del sistema.

### Siguiente paso
- Etapa 3: implementar `Panel`, `Usuarios y permisos` y `Datos escolares` con `QTableView`, `QAbstractTableModel`, `QSortFilterProxyModel` y `PyQt6-Charts`.

---

## 2026-12-28 — Etapa 3: Panel, Usuarios y permisos, y Datos escolares

### Qué se hizo
- Se amplió la capa de datos en memoria (`datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/modelos_tabla.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`) con modelos y repositorios para Panel, Usuarios, Estudiantes (1.º a 6.º grado con cédula o cédula escolar), Docentes, Secciones y Matrícula.
- Se crearon los componentes reutilizables:
  - `ui/componentes/delegado_estado.py`: etiquetas visuales de estado con icono QtAwesome, texto y color.
  - `ui/componentes/tabla_base.py`: `QTableView` con `ModeloTablaRegistros` (`QAbstractTableModel`), `ProxyTablaFiltrable` (`QSortFilterProxyModel`), búsqueda en vivo, filtros desplegables, ordenamiento, filas alternas y mensaje de estado vacío.
  - `ui/componentes/tarjeta_metrica.py`: tarjetas interactivas del Panel con animación de hover y navegación por teclado/clic.
  - `ui/componentes/dialogo_base.py`: diálogos modales con aparición animada y validación inline.
- Se implementaron las vistas:
  - `ui/vistas/panel_vista.py`: 4 tarjetas métricas (asistencia de hoy, ausentes, incidencias pendientes, avisos), gráfico semanal de barras con `PyQt6-Charts` y tabla de incidencias recientes.
  - `ui/vistas/usuarios_vista.py` (solo Coordinador): tabla con filtros por rol/estado, alta, edición y suspensión/reactivación de cuentas en memoria.
  - `ui/vistas/datos_escolares_vista.py`: pestañas de Estudiantes, Docentes y Secciones con matrícula; creación/edición para Coordinador y Personal administrativo, y modo consulta restringido a sus secciones/estudiantes para Docentes.
- Se actualizaron `ui/tema.qss`, `ui/vistas/ventana_principal.py` y `main.py` manteniendo el almacén en memoria compartido.

### Archivos
- Creados: `datos/datos_ejemplo.py`, `datos/modelos_tabla.py`, `ui/componentes/delegado_estado.py`, `ui/componentes/tabla_base.py`, `ui/componentes/tarjeta_metrica.py`, `ui/componentes/dialogo_base.py`, `ui/vistas/panel_vista.py`, `ui/vistas/usuarios_vista.py`, `ui/vistas/datos_escolares_vista.py`.
- Modificados: `datos/modelos.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/tema.qss`, `ui/vistas/ventana_principal.py`, `main.py`, `AVANCES.md`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- Ejecutar `python main.py` desde la raíz de `Graci`.
- Ingresar como `Coordinador` para probar tarjetas y gráfico del Panel, búsqueda/filtros en tablas, creación/edición/suspensión en `Usuarios y permisos` y alta/edición/matrícula en `Datos escolares`.
- Ingresar como `Personal administrativo` (sin `Usuarios y permisos`, con edición en `Datos escolares`) y como `Docente` (solo consulta de sus secciones y estudiantes en `Datos escolares`).

### Qué se probó
- Arranque de `python main.py` sin errores en salida estándar ni de error (`MAIN_RUNNING_OK`).
- Verificación automatizada en `QApplication` (`ALL_STAGE3_CHECKS_OK`): conteo y vista vacía al filtrar en `PanelVista`, creación de usuario y bloqueo de autosuspensión en `UsuariosVista`, creación y matrícula de estudiante en `DatosEscolaresVista`, y verificación de modo solo lectura y filtrado de secciones (`2` secciones asignadas) al iniciar sesión como `Docente`.

### Errores conocidos
- Las pantallas de Asistencia, Comunicación, Incidencias y Reportes y respaldo continúan con vistas informativas de respaldo hasta las Etapas 4 y 5.
- Todos los cambios en usuarios, estudiantes, docentes, secciones y matrícula viven en memoria durante la ejecución de Fase 1 (sin persistencia en PostgreSQL todavía).

### Siguiente paso
- Etapa 4: implementar las pantallas de **Asistencia** (registro por sección/fecha e historial) y **Comunicación** (horarios, actividades, avisos y generador de texto para WhatsApp con vista previa y botón Copiar).

---

## 2026-12-28 — Etapa 4: Asistencia y Comunicación

### Qué se hizo
- Se ampliaron los modelos, datos ficticios iniciales, contratos y repositorios en memoria (`datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`) para cubrir registros diarios e historial de asistencia, horarios, actividades escolares y avisos institucionales, conectando también la asistencia de hoy y los avisos publicados con las tarjetas del Panel.
- Se agregó `ModeloTablaAsistencia` en `datos/modelos_tabla.py` y `DelegadoComboEstadoAsistencia` en `ui/componentes/delegado_estado.py` (incluyendo estados `Publicado` y `Borrador`) para capturar asistencia ágilmente en tabla sin bloquear la interfaz.
- Se implementó `ui/vistas/asistencia_vista.py` con pestañas de **Registro diario** (selector de sección filtrado para docentes, selector de fecha, botón `Todos Presente`, edición directa de estado `Presente`/`Ausente`/`Retardo`/`Justificado` y observación, resumen en vivo y guardado en memoria) e **Historial** (filtros por sección, estado, fecha y búsqueda).
- Se implementó `ui/vistas/comunicacion_vista.py` con pestañas de **Horarios**, **Actividades** y **Avisos y WhatsApp** (altas/ediciones en memoria, generador de texto plano formateado para WhatsApp con vista previa editable y botón **Copiar** al portapapeles sin envío automático).
- Se integraron ambas vistas en `ui/vistas/ventana_principal.py`.

### Archivos
- Creados: `ui/vistas/asistencia_vista.py`, `ui/vistas/comunicacion_vista.py`.
- Modificados: `datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/modelos_tabla.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/componentes/delegado_estado.py`, `ui/vistas/ventana_principal.py`, `AVANCES.md`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- Ejecutar `python main.py` desde la raíz de `Graci`.
- Entrar como `Docente` o `Coordinador`, ir a **Asistencia**, elegir sección y fecha, cambiar estados/observaciones y guardar; luego revisar la pestaña **Historial** y volver al **Panel** para ver los totales actualizados.
- Ir a **Comunicación**, revisar/crear un horario, actividad o aviso, generar la vista previa para WhatsApp y pulsar **Copiar**.

### Qué se probó
- Arranque de `python main.py` sin errores (`MAIN_RUNNING_OK`).
- Verificación automatizada en `QApplication` (`ALL_STAGE4_CHECKS_OK`): restricción de secciones para `Docente` en `AsistenciaVista`, edición de estado/observación y guardado en historial; carga de tablas y generación/copia al portapapeles en `ComunicacionVista`; y actualización de la tarjeta de avisos publicados en `PanelVista`.

### Errores conocidos
- Las pantallas de **Incidencias** y **Reportes y respaldo** continúan con vistas informativas de respaldo hasta la Etapa 5.
- Jornadas y Justificativos quedan pendientes conforme al alcance definido.
- Todos los datos y la copia de avisos operan únicamente en memoria en esta Fase 1.

### Siguiente paso
- Etapa 5: implementar **Incidencias** (con `ia/clasificador.py` simulado), **Reportes y respaldo** (vista previa y acciones simuladas) y la batería de pruebas en `tests/` con `pytest` y `pytest-qt`.

---

## 2026-12-29 — Etapa 5: Incidencias, Reportes y respaldo (simulados) y pruebas

### Qué se hizo
- Se implementó `ia/clasificador.py` (`ClasificadorIncidenciasSimulado` y `SugerenciaCategoria`) con sugerencias heurísticas en memoria rotuladas explícitamente en pantalla como **Sugerencia de ejemplo** y porcentaje de confianza simulado.
- Se ampliaron `datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/repositorio_base.py` y `datos/repositorios_memoria.py` con `CambioIncidencia`, `RepositorioIncidenciasMemoria` (registro, actualización e historial de auditoría en memoria) y `RepositorioReportesMemoria` (vista previa filtrable de asistencia, incidencias y matrícula, más registro de respaldos simulados solo para Coordinador).
- Se agregó el estado `Simulado` en `ui/componentes/delegado_estado.py`.
- Se implementó `ui/vistas/incidencias_vista.py` con tabla filtrable por categoría/estado/búsqueda, formulario (descripción, ubicación, fecha, estado), botón **Sugerir categoría** con acciones **Confirmar** o **Corregir**, e **Historial de cambios** completo o por incidencia seleccionada.
- Se implementó `ui/vistas/reportes_vista.py` con filtros por tipo de reporte, sección y rango de fechas, vista previa en `QTableView`, botones **Exportar PDF (simulado)** y **Crear respaldo (simulado)** (solo visible para Coordinador; Docente restringido a asistencia de sus secciones sin respaldo).
- Se integraron ambas vistas en `ui/vistas/ventana_principal.py`, completando las 9 pantallas de la Fase 1.
- Se crearon las pruebas automatizadas en `tests/test_login_navegacion.py` y `tests/test_modulos.py` con `pytest` y `pytest-qt`.

### Archivos
- Creados: `ia/__init__.py`, `ia/clasificador.py`, `ui/vistas/incidencias_vista.py`, `ui/vistas/reportes_vista.py`, `tests/__init__.py`, `tests/test_login_navegacion.py`, `tests/test_modulos.py`.
- Modificados: `datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/componentes/delegado_estado.py`, `ui/vistas/ventana_principal.py`, `AVANCES.md`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- Ejecutar `python main.py` para abrir la aplicación completa y recorrer todas las pantallas según cada rol (`Coordinador`, `Personal administrativo` y `Docente`).
- Ejecutar `python -m pytest -v` para correr la suite automatizada de interfaz gráfica.

### Qué se probó
- `python main.py` arrancó y permaneció activo sin errores en salida estándar ni de error (`MAIN_RUNNING_OK`).
- `python -m pytest -v` ejecutó 6 pruebas con resultado `6 passed` en 3.40s (`tests/test_login_navegacion.py` y `tests/test_modulos.py`), verificando: validaciones de login, mostrar/ocultar clave, bloqueo de cuenta suspendida, permisos de menú por rol, plegado lateral, filtrado y estado vacío en `Panel`, alta de usuarios y datos escolares, edición y guardado de `Asistencia`, generación y copia manual de texto WhatsApp en `Comunicación`, sugerencia simulada e historial en `Incidencias`, y permisos/vista previa simulada en `Reportes`.
- Escaneo de archivos `.py`, `.qss`, `.md` y `.txt` confirmando cero emojis en el proyecto (`EMOJIS: []`).

### Errores conocidos
- Todos los módulos operan en memoria en esta Fase 1: no hay persistencia en PostgreSQL aún.
- La clasificación de incidencias (`ia/clasificador.py`) es simulada por palabras clave ("Sugerencia de ejemplo"), sin modelo TF-IDF/scikit-learn entrenado todavía.
- La exportación a PDF (ReportLab) y la creación de respaldos son simuladas en esta fase y están señaladas en pantalla como tales.
- Sigue pendiente unificar el modelo SQL de `Database/` con el del anteproyecto e implementar la Fase 2 (conexión a PostgreSQL, `bcrypt`, ReportLab real y entrenamiento/evaluación del clasificador).

### Siguiente paso
- Fase 2: unificar el esquema SQL de `Database/`, implementar repositorios conectados a PostgreSQL (`psycopg`), autenticación con `bcrypt`, exportación real de PDF con `ReportLab` y entrenamiento/evaluación del clasificador con `scikit-learn`.

---

## 2026-12-29 — Rediseño visual, acceso con aprobación/recuperación offline y empaquetado PyInstaller

### Qué se hizo
- **Logotipo y recursos (`assets/`):** a partir del logo oficial se generaron `assets/logo_original.png`, `assets/logo_transparente.png`, `assets/logo_libro.png` (recorte del libro y lápiz para el menú lateral) y `assets/graci.ico` multi-resolución (16 a 256 px). Se creó `datos/rutas.py` para resolver recursos tanto en desarrollo como en PyInstaller (`sys._MEIPASS`) y dirigir datos del usuario fuera de la carpeta del programa (`QStandardPaths.AppLocalDataLocation`).
- **Rediseño visual (`ui/tema.qss` y vistas):** se aplicó el nuevo diseño inspirado en `referencia.png` con los colores del logo (`#103058` azul marino y `#0E7888` verde azulado): fondo exterior `#EBF3FA`, área principal blanca redondeada, barra lateral oscura estrecha (`#141922`) con logo en recuadro crema, indicador activo y tooltips; barra superior con buscador rápido funcional, menú funcional de pendientes y píldora de usuario con iniciales (sin fotos); Panel con tarjeta azul y gráfico de línea suave con área (`QSplineSeries` + `QAreaSeries`), selector `5D`/`15D`/`Mes` y etiqueta flotante en el punto máximo, 3 tarjetas pastel (lila, verde, crema), tabla limpia con iniciales/etiquetas redondeadas/filtros en píldora y tarjeta oscura `"Generar aviso para WhatsApp"`. Estilo unificado en todas las pantallas y diálogos.
- **Seguridad `bcrypt`, registro y recuperación offline:** se reemplazó el almacenamiento de contraseñas en texto plano en `AlmacenMemoria` por hashes `bcrypt` (`hashes_clave`, `hashes_clave_temporal` y `hashes_codigos_coord`). Se añadieron pestañas de **Registro** (crea cuenta en estado `Pendiente`, sin acceso hasta aprobación y asignación de rol por el Coordinador) y **Recuperación** offline (generación de contraseña temporal con cambio obligatorio al entrar para usuarios, y código de un solo uso para el Coordinador desde `Usuarios y permisos`).
- **Empaquetado (`graci.spec` y `requirements.txt`):** se instaló y fijó `PyInstaller==6.22.3` (junto con `pillow==10.4.0` y `bcrypt==4.3.0` en uso activo) y se configuró `graci.spec` en modo carpeta (`onedir`), sin consola, con `assets/graci.ico`, `ui/tema.qss`, `assets/` y fuentes de `qtawesome`.

### Archivos
- Creados: `assets/logo_original.png`, `assets/logo_transparente.png`, `assets/logo_libro.png`, `assets/graci.ico`, `datos/rutas.py`, `graci.spec`.
- Modificados: `requirements.txt`, `README.md`, `main.py`, `datos/modelos.py`, `datos/datos_ejemplo.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/tema.qss`, `ui/componentes/barra_lateral.py`, `ui/componentes/delegado_estado.py`, `ui/componentes/tabla_base.py`, `ui/componentes/tarjeta_metrica.py`, `ui/vistas/login_vista.py`, `ui/vistas/ventana_principal.py`, `ui/vistas/panel_vista.py`, `ui/vistas/usuarios_vista.py`, `ui/vistas/datos_escolares_vista.py`, `ui/vistas/asistencia_vista.py`, `ui/vistas/comunicacion_vista.py`, `ui/vistas/incidencias_vista.py`, `ui/vistas/reportes_vista.py`, `tests/test_login_navegacion.py`, `tests/test_modulos.py`, `AVANCES.md`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- En desarrollo: `python main.py` y `python -m pytest -v`.
- En versión empaquetada: abrir `dist\GRACI\GRACI.exe`.
- Para probar registro, aprobación, clave temporal y código único del Coordinador en la misma sesión en memoria, iniciar con el Coordinador, probar las acciones en `Usuarios y permisos` y usar `Cerrar sesión` (sin cerrar la ventana del programa).

### Qué se probó
- `python -m pytest -v`: `8 passed` en 6.45s (`tests/test_login_navegacion.py` y `tests/test_modulos.py`), cubriendo login, bloqueo de cuentas suspendidas y pendientes, solicitud de registro y aprobación por Coordinador, hash `bcrypt`, clave temporal con cambio obligatorio, código único del Coordinador (invalidado tras su uso), permisos por rol, gráfico suave, tablas y módulos.
- `python -m PyInstaller --noconfirm --clean graci.spec`: compilación exitosa en `dist\GRACI\GRACI.exe`, verificando presencia de `tema.qss`, `assets/` y fuentes de `qtawesome` dentro de `_internal\`.
- Se ejecutó `dist\GRACI\GRACI.exe` directamente: el proceso inició sin consola y permaneció activo sin cerrarse (`EXE_RUNNING_OK`).
- Escaneo de archivos fuente confirmando cero emojis (`EMOJIS: []`).

### Errores conocidos
- Todos los datos siguen en memoria durante esta Fase 1: al cerrar la ventana (tanto en `python main.py` como en `GRACI.exe`), las cuentas nuevas, aprobaciones, claves temporales y códigos generados vuelven a su estado inicial.
- La clasificación de incidencias (`ia/clasificador.py`), exportación a PDF y respaldos siguen simulados en Fase 1.

### Siguiente paso
- Fase 2: conectar repositorios a PostgreSQL (`psycopg`), unificar el esquema SQL de `Database/`, implementar exportación real con `ReportLab` y entrenar/evaluación del clasificador con `scikit-learn`.

---

## 2026-12-29 — Corrección de cierre silencioso al iniciar sesión (QtCharts en Panel)

### Qué se hizo
- Se corrigió una violación de acceso en C++ dentro de `_TarjetaGraficoSuave` (`ui/vistas/panel_vista.py`): `QSplineSeries` y `QAreaSeries` se creaban localmente sin padre ni persistencia y se destruían con `removeAllSeries()` al dibujar o cambiar de rango (`5D`/`15D`/`Mes`), provocando que el proceso se cerrara silenciosamente al abrir `VentanaPrincipal` tras iniciar sesión.
- Se movió la creación de `QSplineSeries`, `QAreaSeries`, `QCategoryAxis` y `QValueAxis` al constructor con `self._chart` como padre, actualizando únicamente sus puntos y categorías en `_dibujar_serie()` con `.replace(...)`.
- Se añadió prueba de regresión visible en `tests/test_modulos.py` (`ventana.show()` + cambio de rangos `15D`/`Mes`/`5D`) y se recompiló `dist/GRACI/GRACI.exe`.

### Archivos
- Modificados: `ui/vistas/panel_vista.py`, `tests/test_modulos.py`, `AVANCES.md`.
- Recompilado: `dist/GRACI/GRACI.exe`.
- Sin modificar: `Database/*`.

### Cómo probarlo
- Ejecutar `python main.py` o `dist\GRACI\GRACI.exe`, iniciar sesión con cualquiera de las cuentas activas, cambiar los rangos `5D` / `15D` / `Mes` del gráfico y recorrer todas las pantallas del menú.

### Qué se probó
- Prueba en vivo sobre `ControladorAplicacion` (`FULL_LIVE_GUI_WALKTHROUGH_OK`): inicio de sesión con `Coordinador`, `Personal administrativo` y `Docente`, cambio de rangos `15D`/`Mes`/`5D`, expansión/contracción de menú lateral, transición por todos los módulos, buscador rápido y cierre de sesión sin fallos.
- `python -m pytest -v`: `8 passed` en 5.83s.
- Recompilación con `python -m PyInstaller --noconfirm --clean graci.spec` y arranque directo de `dist\GRACI\GRACI.exe` (`EXE_RUNNING_OK`).

### Errores conocidos
- Todos los datos siguen en memoria durante esta Fase 1.

### Siguiente paso
- Fase 2: conectar repositorios a PostgreSQL (`psycopg`), unificar el esquema SQL de `Database/`, implementar exportación real con `ReportLab` y entrenar/evaluar el clasificador con `scikit-learn`.

---

## 2026-12-29 — Ajuste pantalla de acceso a pantalla completa
- Qué se hizo: se eliminó la tarjeta exterior con sombra/márgenes/bordes redondeados y la lista de correos de prueba en `ui/vistas/login_vista.py` y `ui/tema.qss`; panel azul y blanco ocupan toda la ventana con formulario centrado (`maxWidth=500`) sin marco en Iniciar sesión, Registro y Recuperación.
- Archivos: `ui/vistas/login_vista.py`, `ui/tema.qss`, `tests/test_login_navegacion.py`, `AVANCES.md`.
- Qué se probó: `python -m pytest tests/test_login_navegacion.py -v` (`4 passed`).
- Siguiente paso: Fase 2 (PostgreSQL, ReportLab y clasificador scikit-learn).

---

## 2026-12-29 — Esquema PostgreSQL definitivo (`Database/schema_graci.sql`)
- Qué se hizo: se creó `Database/schema_graci.sql` con las 12 tablas alineadas a la app (`usuarios` con estado, cambio obligatorio y hash de recuperación, `estudiantes`, `docentes`, `secciones`, `matriculas`, `asistencias`, `horarios`, `actividades`, `avisos`, `categorias_incidencias`, `incidencias`, `historial_incidencias`), claves foráneas, restricciones e índices.
- Archivos: `Database/schema_graci.sql`, `AVANCES.md` (sin tocar otros archivos de `Database/`).
- Qué se probó: pendiente de ejecución; `psql` solicitó contraseña (`fe_sendauth: no password supplied`).
- Siguiente paso: probar `schema_graci.sql` en `graci_prueba` y conectar repositorios PostgreSQL en Fase 2.

---

## 2026-12-29 — Conexión PostgreSQL para acceso y usuarios (`graci_app`)
- Qué se hizo: se conectaron inicio de sesión, registro pendiente, recuperación offline, creación del primer Coordinador (mostrando su código único) y `Usuarios y permisos` a PostgreSQL (`datos/bd.py`, `datos/repositorios_postgres.py`) con consultas parametrizadas, `bcrypt` y plantilla en `%LOCALAPPDATA%\GRACI\.env` sin cuentas demo en la app; los demás módulos siguen en memoria.
- Archivos: `datos/bd.py`, `datos/repositorios_postgres.py`, `datos/rutas.py`, `datos/repositorio_base.py`, `datos/repositorios_memoria.py`, `ui/vistas/login_vista.py`, `ui/vistas/usuarios_vista.py`, `ui/vistas/ventana_principal.py`, `main.py`, `tests/test_login_navegacion.py`, `AVANCES.md`.
- Qué se probó: `python -m pytest -v` (`9 passed` en 12.79s) y creación de `%LOCALAPPDATA%\GRACI\.env`.
- Siguiente paso: configurar `DB_PASSWORD` en `.env` y conectar los módulos restantes a PostgreSQL.

---

## 2026-12-29 — Conexión PostgreSQL de Datos escolares y ajustes de indicadores
- Qué se hizo: se implementó `RepositorioEscolarPostgres` en `datos/repositorios_postgres.py` (estudiantes, docentes, secciones y matrículas) conectado en `main.py` y `VentanaPrincipal`; el indicador superior ahora distingue `Conectado a PostgreSQL` vs `Datos en memoria` por pantalla, se quitaron menciones a `Fase 1` y en `Reportes` se muestra `PDF y respaldo todavía no disponibles`.
- Archivos: `datos/repositorios_postgres.py`, `main.py`, `ui/vistas/ventana_principal.py`, `ui/vistas/datos_escolares_vista.py`, `ui/vistas/reportes_vista.py`, `ui/tema.qss`, `tests/test_modulos.py`, `AVANCES.md`.
- Qué se probó: `python -m pytest -q` (`10 passed`).
- Siguiente paso: conectar Panel, Asistencia, Comunicación, Incidencias y Reportes a PostgreSQL.

---

## 2026-12-29 — Conexión PostgreSQL de Incidencias y Panel real
- Qué se hizo: se implementó `RepositorioIncidenciasPostgres` (categorías automáticas sin duplicar, incidencias e historial) conectado en `main.py`, `VentanaPrincipal` y `PanelVista` (sin incidencias de ejemplo); se ocultó `"Datos en memoria"` en las pantallas persistidas en BD (`Usuarios`, `Datos escolares`, `Incidencias`).
- Archivos: `datos/repositorios_postgres.py`, `datos/repositorios_memoria.py`, `main.py`, `ui/vistas/ventana_principal.py`, `ui/vistas/incidencias_vista.py`, `tests/test_modulos.py`, `AVANCES.md`.
- Qué se probó: `python -m pytest -q` (`10 passed`).
- Siguiente paso: conectar Asistencia, Comunicación y métricas restantes del Panel a PostgreSQL.

---

## 2026-12-29 — Clasificador TF-IDF de incidencias (`ia/`)
- Qué se hizo: se creó `ia/datos_incidencias.csv` (225 ejemplos sintéticos, 45 por categoría) y `ia/entrenar.py` (TF-IDF + comparación de Regresión Logística, SVM Lineal y Naive Bayes, guardando `ia/modelo_incidencias.joblib`); `ia/clasificador.py`, `IncidenciasVista`, `VentanaPrincipal` y `graci.spec` ahora cargan solo el modelo entrenado sin entrenar en la app ni inventar porcentajes.
- Archivos: `ia/datos_incidencias.csv`, `ia/entrenar.py`, `ia/clasificador.py`, `ia/modelo_incidencias.joblib`, `ui/vistas/incidencias_vista.py`, `ui/vistas/ventana_principal.py`, `graci.spec`, `tests/test_modulos.py`, `AVANCES.md`.
- Qué se probó: `python ia/entrenar.py` (mejor modelo: Regresión Logística, F1 macro `0.5545`, accuracy `0.5778`) y `python -m pytest -q` (`10 passed`, sin usar `graci_app`).
- Siguiente paso: ampliar datos reales de incidencias y conectar Asistencia y Comunicación a PostgreSQL.


---

## 2026-12-29 — Reportes PDF (ReportLab) y respaldo/restauración PostgreSQL
- Qué se hizo: se implementó `datos/reportes_pdf.py` (ReportLab con `assets/logo_transparente.png`, filtros y permisos por rol) y `datos/respaldo_pg.py` (`pg_dump` y `pg_restore` localizados en `PATH` o `PostgreSQL\*\bin`, contraseña vía `PGPASSWORD` en `env` y saneada en errores); se actualizó `ReportesVista` con exportación PDF real, respaldo y restauración con confirmación previa (solo Coordinador), y `RepositorioReportesMemoria` para consultar incidencias y matrícula desde los repositorios conectados.
- Archivos: `datos/reportes_pdf.py`, `datos/respaldo_pg.py`, `datos/repositorios_memoria.py`, `ui/vistas/reportes_vista.py`, `ui/vistas/ventana_principal.py`, `ui/componentes/tabla_base.py`, `ui/componentes/delegado_estado.py`, `graci.spec`, `AVANCES.md`.
- Qué se probó: `python -m py_compile` sobre los módulos creados y modificados; no se ejecutaron pruebas (`pytest`) ni se compiló el `.exe` por instrucción explícita.
- Siguiente paso: actualizar las pruebas de reportes en `tests/test_modulos.py`, conectar Asistencia y Comunicación a PostgreSQL y compilar el `.exe`.


---

## 2026-12-29 — Conexión PostgreSQL de Asistencia, Comunicación, Panel y Reportes
- Qué se hizo: se añadieron `RepositorioAsistenciaPostgres`, `RepositorioComunicacionPostgres` (horarios, actividades y avisos), `RepositorioPanelPostgres` y `RepositorioReportesPostgres` en `datos/repositorios_postgres.py` sin datos de ejemplo; se conectaron en `main.py` y `VentanaPrincipal` (ocultando `"Datos en memoria"` en todos los módulos conectados a BD), se quitaron series sintéticas en `PanelVista` y se actualizó el mensaje de guardado en `AsistenciaVista`.
- Archivos: `datos/modelos.py`, `datos/repositorios_postgres.py`, `ui/vistas/panel_vista.py`, `ui/vistas/asistencia_vista.py`, `ui/vistas/ventana_principal.py`, `main.py`, `AVANCES.md`.
- Qué se probó: `python -m py_compile` sobre los archivos modificados; no se ejecutó `pytest` ni se compiló el `.exe` por instrucción explícita.
- Siguiente paso: ejecutar todas las pruebas al final, actualizar los casos de `tests/test_modulos.py` que esperaban reportes simulados y compilar el `.exe`.


---

## 2026-12-29 — Corrección de restricciones UTF-8 en `graci_app` y diagnóstico de errores BD
- Qué se hizo: se detectó `psycopg.errors.CheckViolation` (`23514`) en `secciones_turno_check` (y en `horarios_dia_semana_check` e `incidencias_estado_seguimiento_check`) por codificación previa (`MaÃ±ana`, `MiÃ©rcoles`, `En revisiÃ³n`); se corrigieron las tres restricciones en `graci_app` sin borrar datos y se actualizó `datos/bd.py` (`mensaje_error_conexion`, `ruta_log_bd`) para mostrar "No hay conexión" solo en errores de conexión y registrar el resto sin contraseñas en `%LOCALAPPDATA%\GRACI\logs\graci_bd.log`.
- Archivos: `datos/bd.py`, `AVANCES.md`.
- Qué se probó: inserción de sección en `graci_app` con rollback (`OK`), clasificación de `OperationalError` vs `CheckViolation` con generación de `graci_bd.log` y `python -m py_compile datos/bd.py`; no se ejecutó `pytest` ni se compiló el `.exe`.
- Siguiente paso: ejecutar todas las pruebas al final y compilar el `.exe`.


---

## 2026-12-29 — Pruebas completas en `graci_prueba` y compilación de `GRACI.exe`
- Qué se hizo: se añadió `GRACI_DB_NAME` en `datos/bd.py` y `tests/conftest.py` (aislamiento obligatorio en `graci_prueba` y límite de tiempo por prueba), se actualizó `tests/test_modulos.py` para PDF real y se creó `tests/test_postgres_integracion.py` (acceso, usuarios, datos escolares con `Mañana`, asistencia, comunicación con `Miércoles`, incidencias con `En revisión`, clasificador, Panel, PDF y `pg_dump`/`pg_restore`).
- Qué se probó: `python -m pytest -v` (`11 passed` en `24.02s`), compilación con `python -m PyInstaller --noconfirm --clean graci.spec` y apertura verificada de `dist/GRACI/GRACI.exe` (`TITLE=GRACI — Colegio Luisa Cáceres de Arismendi`) con `ia/modelo_incidencias.joblib` empaquetado.
- No probado en esta corrida: recorrido interactivo completo dentro de la interfaz del `.exe` ya compilado (autenticación e invocación gráfica del modelo desde `GRACI.exe`), validado en código con `pytest`.
