"""Static RC1 Word output. Answer fields are read only for explicit solution categories."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from .theory import content, TYPES
from .paths import BASE

CATEGORIES = (
    "Teoría",
    "Ejercicios",
    "Soluciones de ejercicios",
    "Tests",
    "Soluciones de tests",
    "Apuntes personales",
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
    if section and category not in (CATEGORIES[0], CATEGORIES[5]):
        return []
    if category == CATEGORIES[0]:
        return [
            (s, lib.sub(s, "block"))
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


def provenance(doc, lib, e):
    doc.add_paragraph(
        f'{e["id"]} · r{e["revision"]}   /   {lib.origins[e["id"]]}', "Caption"
    )


def render(doc, lib, e):
    for style, value in content(lib, e):
        if style == "title":
            if e["kind"] == "block":
                doc.add_heading(TYPES[e["data"]["type"]] + "  ·  " + value, 3)
            elif e["kind"] == "section":
                doc.add_heading(value, 2)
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
                    shape._inline.docPr.set(
                        "descr", d.get("description", value["title"])
                    )
            else:
                doc.add_paragraph("Audio WAV · sin reproducción")
            doc.add_paragraph(
                " · ".join(
                    filter(
                        None,
                        [
                            value["title"],
                            d.get("description"),
                            d["source"],
                            d["license"],
                        ],
                    )
                ),
                "Caption",
            )
            provenance(doc, lib, value)
        elif style == "link":
            doc.add_paragraph(f'Ver {value["title"]} · {value["id"]}', "Caption")
        elif style == "item":
            doc.add_paragraph(value, "List Bullet")
        elif style in ("ru", "stress", "heading"):
            r = doc.add_paragraph().add_run(value)
            r.bold = True
            r.font.size = Pt(14)
            r.font.color.rgb = RGBColor.from_string("386D59")
        else:
            doc.add_paragraph(
                value, "Caption" if style in ("ref", "phon", "missing") else "Normal"
            )
    provenance(doc, lib, e)


def activity(doc, lib, e, solutions):
    d = e["data"]
    doc.add_heading(e["title"], 3)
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
    provenance(doc, lib, e)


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
    for name, size, color in [
        ("Normal", 11, "142D40"),
        ("Heading 1", 21, "142D40"),
        ("Heading 2", 17, "A33D32"),
        ("Heading 3", 13, "386D59"),
        ("Caption", 9, "49616E"),
    ]:
        f = doc.styles[name].font
        f.name = "Calibri"
        f.size = Pt(size)
        f.color.rgb = RGBColor.from_string(color)
    if lib.scope == "demo":
        doc.add_paragraph("DEMOSTRACIÓN TÉCNICA  /  Sin valor académico", "Caption")
    count = 0
    for category in categories:
        first = True
        for lesson in lib.lessons:
            if lesson["id"] not in ids:
                continue
            material = groups(lib, lesson, category, section)
            if not material:
                continue
            if first:
                doc.add_heading(category, 0)
                first = False
            count += 1
            doc.add_paragraph(
                "   /   ".join(x["title"] for x in lib.path(lesson)[:-1]), "Caption"
            )
            doc.add_heading(lesson["title"], 1)
            if category == "Teoría":
                render(doc, lib, lesson)
                for sec, blocks in material:
                    render(doc, lib, sec)
                    for block in blocks:
                        render(doc, lib, block)
            elif category == "Apuntes personales":
                for r in material:
                    doc.add_heading(r["title"], 2)
                    doc.add_paragraph(
                        f'{r["target"]} · r{r["revision"]} · {r["modified"]} · {lib.status(r)}',
                        "Caption",
                    )
                    doc.add_paragraph(r["note"])
            else:
                provenance(doc, lib, lesson)
                for test, items in material:
                    if test:
                        doc.add_heading(test["title"], 2)
                        provenance(doc, lib, test)
                    for x in items:
                        activity(doc, lib, x, category.startswith("Soluciones"))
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
