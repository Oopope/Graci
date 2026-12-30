"""Entrenamiento y evaluación comparativa del clasificador de incidencias."""

from pathlib import Path
import sys

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

RUTA_BASE = Path(__file__).resolve().parent.parent
if str(RUTA_BASE) not in sys.path:
    sys.path.insert(0, str(RUTA_BASE))

from datos.modelos import CATEGORIAS_INCIDENCIA  # noqa: E402

RUTA_CSV = Path(__file__).resolve().parent / "datos_incidencias.csv"
RUTA_MODELO = Path(__file__).resolve().parent / "modelo_incidencias.joblib"


def entrenar_y_guardar(
    ruta_csv: Path = RUTA_CSV,
    ruta_salida: Path = RUTA_MODELO,
) -> dict[str, object]:
    """Entrena TF-IDF con 3 clasificadores, compara en prueba y guarda el mejor."""
    df = pd.read_csv(ruta_csv, encoding="utf-8")
    df = df.dropna(subset=["descripcion", "categoria"])
    df = df[df["categoria"].isin(CATEGORIAS_INCIDENCIA)].copy()

    x = df["descripcion"].astype(str)
    y = df["categoria"].astype(str)

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    candidatos = {
        "Regresion Logistica": LogisticRegression(max_iter=1000, random_state=42),
        "SVM Lineal": LinearSVC(random_state=42),
        "Naive Bayes": MultinomialNB(),
    }

    resultados: list[dict[str, object]] = []
    mejor_nombre = ""
    mejor_pipeline: Pipeline | None = None
    mejor_f1 = -1.0
    mejor_acc = -1.0

    print(f"Dataset: {len(df)} registros ({len(x_train)} entrenamiento / {len(x_test)} prueba)")
    print("Conteo por categoria:")
    print(y.value_counts().to_string())
    print("-" * 68)

    for nombre, estimador in candidatos.items():
        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
                ("clf", estimador),
            ]
        )
        pipeline.fit(x_train, y_train)
        pred = pipeline.predict(x_test)

        acc = float(accuracy_score(y_test, pred))
        f1_macro = float(f1_score(y_test, pred, average="macro"))
        reporte = classification_report(y_test, pred, digits=4, zero_division=0)

        print(f"\nModelo: {nombre}")
        print(f"Exactitud (accuracy): {acc:.4f} | F1 macro: {f1_macro:.4f}")
        print(reporte)

        resultados.append(
            {
                "nombre": nombre,
                "accuracy": acc,
                "f1_macro": f1_macro,
            }
        )

        if (f1_macro > mejor_f1) or (f1_macro == mejor_f1 and acc > mejor_acc):
            mejor_f1 = f1_macro
            mejor_acc = acc
            mejor_nombre = nombre
            mejor_pipeline = pipeline

    assert mejor_pipeline is not None
    tiene_probabilidades = hasattr(mejor_pipeline, "predict_proba")

    paquete = {
        "pipeline": mejor_pipeline,
        "nombre_modelo": mejor_nombre,
        "tiene_probabilidades": tiene_probabilidades,
        "clases": tuple(mejor_pipeline.classes_),
        "metricas_prueba": {
            "accuracy": mejor_acc,
            "f1_macro": mejor_f1,
        },
        "comparacion": resultados,
    }
    joblib.dump(paquete, ruta_salida)
    print("=" * 68)
    print(
        f"Mejor modelo guardado en {ruta_salida.name}: {mejor_nombre} "
        f"(F1 macro={mejor_f1:.4f}, accuracy={mejor_acc:.4f}, "
        f"probabilidades={'si' if tiene_probabilidades else 'no'})"
    )
    return paquete


if __name__ == "__main__":
    entrenar_y_guardar()
