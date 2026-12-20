"""BLOCK 03 integration tests. Fixtures never install in the user's profile."""

import os, sqlite3
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QLabel, QTextEdit
from PySide6.QtCore import Qt
from docx import Document
from sputnik.app import Window
from sputnik.storage import Store
from sputnik.academic import Academy, entity, manifest, backup, restore, check_db
from sputnik.exchange import write, PackageError
from sputnik.study import Library, remember, preference
from sputnik.reader import Reader, Grid, Illustration
from sputnik.study_dialogs import Note, Records, Export
from sputnik.theory import fields, search, content, TYPES, CLASSES, folded
from sputnik.word import build, save, CATEGORIES, groups
from test_block02 import published, OFF, ROOT
from test_ui import capture

D = ROOT / "examples" / "block03"
BASE = D / "01-visor.sputnik"
UPDATE = D / "02-revision.sputnik"
L = "demo-v-lesson"
S = "demo-v-first"
B = "demo-v-sample"
A = "a1-official-l01"


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    p = tmp_path_factory.mktemp("reader") / "demo.sqlite3"
    store = Store(p)
    Academy(store).import_files([BASE])
    store.close()
    return p


@pytest.fixture
def lib(source, tmp_path):
    p = tmp_path / "profile.sqlite3"
    p.write_bytes(source.read_bytes())
    s = Store(p)
    yield Library(Academy(s), "demo")
    s.close()


@pytest.fixture
def reader(app, lib):
    r = Reader(lib, lib.rows[L])
    r.resize(980, 650)
    r.show()
    app.processEvents()
    yield r
    r.close()
    r.deleteLater()
    app.processEvents()


@pytest.mark.parametrize("kind", list(TYPES))
def test_typed_block(lib, kind):
    e = next(e for e in lib.rows.values() if e["data"].get("type") == kind)
    rendered = list(content(lib, e))
    assert rendered[0][1] == e["title"]
    d = e["data"]
    if kind == "table":
        assert ("table", [d["headers"], *d["rows"]]) in rendered
    elif kind == "example":
        assert ("ru", d["ru"]) in rendered and ("es", d["es"]) in rendered
    elif kind == "list":
        assert [v for k, v in rendered if k == "item"] == d["items"]
    else:
        assert any(v == d["text"] for _, v in rendered)


@pytest.mark.parametrize(
    "q,n",
    [
        ("moscu", 151),
        ("Москва", 153),
        ("serie 9", 101),
        ("CLAVE-TEST", 0),
        ("CLAVE-PRÁCTICA", 0),
        ("contexto ausente", 0),
        ("línea 100", 40),
        ("combinantes", 1),
    ],
)
def test_search(lib, q, n):
    found = list(search(lib, lib.rows[L], q))
    assert len(found) == n
    assert all(h.target in lib.rows and h.snippet for h in found)


def test_exact_and_acute(lib):
    assert folded("Ё ё Й Ñ") != folded("Е е И N")
    from sputnik.theory import matches
    assert not list(matches("Ё ё ё", folded("е"), True))
    assert not list(matches("Е е", folded("ё"), True))
    assert [(a,b) for a,b,_ in matches("ё Ё", folded("ё"), True)] == [(0,2),(3,4)]
    assert [(a,b) for a,b,_ in matches("Москва́", folded("москва"), True)] == [(0,7)]
    assert folded("Москва́") == "москва" and folded("Moscú") == "moscu"
    assert not list(search(lib, lib.rows[L], "moscu", False))
    assert not list(search(lib, lib.rows[L], "Oriol", translations=False))
    assert list(search(lib, lib.rows[L], "Orël", transcription=False)) == []
    assert {
        v
        for x in lib.rows.values()
        if x["kind"] == "block"
        for k, v in fields(x)
        if k == "class"
    } == set(CLASSES.values())


def test_index_link_and_preferences(reader, app):
    r = reader
    r.step(1)
    assert r.section == S and r.tree.topLevelItemCount() == 44
    assert r.items[S].childCount() == 1
    r.follow(r.lib.rows["demo-v-rule"])
    assert r.target == "demo-v-rule" and r.back == [S]
    r.setting("translations", False)
    r.setting("transcription", False)
    r.font_change(2)
    assert (
        "Moscú" not in r.toPlainText()
        and "Москва́" in r.toPlainText()
        and "Muestra tipográfica" in r.toPlainText()
    )
    assert "Moskva" not in r.toPlainText() and "<b>Ё</b>" in r.toPlainText()
    r.toggle_tree()
    r2 = Reader(r.lib, r.lesson)
    assert r2.tree.isHidden() and r2.size == 19 and r2.flags() == (False, False)
    r2.close()


