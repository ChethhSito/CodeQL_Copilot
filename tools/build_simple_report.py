from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


FONT = "Times New Roman"
GREEN = "5B9E45"
LIGHT_GREEN = "EDF5E9"
GRAY = "D9D9D9"


def set_run(run, size=12, bold=False, italic=False, color="000000", name=FONT):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def clear_paragraph(paragraph):
    for run in list(paragraph.runs):
        paragraph._p.remove(run._r)


def remove_body_after(doc: Document, paragraph_index: int):
    body = doc._element.body
    anchor = doc.paragraphs[paragraph_index]._p
    remove = False
    for child in list(body):
        if remove and child.tag != qn("w:sectPr"):
            body.remove(child)
        if child is anchor:
            remove = True


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:color"), GRAY)


def add_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=13, bold=True)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, size=14 if level == 1 else 12, bold=True)
    return p


def add_body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Inches(0.49) if indent else None
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    set_run(r, size=12)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.18)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run("• ")
        set_run(r, size=12)
        r = p.add_run(item)
        set_run(r, size=12)


def add_figure(doc, image_path: Path, caption: str, width: float, alt: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    picture = p.add_run().add_picture(str(image_path), width=Inches(width))
    picture._inline.docPr.set("descr", alt)
    picture._inline.docPr.set("title", caption)
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(8)
    r = c.add_run(caption)
    set_run(r, size=10, italic=True)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    set_repeat_header(table.rows[0])
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Inches(widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell)
        set_cell_shading(cell, GREEN)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(header)
        set_run(r, size=10.5, bold=True, color="FFFFFF")
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(values):
            cell = cells[i]
            cell.width = Inches(widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if row_index % 2:
                set_cell_shading(cell, LIGHT_GREEN)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 or len(str(value)) > 18 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(value))
            set_run(r, size=10.5)
    after = doc.add_paragraph()
    after.paragraph_format.space_after = Pt(2)
    return table


def ensure_image_alt(doc):
    descriptions = [
        "Logotipo de la Universidad Ricardo Palma",
        "Captura de evidencia del proyecto CodeQL y Copilot Autofix",
    ]
    for index, inline in enumerate(doc.inline_shapes):
        doc_pr = inline._inline.docPr
        if not doc_pr.get("descr"):
            doc_pr.set("descr", descriptions[0] if index == 0 else descriptions[1])
        if not doc_pr.get("title"):
            doc_pr.set("title", "Logotipo institucional" if index == 0 else "Evidencia del proyecto")


def build(reference: Path, output: Path, screenshots_dir: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(reference, output)
    doc = Document(output)

    # Mantener la portada y el salto de sección; reemplazar el tema del trabajo.
    cover_title = doc.paragraphs[13]
    clear_paragraph(cover_title)
    cover_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cover_title.add_run("CodeQL y Copilot Autofix")
    set_run(r, size=14)

    # El párrafo 29 contiene el salto que inicia la sección del informe.
    remove_body_after(doc, 29)

    add_title(doc, "Detección y corrección de vulnerabilidades con CodeQL y Copilot Autofix")

    add_heading(doc, "Resumen", 1)
    add_body(doc, (
        "Este informe presenta el desarrollo del trabajo final sobre CodeQL y Copilot Autofix, integrado con Semgrep en GitHub Actions. "
        "El laboratorio se preparó con vulnerabilidades intencionales para observar cómo las herramientas detectan una consulta SQL construida con entrada externa, el uso de eval y la falta de límite de solicitudes. "
        "CodeQL y Semgrep publicaron seis alertas iniciales, que correspondían a tres problemas únicos porque varias reglas señalaron el mismo código. "
        "Copilot Autofix propuso parametrizar la consulta SQL. Después de revisar el cambio, corregir las pruebas y agregar un límite de treinta solicitudes por minuto, el pull request terminó con cuatro verificaciones aprobadas. "
        "El análisis final cerró las alertas de SQL injection y rate limiting. Las alertas relacionadas con eval permanecieron abiertas por diseño y el endpoint quedó deshabilitado por defecto."
    ))

    add_heading(doc, "1. Introducción", 1)
    add_body(doc, (
        "Las vulnerabilidades pueden incorporarse durante el desarrollo cuando una aplicación usa directamente datos recibidos del usuario. "
        "El análisis estático permite revisar esas relaciones sin ejecutar un ataque. En este proyecto se usó CodeQL para seguir el recorrido de los datos dentro de una aplicación JavaScript y Semgrep para comprobar patrones definidos en reglas locales."
    ))
    add_body(doc, (
        "El trabajo se realizó en un repositorio público y en un entorno controlado. La aplicación escucha solo en 127.0.0.1 y contiene casos inseguros preparados para la clase. "
        "La demostración se centró en el proceso completo: detectar la vulnerabilidad, solicitar una propuesta de Copilot Autofix, revisar el pull request, ejecutar pruebas y repetir el análisis."
    ))

    add_heading(doc, "2. Objetivo", 1)
    add_body(doc, (
        "Implementar un flujo de análisis estático con CodeQL y Semgrep, generar una corrección asistida para una alerta compatible y comprobar mediante pruebas y un nuevo escaneo que el cambio reduce los riesgos identificados."
    ))

    add_heading(doc, "3. Herramientas utilizadas", 1)
    add_heading(doc, "3.1. CodeQL", 2)
    add_body(doc, (
        "CodeQL transforma el programa en una base de datos consultable. Sus reglas pueden relacionar una fuente de entrada, los pasos por los que pasa el dato y la operación sensible que lo recibe. "
        "El proyecto activó las consultas de seguridad ampliadas y agregó una consulta QL propia para localizar llamadas a eval."
    ))
    add_heading(doc, "3.2. Copilot Autofix", 2)
    add_body(doc, (
        "Copilot Autofix usa el contexto de una alerta compatible para explicar el problema y proponer un cambio. La propuesta no se acepta automáticamente: el equipo debe revisar el diff, ejecutar las pruebas y confirmar el resultado con otro análisis."
    ))
    add_heading(doc, "3.3. Semgrep y GitHub Actions", 2)
    add_body(doc, (
        "Semgrep ejecutó dos reglas locales: una para SQL concatenado y otra para eval. GitHub Actions ejecutó CodeQL, Semgrep y las pruebas cada vez que se enviaron cambios o se actualizó el pull request. "
        "Los resultados de ambas herramientas se publicaron en la sección Code scanning."
    ))

    add_heading(doc, "4. Detección inicial", 1)
    add_body(doc, (
        "La primera ejecución produjo seis alertas abiertas. CodeQL informó SQL injection, code injection, falta de rate limiting y el hallazgo de la consulta QL propia. Semgrep informó SQL concatenado y eval. "
        "La cantidad no representa seis vulnerabilidades distintas: las reglas se superponen y señalan tres problemas únicos."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 115123.png",
        "Figura 1. Seis alertas iniciales en Code scanning.",
        4.55,
        "Lista inicial de seis alertas de CodeQL y Semgrep en GitHub Code scanning",
    )

    add_heading(doc, "4.1. Alerta de SQL injection", 2)
    add_body(doc, (
        "La alerta Database query built from user-controlled sources se originó en el endpoint de productos. El valor req.query.category se incorporaba mediante concatenación al texto SQL y luego se enviaba a pool.query. "
        "Un valor preparado por un usuario podía modificar la estructura de la consulta."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 125950.png",
        "Figura 2. Alerta de CodeQL para la consulta construida con entrada externa.",
        5.35,
        "Detalle de la alerta de SQL injection detectada por CodeQL",
    )

    add_heading(doc, "4.2. Recorrido de datos", 2)
    add_body(doc, (
        "CodeQL mostró cinco pasos en el archivo app.js. La fuente era req.query.category, el dato se guardaba en category, participaba en la construcción de sql y terminaba en pool.query. "
        "Esta evidencia explica por qué el problema no era solo una coincidencia de texto."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 130028.png",
        "Figura 3. Inicio del recorrido desde req.query.category.",
        6.15,
        "Primeros pasos del recorrido de datos desde la entrada HTTP",
    )
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 130040.png",
        "Figura 4. Final del recorrido en pool.query.",
        6.15,
        "Último paso del recorrido de datos en la llamada pool.query",
    )

    add_heading(doc, "5. Corrección con Copilot Autofix", 1)
    add_body(doc, (
        "Desde la alerta se seleccionó Generate fix. Copilot Autofix propuso reemplazar la concatenación por el marcador $1 y enviar category como arreglo de parámetros. "
        "Así, la instrucción SQL permanece separada del valor externo y PostgreSQL interpreta el contenido como un dato."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 130339.png",
        "Figura 5. Diferencia entre el código vulnerable y la propuesta de Autofix.",
        6.15,
        "Diff de Copilot Autofix que reemplaza SQL concatenado por una consulta parametrizada",
    )
    add_body(doc, (
        "El cambio propuesto conservó el filtro de productos y no agregó dependencias. La consulta final usa WHERE category = $1 y la llamada se ejecuta como pool.query(sql, [category])."
    ))

    add_heading(doc, "6. Validación en el pull request", 1)
    add_body(doc, (
        "GitHub creó la rama alert-autofix-5 y un pull request en borrador. La explicación de Autofix quedó registrada junto con el commit, lo que permitió revisar el origen del cambio antes de fusionarlo."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 130541.png",
        "Figura 6. Pull request creado a partir de la propuesta de Autofix.",
        6.15,
        "Pull request de Copilot Autofix con la propuesta de corrección",
    )

    add_heading(doc, "6.1. Errores encontrados durante la revisión", 2)
    add_body(doc, (
        "La primera validación no quedó en verde. Una prueba antigua esperaba encontrar el texto de ataque dentro de la consulta, comportamiento que ya no debía ocurrir. "
        "Después de actualizar la prueba, CodeQL detectó una segunda debilidad: el endpoint que consultaba la base de datos no tenía límite de solicitudes."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 131635.png",
        "Figura 7. CodeQL bloqueó el pull request por una alerta adicional.",
        6.15,
        "Pull request con una verificación fallida por falta de rate limiting",
    )

    add_heading(doc, "6.2. Control adicional y verificación final", 2)
    add_body(doc, (
        "El grupo incorporó express-rate-limit con una ventana de un minuto y un máximo de treinta solicitudes. También se agregó una prueba de seguridad para confirmar que pool.query recibe la consulta y el arreglo de parámetros por separado. "
        "Después de estos cambios se aprobaron las dos pruebas funcionales, la prueba de seguridad y los cuatro checks del pull request."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 132051.png",
        "Figura 8. Cuatro verificaciones aprobadas antes de fusionar.",
        5.85,
        "Pull request con CodeQL y Semgrep aprobados y sin conflictos",
    )

    add_heading(doc, "7. Resultados finales", 1)
    add_body(doc, (
        "Después de fusionar el pull request, GitHub cerró como corregidas las alertas de SQL injection, SQL concatenado y falta de rate limiting. "
        "Las tres alertas relacionadas con eval permanecieron abiertas para demostrar la consulta personalizada y la coincidencia entre herramientas. El endpoint de eval está deshabilitado por defecto."
    ))
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 140715.png",
        "Figura 9. Tres alertas cerradas como corregidas.",
        6.15,
        "Lista de alertas de SQL injection y rate limiting cerradas como corregidas",
    )
    add_figure(
        doc,
        screenshots_dir / "Screenshot 2026-11-25 140735.png",
        "Figura 10. Alertas de eval que permanecen abiertas por diseño.",
        6.15,
        "Tres alertas de eval abiertas para la demostración académica",
    )

    add_table(doc, ["Indicador", "Resultado"], [
        ["Alertas iniciales", "6 alertas y 3 problemas únicos"],
        ["Alertas corregidas", "3"],
        ["Alertas abiertas por diseño", "3 relacionadas con eval"],
        ["Pruebas", "2 funcionales y 1 de seguridad aprobadas"],
        ["npm audit", "0 vulnerabilidades reportadas"],
        ["CodeQL", "96 s iniciales y 93 s finales"],
        ["Semgrep", "38 s iniciales y 25 s finales"],
    ], [2.35, 4.05])

    add_body(doc, (
        "Repositorio del proyecto: https://github.com/ChethhSito/CodeQL_Copilot. Pull request de la corrección: https://github.com/ChethhSito/CodeQL_Copilot/pull/1."
    ), indent=False)

    doc.add_page_break()
    add_heading(doc, "8. Comparación entre CodeQL y Semgrep", 1)
    add_table(doc, ["Criterio", "CodeQL", "Semgrep"], [
        ["Modelo", "Base de datos semántica y consultas QL", "Patrones estructurales en YAML"],
        ["Recorrido de datos", "Muestra fuente, propagación y sumidero", "La regla local fue sintáctica"],
        ["Consulta del grupo", "DangerousEval.ql", "Dos reglas en semgrep.yml"],
        ["Corrección asistida", "Compatible con Copilot Autofix", "No se usó Autofix"],
        ["Resultado observado", "Mayor contexto", "Menor duración en este laboratorio"],
    ], [1.35, 2.55, 2.5])
    add_body(doc, (
        "Semgrep terminó más rápido en las dos mediciones y fue suficiente para detectar los patrones definidos por el grupo. CodeQL tardó más, pero mostró el recorrido de la entrada externa y detectó la falta de rate limiting sin una regla local adicional. "
        "Los resultados apoyan el uso conjunto de ambas herramientas."
    ))

    add_heading(doc, "9. Limitaciones", 1)
    add_bullets(doc, [
        "El laboratorio contiene pocos archivos y vulnerabilidades intencionales; sus tiempos no representan un benchmark general.",
        "Varias reglas pueden producir alertas sobre el mismo problema, por lo que el total debe revisarse antes de presentar conclusiones.",
        "Copilot Autofix no está disponible para todas las alertas y sus cambios siempre requieren revisión y pruebas.",
        "El caso de eval se conservó solo para la demostración y no debe habilitarse en un entorno público.",
    ])

    add_heading(doc, "10. Conclusiones", 1)
    add_body(doc, (
        "El proyecto cumplió el objetivo de implementar CodeQL, una consulta QL propia, Copilot Autofix y Semgrep dentro de un flujo reproducible. "
        "La detección inicial mostró seis alertas asociadas a tres problemas únicos. Autofix preparó una corrección válida para la consulta SQL y la revisión del pull request permitió identificar una prueba incompatible y una segunda debilidad relacionada con el límite de solicitudes."
    ))
    add_body(doc, (
        "La validación final confirmó que la consulta parametrizada, el rate limiter y las pruebas funcionaban correctamente. CodeQL aportó el recorrido de datos y un hallazgo adicional; Semgrep proporcionó comprobaciones rápidas basadas en reglas locales. "
        "La experiencia demuestra que la corrección asistida reduce trabajo manual, pero la decisión de aceptar el cambio sigue siendo responsabilidad del equipo."
    ))

    add_heading(doc, "Referencias", 1)
    references = [
        "GitHub. (s. f.). CodeQL code scanning. https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-code-scanning",
        "GitHub. (s. f.). Autofix for code scanning. https://docs.github.com/en/code-security/concepts/code-scanning/autofix-for-code-scanning",
        "GitHub. (s. f.). Custom CodeQL queries. https://docs.github.com/en/code-security/code-scanning/creating-an-advanced-setup-for-code-scanning/customizing-your-advanced-setup-for-code-scanning",
        "CodeQL. (s. f.). Database query built from user-controlled sources. https://codeql.github.com/codeql-query-help/javascript/js-sql-injection/",
        "CodeQL. (s. f.). Missing rate limiting. https://codeql.github.com/codeql-query-help/javascript/js-missing-rate-limiting/",
        "Semgrep. (s. f.). Sample CI configurations. https://semgrep.dev/docs/semgrep-ci/sample-ci-configs",
        "MITRE. (s. f.). CWE 89 SQL Injection. https://cwe.mitre.org/data/definitions/89.html",
        "MITRE. (s. f.). CWE 95 Eval Injection. https://cwe.mitre.org/data/definitions/95.html",
    ]
    for ref in references:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.45)
        p.paragraph_format.first_line_indent = Inches(-0.45)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(ref)
        set_run(r, size=11)

    ensure_image_alt(doc)
    doc.core_properties.title = "Detección y corrección de vulnerabilidades con CodeQL y Copilot Autofix"
    doc.core_properties.subject = "Trabajo final del Grupo 3"
    doc.core_properties.keywords = "CodeQL, Copilot Autofix, Semgrep, SAST"
    doc.save(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--screenshots", required=True)
    args = parser.parse_args()
    build(Path(args.reference), Path(args.output), Path(args.screenshots))


if __name__ == "__main__":
    main()
