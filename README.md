# Sistema de Escritorio GRACI

Sistema de escritorio para la gestion de asistencia, comunicacion y reporte de incidencias de infraestructura con apoyo de clasificacion de texto para el **Colegio Luisa Caceres de Arismendi** (Paraguana, estado Falcon, Venezuela).

## Alcance de la Fase 1
- Interfaz grafica en **PyQt6** navegable y funcional con datos ficticios en memoria (`datos/`).
- Sin conexion activa a PostgreSQL ni entrenamiento real del modelo de IA en esta fase.
- Sin acceso remoto ni mensajeria interna; la difusion por WhatsApp se realizara copiando textos generados manualmente.

## Requisitos previos en Windows
- Python 3.11 o superior (probado en Python 3.13.2).
- Dependencias listadas en `requirements.txt`.

## Instalacion y ejecucion en Windows (PowerShell o CMD)
1. Abrir una terminal en la carpeta del proyecto (`Graci`).
2. Instalar las dependencias de la Fase 1 (o todas las del archivo `requirements.txt`):
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. Ejecutar el sistema:
   ```powershell
   python main.py
   ```

## Ejecucion desde el paquete Windows (.exe)
1. Abrir la carpeta `dist\GRACI\`.
2. Hacer doble clic en `GRACI.exe` (o ejecutar `.\dist\GRACI\GRACI.exe` desde PowerShell).
3. No se requiere Python instalado ni consola para usar la version empaquetada.

## Empaquetado (PyInstaller en modo carpeta)
```powershell
python -m PyInstaller --noconfirm --clean graci.spec
```

## Usuarios ficticios de prueba (Fase 1)
- **Coordinador:** `coordinador@luisacaceres.edu.ve` / `DemoCoord2026!`
- **Personal administrativo:** `administracion@luisacaceres.edu.ve` / `DemoAdmin2026!`
- **Docente:** `docente@luisacaceres.edu.ve` / `DemoDocente2026!`
- **Cuenta suspendida (prueba de error):** `suspendido@luisacaceres.edu.ve` / `DemoSusp2026!`
- **Solicitud pendiente (prueba de aprobacion):** `valeria.chirinos@luisacaceres.edu.ve` / `DemoPend2026!`

## Estado de avance
Consultar el archivo `AVANCES.md` en la raiz del proyecto para el registro detallado por etapa.