def test_search_navigation(reader, app):
    r = reader
    r.query.setText("Moscú")
    r.find()
    assert r.target == B
    r.hit(1)
    app.processEvents()
    assert r.target == "demo-v-long" and r.active.currentIndex().column() == 2
    r.hit(-1)
    assert r.target == B and "background-color" in r.active.text()
    r.query.setText("línea 100")
    r.find()
    assert isinstance(r.active, QTextEdit)
    assert r.active.textCursor().selectedText() == "línea 100"


def test_resources(reader, lib):
    reader.open("demo-v-media")
    assert len(reader.paper.findChildren(Illustration)) == 2
    assert "WAV" in reader.toPlainText()
    with pytest.raises(ValueError):
        lib.blob(dict(lib.rows["demo-v-jpg"]))
    lib.db.execute("UPDATE academic_blobs SET bytes=x'00'")
    lib.db.commit()
    with pytest.raises(PackageError):
        lib.blob(lib.rows["demo-v-png"])


def test_marks_notes_history(lib):
    lib.add(L, S)
    lib.add(L, S)
    lib.add(L, B, "Ё")
    assert len(lib.records(L)) == 2
    note = next(r for r in lib.records(L) if r["note"])
    lib.change(note, "Москва́")
    assert lib.records(L)[0]["note"] == "Москва́"
    lib.change(note)
    assert len(lib.records(L)) == 1
    lib.rows[S]["revision"] = 2
    assert "posterior" in lib.status(lib.records(L)[0])
    del lib.rows[S]
    assert "no disponible" in lib.status(lib.records(L)[0])


def test_revision_backup_restore(tmp_path):
    s = Store(tmp_path / "data.db")
    a = Academy(s)
    a.import_files([BASE])
    lib = Library(a, "demo")
    lib.add(L, S)
    lib.add(L, B, "Приве́т")
    remember(s.db, "prefs", {"size": 21})
    a.import_files([UPDATE])
    lib = Library(a, "demo")
    assert any(lib.status(r) for r in lib.records(L))
    assert not Library(a).lessons and not a.stats()["visited"]
    p = backup(s.db, tmp_path)
    s.db.execute("DELETE FROM study_records")
    s.db.commit()
    restore(s, p)
    s.close()
    s = Store(tmp_path / "data.db")
    lib = Library(Academy(s), "demo")
    assert len(lib.records(L)) == 2 and lib.records(L)[0]["note"] == "Приве́т"
    assert preference(s.db, "prefs", {})["size"] == 21 and lib.blob(
        lib.rows["demo-v-jpg"]
    )
    s.close()


def test_v2_upgrade_and_restore(tmp_path):
    p = tmp_path / "profile.db"
    s = Store(p)
    a = Academy(s)
    a.import_files([OFF])
    a.visit(A)
    s.db.execute("DROP TABLE study_records")
    s.db.execute("PRAGMA user_version=2")
    s.db.commit()
    assert check_db(s.db) == 2
    s.close()
    s = Store(p)
    a = Academy(s)
    assert check_db(s.db) == 3
    before = next((tmp_path / "backups").glob("before-schema3-*"))
    assert len(a.entries()) == 155 and a.stats()["visited"] == 1
    Library(a).add(A, A, "Apunte")
    restore(s, before)
    assert check_db(s.db) == 3 and not Library(a).records(A)
    assert len(a.entries()) == 155 and a.last()["id"] == A
    s.close()


def test_unauthorized(tmp_path):
    s = Store(tmp_path / "authorized.db")
    a = Academy(s)
    a.import_files([OFF])
    p = tmp_path / "fixture.sputnik"
    sec = published(entity("xx", "section", A, "Sección"))
    b = published(
        entity(
            "yy", "block", "xx", "Texto", data=dict(type="paragraph", text="RESERVADO")
        )
    )
    write(p, manifest("fixture", "Prueba", operation="extend"), [sec, b])
    a.import_files([p])
    a.authorize("course", "yy", 1)
    lib = Library(a)
    assert "yy" not in lib.rows and not list(search(lib, lib.rows[A], "RESERVADO"))
    with pytest.raises(ValueError):
        build(lib, [A])
    a.authorize("course", "xx", 1)
    lib = Library(a)
    assert list(search(lib, lib.rows[A], "RESERVADO"))
    assert any(p.text == "RESERVADO" for p in build(lib, [A]).paragraphs)
    s.close()


