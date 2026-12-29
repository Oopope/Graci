"""Módulo de clasificación simulada de incidencias para la Fase 1."""

from dataclasses import dataclass

from datos.modelos import CATEGORIAS_INCIDENCIA


@dataclass(frozen=True)
class SugerenciaCategoria:
    """Resultado de la clasificación simulada rotulada como sugerencia de ejemplo."""

    categoria: str
    confianza_porcentaje: int
    etiqueta_origen: str = "Sugerencia de ejemplo"
    palabras_detectadas: tuple[str, ...] = ()


class ClasificadorIncidenciasSimulado:
    """Clasificador heurístico en memoria para prototipar la revisión humana en Fase 1."""

    _REGLAS: tuple[tuple[str, tuple[str, ...]], ...] = (
        (
            "Electricidad",
            (
                "luz",
                "lámpara",
                "lampara",
                "bombillo",
                "tomacorriente",
                "enchufe",
                "cable",
                "interruptor",
                "breaker",
                "eléctric",
                "electric",
                "cortocircuito",
                "apagón",
                "apagon",
                "ventilador",
                "aire acondicionado",
            ),
        ),
        (
            "Agua y plomería",
            (
                "agua",
                "fuga",
                "tubería",
                "tuberia",
                "lavamanos",
                "baño",
                "bano",
                "poceta",
                "inodoro",
                "llave",
                "grifo",
                "tanque",
                "bomba",
                "desagüe",
                "desague",
                "plomería",
                "plomeria",
                "gotea",
            ),
        ),
        (
            "Mobiliario",
            (
                "silla",
                "mesa",
                "pupitre",
                "escritorio",
                "pizarra",
                "estante",
                "archivo",
                "armario",
                "cartelera",
                "banco",
                "mobiliario",
                "pata rota",
            ),
        ),
        (
            "Infraestructura física",
            (
                "techo",
                "pared",
                "piso",
                "puerta",
                "ventana",
                "vidrio",
                "cerradura",
                "candado",
                "filtración",
                "filtracion",
                "grieta",
                "portón",
                "porton",
                "cerca",
                "escalera",
                "reja",
                "pintura",
            ),
        ),
    )

    def sugerir(self, descripcion: str, ubicacion: str = "") -> SugerenciaCategoria:
        """Devuelve una categoría provisional y porcentaje de confianza simulado."""
        texto = f"{descripcion} {ubicacion}".strip().lower()
        if not texto:
            return SugerenciaCategoria(
                categoria=CATEGORIAS_INCIDENCIA[-1],
                confianza_porcentaje=50,
                palabras_detectadas=(),
            )

        mejor_categoria = "Otros"
        mejores_coincidencias: list[str] = []

        for categoria, palabras in self._REGLAS:
            if categoria not in CATEGORIAS_INCIDENCIA:
                continue
            halladas = [p for p in palabras if p in texto]
            if len(halladas) > len(mejores_coincidencias):
                mejor_categoria = categoria
                mejores_coincidencias = halladas

        if not mejores_coincidencias:
            return SugerenciaCategoria(
                categoria="Otros",
                confianza_porcentaje=58,
                palabras_detectadas=(),
            )

        confianza = min(95, 76 + len(mejores_coincidencias) * 6)
        return SugerenciaCategoria(
            categoria=mejor_categoria,
            confianza_porcentaje=confianza,
            palabras_detectadas=tuple(mejores_coincidencias[:4]),
        )
