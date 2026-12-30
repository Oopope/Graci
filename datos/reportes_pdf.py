"""Generación de reportes institucionales en PDF con ReportLab."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from datos.modelos import Usuario
from datos.rutas import ruta_recurso


def _texto_limpio(valor: object) -> str:
    if valor is None:
        return ""
    return escape(str(valor).strip())


def _ancho_proporcional(clave: str) -> float:
    pesos = {
        "fecha": 1.1,
        "fecha_hora": 1.4,
        "seccion": 1.3,
        "estudiante": 2.1,
        "nombres": 1.6,
        "apellidos": 1.6,
        "cedula": 1.2,
        "estado": 1.1,
        "observacion": 2.4,
        "categoria": 1.5,
        "ubicacion": 1.6,
        "descripcion": 3.0,
        "reportado_por": 1.6,
        "docente": 1.8,
    }
    return pesos.get(clave, 1.4)


def generar_pdf_reporte(
    ruta_destino: str,
    tipo_reporte: str,
    columnas: list[tuple[str, str]],
    filas: list[dict[str, object]],
    usuario: Usuario,
    filtros_texto: str = "",
) -> str:
    """Genera un documento PDF con el membrete institucional y los datos filtrados."""
    if usuario.permisos.solo_sus_secciones and tipo_reporte != "Asistencia":
        raise PermissionError(
            "Su rol solo permite exportar reportes de asistencia de sus secciones."
        )

    destino = Path(ruta_destino)
    destino.parent.mkdir(parents=True, exist_ok=True)

    tamano_pagina = landscape(letter)
    margen = 1.5 * cm
    doc = SimpleDocTemplate(
        str(destino),
        pagesize=tamano_pagina,
        leftMargin=margen,
        rightMargin=margen,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title=f"GRACI - Reporte de {tipo_reporte}",
        author=usuario.nombre,
    )

    estilos = getSampleStyleSheet()
    estilo_institucion = ParagraphStyle(
        "GraciInstitucion",
        parent=estilos["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#103058"),
        spaceAfter=2,
    )
    estilo_subtitulo = ParagraphStyle(
        "GraciSubtitulo",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#4B5563"),
    )
    estilo_titulo_reporte = ParagraphStyle(
        "GraciTituloReporte",
        parent=estilos["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#0E7888"),
        alignment=TA_RIGHT,
    )
    estilo_meta = ParagraphStyle(
        "GraciMeta",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#374151"),
        alignment=TA_RIGHT,
    )
    estilo_filtros = ParagraphStyle(
        "GraciFiltros",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1F2937"),
        alignment=TA_LEFT,
    )
    estilo_encabezado = ParagraphStyle(
        "GraciTablaHeader",
        parent=estilos["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=colors.white,
    )
    estilo_celda = ParagraphStyle(
        "GraciTablaCelda",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1F2937"),
    )

    elementos = []
    ancho_util = tamano_pagina[0] - (2 * margen)

    ruta_logo = ruta_recurso("assets", "logo_transparente.png")
    celda_logo: object = ""
    if ruta_logo.exists():
        celda_logo = Image(str(ruta_logo), width=1.9 * cm, height=1.9 * cm)

    ahora_texto = datetime.now().strftime("%d/%m/%Y %H:%M")
    bloque_izq = [
        Paragraph("Colegio Luisa Cáceres de Arismendi", estilo_institucion),
        Paragraph("Paraguaná, estado Falcón, Venezuela", estilo_subtitulo),
        Paragraph("Sistema GRACI — Gestión Escolar", estilo_subtitulo),
    ]
    bloque_der = [
        Paragraph(f"Reporte de {_texto_limpio(tipo_reporte)}", estilo_titulo_reporte),
        Paragraph(f"Generado: {_texto_limpio(ahora_texto)}", estilo_meta),
        Paragraph(
            f"Usuario: {_texto_limpio(usuario.nombre)} ({_texto_limpio(usuario.rol)})",
            estilo_meta,
        ),
    ]

    encabezado = Table(
        [[celda_logo, bloque_izq, bloque_der]],
        colWidths=[2.2 * cm, (ancho_util - 2.2 * cm) * 0.52, (ancho_util - 2.2 * cm) * 0.48],
    )
    encabezado.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.HexColor("#103058")),
            ]
        )
    )
    elementos.append(encabezado)
    elementos.append(Spacer(1, 0.35 * cm))

    resumen_filtros = filtros_texto.strip() or "Sin filtros adicionales"
    elementos.append(
        Paragraph(f"<b>Filtros aplicados:</b> {_texto_limpio(resumen_filtros)}", estilo_filtros)
    )
    elementos.append(Spacer(1, 0.3 * cm))

    if not filas or not columnas:
        elementos.append(
            Paragraph(
                "No existen registros para los filtros seleccionados.",
                estilo_filtros,
            )
        )
    else:
        total_peso = sum(_ancho_proporcional(clave) for clave, _ in columnas) or 1.0
        anchos = [
            ancho_util * (_ancho_proporcional(clave) / total_peso)
            for clave, _ in columnas
        ]

        datos_tabla: list[list[Paragraph]] = [
            [Paragraph(_texto_limpio(titulo), estilo_encabezado) for _, titulo in columnas]
        ]
        for fila in filas:
            datos_tabla.append(
                [
                    Paragraph(_texto_limpio(fila.get(clave, "")), estilo_celda)
                    for clave, _ in columnas
                ]
            )

        tabla = Table(datos_tabla, colWidths=anchos, repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#103058")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FC")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE3EC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elementos.append(tabla)
        elementos.append(Spacer(1, 0.35 * cm))
        elementos.append(
            Paragraph(f"<b>Total de registros:</b> {len(filas)}", estilo_filtros)
        )

    doc.build(elementos)
    return str(destino)