def test_global_buttons(app, tmp_path):
    s = Store(tmp_path / "nav.db")
    a = Academy(s)
    a.import_files([OFF])
    w = Window(s)
    w.show()
    app.processEvents()
    assert not w.start_button.isEnabled() and not w.back_button.isEnabled()
    w.navigate(1)
    w.open_course(A)
    w.tabs.setCurrentIndex(2)
    w.start_button.click()
    w.resume.click()
    assert w.current_course == A and w.tabs.currentIndex() == 2
    for target in ["a1-official-m01", "a1-official", None]:
        w.back_button.click()
        assert w.current_course == target
    w.navigate(2)
    w.navigate(3)
    w.back_button.click()
    assert w.stack.currentIndex() == 2
    assert len(a.history()) == 1 and a.stats()["completed"] == 0
    w.close()
    s.close()


def test_course_cards(app, tmp_path):
    s = Store(tmp_path / "cards.db")
    Academy(s).import_files([OFF])
    w = Window(s)
    w.show()
    w.navigate(1)
    app.processEvents()
    w.open_course(None)
    app.processEvents()
    assert (
        w._course_cols == 3
        and isinstance(w.overview, QLabel)
        and w.overview.height() < 65
    )
    w.resize(1440, 900)
    w.open_course("a1-official")
    app.processEvents()
    w.render_course_cards()
    app.processEvents()
    assert (
        w._course_cols == 4
        and w.course_grid.itemAtPosition(1, 3).widget().geometry().bottom()
        < w.course_scroll.viewport().height()
    )
    w.close()
    s.close()


@pytest.mark.parametrize("width,height", [(510, 335), (860, 520), (1080, 680)])
def test_reader_layout(reader, app, width, height):
    r = reader
    r.resize(width, height)
    r.step(1)
    app.processEvents()
    assert r.width() <= width and r.area.width() >= 220
    capture(r, "reader-" + str(width), app)
    r.step(1)
    app.processEvents()
    tables = r.paper.findChildren(Grid)
    assert len(tables) == 2 and tables[0].horizontalScrollBar().maximum() > 0
    assert tables[0].model().columnCount() == 9 and tables[1].model().rowCount() == 150
    r.font_change(2)
    app.processEvents()
    assert (
        r.paper.findChildren(Grid)[0].model().values[-1][-1]
        == "Ё · 4.9\nLínea múltiple"
    )
    capture(r, "reader-tablas-" + str(width), app)


def test_dialogs(reader, app):
    r = reader
    r.step(1)
    r.mark()
    assert r.marked
    dlg = Note(r, r.lib, L, B)
    dlg.editor.setPlainText("Á · Ё")
    dlg.findChildren(type(r.star))[-1].click()
    assert len(r.lib.records(L)) == 2
    rec = Records(r)
    assert rec.items.count() == 2
    rec.reject()
    exp = Export(r)
    assert exp.cats == ["Teoría"] and not exp.combined.isChecked()
    for i in [0, 1, 2, 3, 4, 5]:
        exp.scope.setCurrentIndex(i)
        assert L in exp.ids and exp.next.isEnabled()
    exp.reject()


@pytest.mark.parametrize("category", CATEGORIES)
def test_word_categories(lib, category):
    lib.add(L, S, "PERSONAL-Ё")
    doc = build(lib, [L], [category])
    buf = BytesIO()
    doc.save(buf)
    assert ZipFile(buf).testzip() is None
    opened = Document(buf)
    value = "\n".join(p.text for p in opened.paragraphs)
    assert ("PERSONAL-Ё" in value) == (category == CATEGORIES[5])
    assert ("CLAVE-TEST" in value) == (category == CATEGORIES[4])
    assert ("CLAVE-PRÁCTICA" in value) == (category == CATEGORIES[2])
    if category == "Teoría":
        assert (
            len(opened.inline_shapes) == 2
            and "Москва́ и Орёл" in value
            and "§ 1" in value
        )
        assert any(p.style.name == "List Bullet" for p in opened.paragraphs)
        assert any(p.style.name == "Heading 2" for p in opened.paragraphs)
        for x in lib.rows.values():
            if x["kind"] == "block" and "text" in x["data"]:
                assert x["data"]["text"] in value
        for target, ts in [("wide", opened.tables[:2]), ("long", opened.tables[2:])]:
            d = lib.rows["demo-v-" + target]["data"]
            cells = [[[c.text for c in row.cells] for row in t.rows] for t in ts]
            assert [sum(parts, []) for parts in zip(*cells)] == [
                d["headers"],
                *d["rows"],
            ]


