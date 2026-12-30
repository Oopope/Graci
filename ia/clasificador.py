"""Servicio de sugerencia de categoría mediante modelo entrenado (sin entrenamiento en UI)."""

from dataclasses import dataclass
from pathlib import Path

import joblib

from datos.modelos import CATEGORIAS_INCIDENCIA
from datos.rutas import ruta_recurso


@dataclass(frozen=True)
class SugerenciaCategoria:
    """Resultado de la clasificación automática para revisión humana."""

    categoria: str
    confianza_porcentaje: int | None = None
    etiqueta_origen: str = "Sugerencia del modelo"
    nombre_modelo: str = ""
    disponible: bool = True


class ClasificadorIncidenciasModelo:
    """Carga el modelo entrenado con joblib y sugiere una categoría sin entrenar en la app."""

    def __init__(self, ruta_modelo: Path | None = None) -> None:
        self._ruta = ruta_modelo or ruta_recurso("ia", "modelo_incidencias.joblib")
        self._paquete: dict[str, object] | None = None
        self._error_carga: str | None = None
        self._cargar()

    def _cargar(self) -> None:
        if not self._ruta.exists():
            self._error_carga = (
                "No se encontró el modelo entrenado (ia/modelo_incidencias.joblib)."
            )
            return
        try:
            cargado = joblib.load(self._ruta)
            if isinstance(cargado, dict) and "pipeline" in cargado:
                self._paquete = cargado
            else:
                self._paquete = {"pipeline": cargado, "nombre_modelo": "Modelo entrenado"}
        except Exception as exc:
            self._error_carga = f"No se pudo cargar el modelo de clasificación: {exc}"

    @property
    def esta_disponible(self) -> bool:
        """Indica si el modelo entrenado se cargó correctamente."""
        return self._paquete is not None

    @property
    def error_carga(self) -> str | None:
        """Devuelve el mensaje de error si el modelo no pudo cargarse."""
        return self._error_carga

    def sugerir(self, descripcion: str, ubicacion: str = "") -> SugerenciaCategoria:
        """Predice una categoría a partir del texto; solo incluye probabilidad si es real."""
        if self._paquete is None:
            return SugerenciaCategoria(
                categoria=CATEGORIAS_INCIDENCIA[-1],
                confianza_porcentaje=None,
                etiqueta_origen="Modelo no disponible",
                nombre_modelo="",
                disponible=False,
            )

        texto = f"{descripcion} {ubicacion}".strip()
        if not texto:
            return SugerenciaCategoria(
                categoria=CATEGORIAS_INCIDENCIA[-1],
                confianza_porcentaje=None,
                etiqueta_origen="Sugerencia del modelo",
                nombre_modelo=str(self._paquete.get("nombre_modelo", "")),
                disponible=True,
            )

        pipeline = self._paquete["pipeline"]
        nombre_modelo = str(self._paquete.get("nombre_modelo", "Modelo entrenado"))
        categoria = str(pipeline.predict([texto])[0])

        confianza: int | None = None
        if hasattr(pipeline, "predict_proba"):
            probabilidades = pipeline.predict_proba([texto])[0]
            confianza = round(float(max(probabilidades)) * 100)

        return SugerenciaCategoria(
            categoria=categoria,
            confianza_porcentaje=confianza,
            etiqueta_origen=f"Sugerencia ({nombre_modelo})",
            nombre_modelo=nombre_modelo,
            disponible=True,
        )
