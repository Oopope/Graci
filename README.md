# Sistema de Escritorio GRACI

Sistema de escritorio local (sin necesidad de internet) para la gestión de asistencia escolar, comunicación institucional, reporte de incidencias de infraestructura con sugerencia de categoría mediante IA (TF-IDF), exportación de reportes en PDF y respaldo de base de datos, desarrollado para el **Colegio Luisa Cáceres de Arismendi** (Paraguaná, estado Falcón, Venezuela).

## Requisitos
- **Sistema operativo:** Windows 10 o Windows 11.
- **Python:** 3.13 (`3.13.x`).
- **Base de datos:** PostgreSQL 19 (con `psql`, `pg_dump` y `pg_restore` disponibles localmente).
- **Dependencias Python:** listadas con versiones fijas en `requirements.txt` (`PyQt6`, `PyQt6-Charts`, `QtAwesome`, `psycopg[binary]`, `scikit-learn`, `pandas`, `joblib`, `reportlab`, `bcrypt`, `pillow`, `python-dotenv`, `PyInstaller`, `pytest`, `pytest-qt`).

## Instalación paso a paso en Windows
1. Abrir **PowerShell** en la carpeta raíz del proyecto (`Graci`).
2. (Opcional recomendado) Crear y activar un entorno virtual con Python 3.13:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Instalar las dependencias del proyecto:
   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```
4. Verificar que el servicio de PostgreSQL 19 esté iniciado en Windows.

## Creación de la base de datos `graci_app` en UTF-8
Desde PowerShell (con `PostgreSQL 19` en el `PATH` o usando la ruta completa a `psql.exe`), establecer codificación UTF-8, crear la base `graci_app` y cargar el esquema `Database/schema_graci.sql`:

```powershell
$env:PGCLIENTENCODING = "UTF8"
psql -U postgres -h localhost -c "CREATE DATABASE graci_app ENCODING 'UTF8';"
psql -U postgres -h localhost -d graci_app -v ON_ERROR_STOP=1 -f "Database\schema_graci.sql"
```

> Es indispensable cargar `Database\schema_graci.sql` en **UTF-8** para conservar correctamente las restricciones y textos con tildes (`Mañana`, `Miércoles`, `En revisión`).

## Configuración de `%LOCALAPPDATA%\GRACI\.env`
Al abrir la aplicación por primera vez se crea automáticamente el archivo de plantilla en `%LOCALAPPDATA%\GRACI\.env` (si no existe) con esta estructura:

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=graci_app
DB_USER=postgres
DB_PASSWORD=
```

Abrir `%LOCALAPPDATA%\GRACI\.env` en un editor de texto y completar `DB_PASSWORD` (y los demás valores si cambian en su equipo) con las credenciales locales del servidor PostgreSQL. Nunca almacene credenciales dentro de la carpeta del proyecto.

## Ejecución y primer Coordinador
1. Iniciar el sistema desde la raíz del proyecto:
   ```powershell
   python main.py
   ```
   (Si compiló la versión empaquetada con `python -m PyInstaller --noconfirm --clean graci.spec`, también puede abrir `dist\GRACI\GRACI.exe`).
2. Si la tabla `usuarios` de `graci_app` está vacía, la pantalla de acceso mostrará automáticamente el formulario **Configuración inicial — Primer Coordinador**.
3. Completar nombre completo, cédula (`V-` o `E-`), correo, especialidad y contraseña segura. Al finalizar, el sistema guardará la cuenta y mostrará en pantalla un **código de recuperación de un solo uso** para el Coordinador; guárdelo en un lugar seguro.
4. Las cuentas nuevas creadas desde la pestaña **Registro** quedan en estado **Pendiente** hasta que el Coordinador las apruebe y les asigne rol en **Usuarios y permisos**.

## Registro de avances
Consultar `AVANCES.md` en la raíz del proyecto.