def test_section_and_overwrite(lib, tmp_path):
    p = tmp_path / "Ё.docx"
    jobs = {p: ["Teoría"]}
    save(lib, [L], jobs, S)
    doc = Document(p)
    assert not doc.tables and not doc.inline_shapes
    with pytest.raises(FileExistsError):
        save(lib, [L], jobs, S)
    assert not groups(lib, lib.rows[L], "Tests", S)


def test_test_revision_pinned(lib):
    lib.rows["demo-v-q"]["revision"] = 2
    assert not list(lib.tests(lib.rows[L]))
    with pytest.raises(ValueError):
        build(lib, [L], ["Tests"])


def test_reading_after_restart_and_cross_lesson(app, tmp_path):
    p = tmp_path / "restart.db"
    s = Store(p)
    a = Academy(s)
    a.import_files([OFF])
    section = published(entity("reader-sec", "section", A, "Sección técnica"))
    link = published(
        entity(
            "reader-link",
            "block",
            "reader-sec",
            "Enlace",
            refs=["a1-official-l02"],
            data=dict(type="paragraph", text="Prueba de enlace"),
        )
    )
    path = tmp_path / "local.sputnik"
    write(path, manifest("reader-pkg", "Local", operation="extend"), [section, link])
    a.import_files([path], approve=True)
    w = Window(s)
    w.show()
    w.navigate(1)
    w.open_course(A)
    w.reader.step(1)
    w.reader.mark()
    w.reader.follow(w.reader.lib.rows["a1-official-l02"])
    assert w.current_course == "a1-official-l02"
    w.previous()
    assert w.current_course == A and w.reader.section == "reader-sec"
    w.tabs.setCurrentIndex(1)
    w.close()
    s.close()
    s = Store(p)
    w = Window(s)
    w.show()
    w.resume.click()
    app.processEvents()
    assert (
        w.reader.section == "reader-sec"
        and w.reader.marked
        and w.tabs.currentIndex() == 1
    )
    w.focus_mode.click()
    assert w.side_scroll.isHidden()
    w.start_button.click()
    assert not w.side_scroll.isHidden()
    assert w.academy.stats()["completed"] == 0
    w.close()
    s.close()


def test_demo_isolation_and_safety(lib):
    assert not Library(AcademyDummy(lib.db)).rows
    assert all(
        "CLAVE-" not in str(field)
        for s in lib.sub(lib.rows[L], "section")
        for b in lib.sub(s, "block")
        for field in content(lib, b)
    )
    assert list(search(lib, lib.rows[L], "example.invalid"))
    assert not list(search(lib, lib.rows[L], "correct_option_id"))


class AcademyDummy(Academy):
    def __init__(self, db):
        self.db = db


def test_save_before_discard(reader, monkeypatch):
    dlg = Note(reader, reader.lib, L, S)
    dlg.show()
    dlg.editor.insertPlainText("не сохранять")
    monkeypatch.setattr("sputnik.study_dialogs.confirm", lambda *_: False)
    dlg.reject()
    assert dlg.isVisible()
    monkeypatch.setattr("sputnik.study_dialogs.confirm", lambda *_: True)
    dlg.reject()
    assert not dlg.isVisible() and not reader.lib.records(L)


def test_export_partial_and_integrated(lib):
    lib.add(L, S, "PERSONAL-Ё")
    doc = build(lib, [L], ["Teoría", "Ejercicios", "Tests"], section=None)
    value = "\n".join(p.text for p in doc.paragraphs)
    assert "código de muestra" in value and "Marca una opción" in value
    assert "CLAVE-" not in value and "PERSONAL-Ё" not in value
    lib.rows["demo-v-ex"]["data"]["type"] = "oral"
    assert not groups(lib, lib.rows[L], "Ejercicios")
