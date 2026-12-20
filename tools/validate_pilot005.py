"""Reproduce the external Professor 005 interoperability audit in an isolated profile.

The academic pilot is supplied separately and never bundled into the application
or public Git repository. Usage from repository root:
  python -m tools.validate_pilot005 --package PATH --output PATH
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtGui import QFont
from docx import Document
from sputnik.academic import Academy
from sputnik.storage import Store
from sputnik.study import Library
from sputnik.theory import content, objectives, search, study_blocks
from sputnik.bibliography import bibliography
from sputnik.reader import Reader, Grid, Illustration, BIBLIOGRAPHY
from sputnik.app import STYLE
from sputnik.study_dialogs import Export
from sputnik.word import build, save, CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
CATS = CATEGORIES[:5]
PREFIX = "SPUTNIK_FIX03_PILOTO005"


def audit(package, output):
    output.mkdir(parents=True, exist_ok=True)
    package_hash = hashlib.sha256(package.read_bytes()).hexdigest()
    app = QApplication.instance() or QApplication([])
    app.setFont(QFont("Segoe UI", 10))
    with TemporaryDirectory(prefix="sputnik-pilot005-") as temp:
        store = Store(Path(temp) / "isolated.sqlite3")
        academy = Academy(store)
        official = ROOT / "examples/block02/SPUTNIK_CURRICULO_A1_v1.1.sputnik"
        academy.import_files([official])
        academy.visit("a1-official-l01")
        course = academy.entries("course")
        progress = academy.stats()
        assert len(course) == 155 and progress["planned"] == 32 and progress["visited"] == 1
        result = academy.import_files([package])[0]
        assert result["result"] == "imported" and len(result["added"]) == 58
        assert academy.import_files([package])[0]["result"] == "unchanged"
        lib = Library(academy, "demo")
        assert len(lib.rows) == 58
        snapshot = academy.entries("demo")
        lesson = lib.rows["demo-prof005-leccion"]
        ids = [lesson["id"]]
        sections = lib.sub(lesson, "section")
        refs = bibliography(lib, [lesson])
        assert len(refs) == 13 and len({e.key for e in refs}) == 13
        source_titles = {e.title for e in refs}
        assert source_titles == {e["title"] for e in lib.rows.values() if e["kind"] == "reference"}
        assert all(e.key[1] == 1 for e in refs)
        assert not any(e.key[0] == "literal" for e in refs)
        expected = ["нос", "сон", "ёлка", "Привет!"]
        examples = [e for e in lib.rows.values() if e["kind"] == "block" and e["data"].get("type") == "example"]
        assert len(examples) == 4
        for e in examples:
            f = list(content(lib, e))
            d = e["data"]
            assert f.count(("ru", d["ru"])) == f.count(("es", d["es"])) == 1
            if "text_ru_stressed" in d:
                assert ("stress", d["text_ru_stressed"]) in f
            if "transcription" in d:
                assert ("phon", d["transcription"]) in f
        assert {e["data"]["ru"] for e in examples} == set(expected)
        assert list(objectives(lib, lesson)) == lesson["data"]["objectives"]
        assert len(study_blocks(lib, sections[0])) == 4
        totals = {q: len(search(lib, lesson, q)) for q in ["Привет", "нос", "сон", "ёлка"]}
        assert totals == {"Привет": 6, "нос": 10, "сон": 5, "ёлка": 3}
        for q, n in totals.items():
            hits = list(search(lib, lesson, q))
            assert len(hits) == n and all(lib.rows[x.target]["kind"] == "block" for x in hits)
        for q in ["Грамота.ру", "https://", "R13 ·", "demo-prof005"]:
            assert not len(search(lib, lesson, q)), q

        r = Reader(lib, lesson)
        r.setStyleSheet(STYLE + r.styleSheet())
        r.resize(1080, 680)
        r.show()
        def settle():
            for _ in range(5):
                app.processEvents()
        def capture(name):
            settle()
            assert r.grab().save(str(output / (PREFIX + "_" + name + ".png")))
        capture("01_FICHA")
        assert all(r.toPlainText().count(v) == 1 for v in objectives(lib, lesson))
        assert not any(t in r.toPlainText() for t in source_titles)
        r.open(sections[0]["id"])
        capture("02_TEORIA_TABLA")
        assert len(r.paper.findChildren(Grid)) == 1
        assert not any(t in r.toPlainText() for t in source_titles)
        assert not any(v in r.toPlainText() for v in objectives(lib, lesson))
        r.open("demo-prof005-s03-b04")
        capture("03_ILUSTRACION")
        assert len(r.paper.findChildren(Illustration)) == 1
        r.open("demo-prof005-s04-b03")
        capture("04_EJEMPLO_ACENTO")
        assert "Привет!" in r.strings and "Приве́т!" in r.strings
        target = r.target
        r.tree.setCurrentItem(r.bibliography_item)
        capture("05_BIBLIOGRAFIA")
        assert r.showing_bibliography and r.target == target and not r.star.isEnabled()
        assert len(r.paper.findChildren(QLabel, "bibliographyEntry")) == 13
        assert all(r.strings.count(t) == 1 for t in source_titles)
        r.resize(510, 335)
        capture("06_BIBLIOGRAFIA_COMPACTA")
        assert r.width() <= 510 and r.height() <= 335 and r.area.width() >= 220
        assert r.area.horizontalScrollBar().maximum() == 0
        r.prev.click()
        assert r.target == target and not r.showing_bibliography
        for q, n in totals.items():
            r.query.setText(q)
            r.find()
            settle()
            assert len(r.hits) == n and r.active is not None
            assert not r.showing_bibliography
            assert r.width() <= 510 and r.area.width() >= 220
        r.resize(1080, 680)
        r.query.setText("Привет")
        r.find()
        capture("07_BUSQUEDA")
        dialog = Export(r)
        dialog.show()
        settle()
        assert not dialog.checks["Bibliografía"].isChecked() and dialog.cats == ["Teoría"]
        assert dialog.grab().save(str(output / (PREFIX + "_08_EXPORTACION.png")))
        dialog.reject()
        r.close()
        settle()

        # Same selections, with/without optional references. Solutions are
        # explicitly selected in both specimens, not by default in the dialog.
        plain = output / (PREFIX + "_WORD_SIN_BIBLIOGRAFIA.docx")
        with_bib = output / (PREFIX + "_WORD_CON_BIBLIOGRAFIA.docx")
        save(lib, ids, {plain: CATS, with_bib: (*CATS, "Bibliografía")}, replace=True)
        a, b = Document(plain), Document(with_bib)
        aa, bb = [p.text for p in a.paragraphs], [p.text for p in b.paragraphs]
        assert not any(t in aa for t in source_titles)
        assert not any("demo-prof005" in v for v in aa + bb)
        assert bb.count("Bibliografía") == 1
        cut = bb.index("Bibliografía")
        assert bb[:cut-1] == aa and bb[cut-1] == ""
        assert cut > bb.index("Soluciones de tests")
        assert all(bb.count(t) == 1 and bb.index(t) > cut for t in source_titles)
        assert len(a.tables) == len(b.tables) == 2 and len(a.inline_shapes) == len(b.inline_shapes) == 1
        actual_tables = [[[c.text for c in row.cells] for row in t.rows] for t in a.tables]
        expected_tables = [[e["data"]["headers"], *e["data"]["rows"]] for sec in sections
                           for e in study_blocks(lib, sec) if e["data"]["type"] == "table"]
        assert actual_tables == expected_tables
        theory = aa[:aa.index("Ejercicios")]
        assert all(theory.count(v) == 1 for v in objectives(lib, lesson))
        assert all(theory.count(e["data"]["ru"]) == 1 for e in examples)
        assert "Приве́т!" in theory and "[nos]" in theory
        assert all(p["data"]["text"] in theory for sec in sections for p in study_blocks(lib, sec)
                   if "text" in p["data"])
        assert not any(rel.is_external for rel in a.part.rels.values())
        links = {u for e in refs for u in e.links}
        assert links == {rel.target_ref for rel in b.part.rels.values() if rel.is_external}
        for path in (plain, with_bib):
            with ZipFile(path) as z:
                assert z.testzip() is None
        isolated = Path(temp) / "bibliografia.docx"
        save(lib, ids, {isolated: ["Bibliografía"]})
        assert all(t in [p.text for p in Document(isolated).paragraphs] for t in source_titles)
        assert not Document(isolated).tables
        assert academy.entries("course") == course and academy.stats() == progress
        assert academy.entries("demo") == snapshot
        assert store.db.execute("PRAGMA user_version").fetchone()[0] == 3
        assert hashlib.sha256(package.read_bytes()).hexdigest() == package_hash
        store.close()
        print(json.dumps({"package_sha256": package_hash, "entities": 58, "curriculum_entities": 155,
                          "bibliography": len(refs), "distinct_links": len(links), "search": totals,
                          "word_paragraphs_without": len(aa), "word_paragraphs_with": len(bb),
                          "tables": 2, "images": 1, "progress_unchanged": True, "schema": 3},
                         ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    audit(args.package.resolve(), args.output.resolve())
