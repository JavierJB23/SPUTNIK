"""Static RC1 Word output. Answer fields are read only for explicit solution categories."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.style import WD_STYLE_TYPE
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from .theory import content, study_blocks, mirrors_objectives, resource_caption, resource_credit
from .bibliography import bibliography
from .paths import BASE

CATEGORIES = (
    "Teoría",
    "Ejercicios",
    "Soluciones de ejercicios",
    "Tests",
    "Soluciones de tests",
    "Apuntes personales",
    "Bibliografía",
)
SUPPORTED = ("written", "single_choice")


def compatible(e):
    d = e["data"]
    return d["type"] in SUPPORTED and not any(
        d.get(k) for k in ("stimuli", "resource_ids")
    )


def groups(lib, lesson, category, section=None):
    if category not in CATEGORIES:
        raise ValueError("Categoría desconocida")
    if section and category not in (CATEGORIES[0], CATEGORIES[5], "Bibliografía"):
        return []
    if category == "Bibliografía":
        return bibliography(lib, [lesson], section)
    if category == CATEGORIES[0]:
        return [
            (s, study_blocks(lib, s))
            for s in lib.sub(lesson, "section")
            if (not section or s["id"] == section) and lib.sub(s, "block")
        ]
    if category == CATEGORIES[5]:
        return [
            r
            for r in lib.records(lesson["id"])
            if r["note"] is not None
            and (
                not section
                or (
                    r["target"] in lib.rows
                    and section in [p["id"] for p in lib.path(lib.rows[r["target"]])]
                )
            )
        ]
    if category in CATEGORIES[1:3]:
        return [(None, [e]) for e in lib.sub(lesson, "exercise") if compatible(e)]
    return [
        (t, items)
        for t, items in lib.tests(lesson)
        if all(compatible(x) for x in items)
    ]


def table(doc, values):
    # Split wide tables into consecutive column bands for print. Keep each cell once.
    for start in range(0, len(values[0]), 5):
        n = min(5, len(values[0]) - start)
        if len(values[0]) > 5:
            doc.add_paragraph(f"Columnas {start+1}–{start+n}", "Caption")
        tb = doc.add_table(rows=0, cols=n)
        tb.style = "Table Grid"
        tb.autofit = False
        for i, vals in enumerate(values):
            row = tb.add_row()
            if not i:
                row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            for cell, v in zip(row.cells, vals[start : start + n]):
                shade = OxmlElement("w:shd")
                shade.set(
                    qn("w:fill"), "142D40" if not i else "F5F2E9" if i % 2 else "FFFFFF"
                )
                cell._tc.get_or_add_tcPr().append(shade)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.space_before = Pt(4)
                run = p.add_run(v)
                run.font.size = Pt(10)
                if not i:
                    run.bold = True
                    run.font.color.rgb = RGBColor.from_string("FFFFFF")


def _callout(paragraph, fill, border):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    borders = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for k, v in (("val", "single"), ("sz", "16"), ("space", "8"), ("color", border)):
        left.set(qn("w:" + k), v)
    borders.append(left)
    ppr.append(borders)
    ppr.append(shd)


def render(doc, lib, e, section_level=2):
    if mirrors_objectives(lib, e):
        return
    t = e["data"].get("type") if e["kind"] == "block" else None
    objective_heading = False
    accents = {"rule": ("EFF5EF", "386D59"), "warning": ("FBEFEA", "A33D32"),
               "exception": ("FBEFEA", "A33D32"), "note": ("EEF3F4", "668895"),
               "example": ("FBF4E7", "D5A35B"), "summary": ("EFF5EF", "386D59")}
    for style, value in content(lib, e):
        if style == "title":
            if e["kind"] == "block":
                p = doc.add_heading(value, section_level + 1)
                if t in accents:
                    for run in p.runs:
                        run.font.color.rgb = RGBColor.from_string(accents[t][1])
            elif e["kind"] == "section":
                doc.add_heading(value, section_level)
        elif style == "table":
            table(doc, value)
        elif style == "resource":
            d = value["data"]
            if d["mime"] != "audio/wav":
                from PIL import Image
                raw = lib.blob(value)
                with Image.open(BytesIO(raw)) as im:
                    w, h = im.size
                    shape = doc.add_picture(
                        BytesIO(raw),
                        width=Cm(min(14, 16 * w / h)),
                        height=Cm(min(16, 14 * h / w)),
                    )
                    shape._inline.docPr.set("descr", d.get("description", value["title"]))
            else:
                doc.add_paragraph("Audio WAV · sin reproducción", "Caption")
            doc.add_paragraph(resource_caption(e, value), "Caption")
            # Image attribution/license is distinct from bibliographic citations.
            credit = resource_credit(value)
            if credit:
                doc.add_paragraph("Crédito y licencia del recurso · " + credit, "Caption")
        elif style == "link":
            doc.add_paragraph(f'Ver: {value["title"]}', "Caption")
        elif style == "item":
            if e["kind"] == "lesson" and not objective_heading:
                doc.add_heading("Objetivos de aprendizaje", section_level)
                objective_heading = True
            doc.add_paragraph(value, "List Bullet")
        elif style == "heading":
            p = doc.add_paragraph(value, "Sputnik Subheading")
        elif style in ("ru", "stress", "phon", "es", "class"):
            styles = {"ru": "Sputnik Russian", "stress": "Sputnik Stressed",
                      "phon": "Sputnik Phonetic", "es": "Sputnik Translation",
                      "class": "Sputnik Classification"}
            p = doc.add_paragraph(value, styles[style])
            if t == "example" and style in ("ru", "stress", "phon", "es"):
                _callout(p, *accents[t])
        else:
            p = doc.add_paragraph(value, "Caption" if style == "missing" else "Normal")
            if t in accents and style == "body":
                _callout(p, *accents[t])


def _hyperlink(paragraph, url):
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "275F78")
    props.append(color)
    under = OxmlElement("w:u")
    under.set(qn("w:val"), "single")
    props.append(under)
    run.append(props)
    node = OxmlElement("w:t")
    node.text = url
    run.append(node)
    link.append(run)
    paragraph._p.append(link)


def render_bibliography(doc, entries, has_previous):
    if has_previous:
        doc.add_page_break()
    doc.add_heading("Bibliografía", 1)
    for entry in entries:
        doc.add_heading(entry.title, 2)
        for line in entry.details:
            doc.add_paragraph(line, "Normal")
        for url in entry.links:
            _hyperlink(doc.add_paragraph(style="Sputnik Source Link"), url)
        if entry.contexts:
            doc.add_paragraph("Utilizada en: " + " · ".join(entry.contexts), "Caption")


def activity(doc, lib, e, solutions, level=3):
    d = e["data"]
    doc.add_heading(e["title"], level)
    doc.add_paragraph(d["prompt"])
    if solutions:
        if d["type"] == "written":
            answers = d["accepted"]
        else:
            answers = [
                o["text"] for o in d["options"] if o["id"] == d["correct_option_id"]
            ]
        for v in answers:
            doc.add_paragraph(v, "List Bullet")
        if isinstance(d.get("explanation"), str):
            doc.add_paragraph(d["explanation"])
    else:
        if d["type"] == "single_choice":
            for o in d["options"]:
                doc.add_paragraph(o["text"], "List Bullet")
        else:
            doc.add_paragraph("________________________________________________")


def build(lib, ids, categories=("Teoría",), section=None):
    doc = Document()
    s = doc.sections[0]
    s.page_width = Cm(21)
    s.page_height = Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.2)
    s.header.paragraphs[0].add_run().add_picture(
        str(BASE / "assets/sputnik-icon-paper.png"), width=Cm(0.9)
    )
    s.header.paragraphs[0].add_run(
        "    СПУТНИК    /    ACADEMIA DE LENGUA RUSA"
    ).bold = True
    footer = s.footer.paragraphs[0]
    footer.add_run("SPUTNIK     /     ")
    num = OxmlElement("w:fldSimple")
    num.set(qn("w:instr"), "PAGE")
    footer._p.append(num)
    for name, size, color, before, after in [
        ("Normal", 11, "142D40", 0, 7),
        ("Title", 25, "142D40", 0, 12),
        ("Heading 1", 19, "142D40", 17, 8),
        ("Heading 2", 16, "386D59", 14, 6),
        ("Heading 3", 13, "142D40", 11, 5),
        ("Heading 4", 12, "142D40", 9, 4),
        ("Caption", 9, "49616E", 4, 6),
        ("List Bullet", 11, "142D40", 0, 5),
    ]:
        st = doc.styles[name]
        f = st.font
        f.name = "Calibri"
        f.size = Pt(size)
        f.color.rgb = RGBColor.from_string(color)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.line_spacing = 1.13
        if name.startswith("Heading") or name == "Title":
            st.paragraph_format.keep_with_next = True
    for name, size, color, bold, indent, after in [
        ("Sputnik Russian", 16, "142D40", True, .3, 3),
        ("Sputnik Stressed", 16, "386D59", True, .3, 3),
        ("Sputnik Phonetic", 10, "49616E", False, .3, 3),
        ("Sputnik Translation", 11, "142D40", False, .3, 7),
        ("Sputnik Classification", 10, "A33D32", True, 0, 4),
        ("Sputnik Subheading", 13, "142D40", True, 0, 5),
        ("Sputnik Source Link", 9, "275F78", False, 0, 4),
    ]:
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor.from_string(color)
        st.font.bold = bold
        st.paragraph_format.left_indent = Cm(indent)
        st.paragraph_format.space_after = Pt(after)
        if name in ("Sputnik Subheading", "Sputnik Russian", "Sputnik Stressed"):
            st.paragraph_format.keep_with_next = True
    selected = [lesson for lesson in lib.lessons if lesson["id"] in ids]
    if not selected or any(category not in CATEGORIES for category in categories):
        raise ValueError("Selección o categoría desconocida")
    if lib.scope == "demo":
        doc.add_paragraph("DEMOSTRACIÓN TÉCNICA · Sin progreso ni publicación en el curso", "Caption")
    if len(selected) == 1:
        lesson = selected[0]
        doc.add_paragraph(lib.path(lesson)[-2]["title"], "Caption")
        doc.add_heading(lesson["title"], 0)
    else:
        doc.add_heading("Material de estudio", 0)
    count = 0
    # Regardless of the caller's ordering, bibliography is always appended once.
    for category in dict.fromkeys(categories):
        if category == "Bibliografía":
            continue
        first = True
        for lesson in selected:
            material = groups(lib, lesson, category, section)
            if not material:
                continue
            if first:
                doc.add_heading(category, 1)
                first = False
            count += 1
            if len(selected) > 1:
                doc.add_heading(lesson["title"], 2)
            depth = 2 if len(selected) == 1 else 3
            if category == "Teoría":
                render(doc, lib, lesson, depth)
                for sec, blocks in material:
                    render(doc, lib, sec, depth)
                    for block in blocks:
                        render(doc, lib, block, depth)
            elif category == "Apuntes personales":
                for r in material:
                    doc.add_heading(r["title"], depth)
                    doc.add_paragraph(" · ".join(filter(None, (r["modified"], lib.status(r)))), "Caption")
                    doc.add_paragraph(r["note"])
            else:
                for test, items in material:
                    if test:
                        doc.add_heading(test["title"], depth)
                    for x in items:
                        activity(doc, lib, x, category.startswith("Soluciones"), depth + bool(test))
    if "Bibliografía" in categories:
        entries = bibliography(lib, selected, section)
        if entries:
            render_bibliography(doc, entries, bool(count))
            count += 1
    if not count:
        raise ValueError("Sin material disponible para esta selección.")
    return doc


def save(lib, ids, jobs, section=None, replace=False):
    # Stage and reopen every document before publishing any file.
    if not jobs:
        raise ValueError("Selecciona material disponible")
    with TemporaryDirectory(dir=next(iter(jobs)).parent) as tmp:
        for path, cats in jobs.items():
            local = Path(tmp) / path.name
            build(lib, ids, cats, section).save(local)
            Document(local)
            if (
                replace is not True
                and path.exists()
                and (not replace or path not in replace)
            ):
                raise FileExistsError(path)
        for path in jobs:
            local = Path(tmp) / path.name
            if replace is True or (replace and path in replace):
                os.replace(local, path)
            else:
                with path.open("xb") as f:
                    f.write(local.read_bytes())
