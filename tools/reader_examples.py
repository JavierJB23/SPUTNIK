"""Generate isolated technical fixtures. No production curriculum entities."""

import io, sys, wave
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sputnik.academic import entity, manifest
from sputnik.exchange import write, sha

ROOT = Path(__file__).resolve().parents[1]


def generate(dest):
    es = []
    blobs = {}

    def add(key, kind, parent, title, order=0, refs=(), **data):
        e = entity(
            "demo-v-" + key,
            kind,
            "demo-v-" + parent if parent else None,
            title,
            order=order,
            refs=["demo-v-" + r for r in refs],
            data=data,
            editorial="technical_fixture",
        )
        es.append(e)
        return e

    add("root", "curriculum", None, "Laboratorio · Prueba técnica")
    add("level", "level", "root", "Nivel de demostración")
    add("mod", "module", "level", "Módulo de lectura")
    add(
        "lesson",
        "lesson",
        "mod",
        "Lectura bilingüe · Prueba técnica",
        objectives=["Comprobar el visor y la exportación editable."],
        prerequisite_text="Ninguno",
    )
    add("goal", "objective", "lesson", "Comprobar el visor y la exportación editable.")
    sec = add("first", "section", "lesson", "Texto y ejemplos", 1)
    add(
        "hd",
        "block",
        "first",
        "01 · Cirílico",
        1,
        type="heading",
        text="Lectura en dos alfabetos",
    )
    add(
        "sample",
        "block",
        "first",
        "Ejemplo bilingüe",
        2,
        ["rule"],
        type="example",
        ru="Москва и Орёл",
        text_ru_stressed="Москва́ и Орёл",
        es="Moscú y Oriol",
        transcription="Moskvá i Orël",
        context="Muestra tipográfica sin valor académico.",
        classification="F",
    )
    add(
        "rule",
        "block",
        "first",
        "Acentos combinantes",
        3,
        ["ref"],
        type="rule",
        text="Conservar Ё, ё y el acento de Москва́ en todas las vistas.",
        classification="C",
    )
    add(
        "ref",
        "reference",
        "rule",
        "Ficha de verificación",
        author="Diseño Sputnik",
        edition="Técnica",
        url="https://example.invalid/",
        locator="§ 1",
        claim="Control de representación · sin fuente académica.",
    )
    add(
        "exc",
        "block",
        "first",
        "Caso especial",
        4,
        ["rule"],
        type="exception",
        text="Símbolos literales <b>Ё</b> & «ё».",
        classification="A",
    )
    add(
        "items",
        "block",
        "first",
        "Lista de control",
        5,
        type="list",
        items=["Cirílico y tildes", "Líneas múltiples", "Tablas editables"],
    )
    add("grids", "section", "lesson", "Tablas comparativas", 2)
    add(
        "wide",
        "block",
        "grids",
        "Tabla ancha",
        1,
        type="table",
        headers=[f"Serie {n}" for n in range(1, 10)],
        rows=[
            [f"Ё · {r}.{c}\nLínea múltiple" for c in range(1, 10)] for r in range(1, 5)
        ],
    )
    add(
        "long",
        "block",
        "grids",
        "Registro extenso",
        2,
        type="table",
        headers=["Fila", "Ruso", "Español"],
        rows=[[str(r), "Москва́", "Moscú"] for r in range(1, 151)],
    )
    add("media", "section", "lesson", "Recursos y referencias", 3)
    add(
        "p",
        "block",
        "media",
        "Proporción y contraste",
        1,
        ["png", "jpg", "wav"],
        type="paragraph",
        text="Muestras locales del emblema y audio de prueba.",
        resource_ids=["demo-v-" + x for x in ("png", "jpg", "wav")],
    )
    for ext, mime in [
        ("png", "image/png"),
        ("jpg", "image/jpeg"),
        ("wav", "audio/wav"),
    ]:
        f = io.BytesIO()
        if ext == "wav":
            with wave.open(f, "wb") as w:
                w.setparams((1, 1, 8000, 0, "NONE", ""))
                w.writeframes(b"\x80" * 800)
        else:
            im = Image.open(ROOT / "sputnik/assets/sputnik-logo.png").convert("RGBA")
            im.thumbnail((380, 180))
            bg = Image.new("RGB", (560, 210), "#F5F2E9")
            bg.paste(im, ((560 - im.width) // 2, 15), im)
            bg.save(f, "JPEG" if ext == "jpg" else "PNG")
        b = f.getvalue()
        h = sha(b)
        blobs[h] = b
        add(
            ext,
            "resource",
            "p",
            "Prueba " + ext.upper(),
            mime=mime,
            sha256=h,
            size=len(b),
            license="Uso técnico interno",
            source="Sputnik",
            description=(
                "Silencio de prueba"
                if ext == "wav"
                else "Identidad oficial sobre papel crema"
            ),
        )
    for idx, t in enumerate(("note", "warning", "summary"), 2):
        add(
            t,
            "block",
            "media",
            ["Nota técnica", "Advertencia", "Resumen"][idx - 2],
            idx,
            ["first"],
            type=t,
            text="Prueba de navegación interna · sin evaluación.",
        )
    for i in range(4, 44):
        add(f"s{i}", "section", "lesson", f"Serie de lectura {i}", i)
        add(
            f"b{i}",
            "block",
            f"s{i}",
            f"Control {i}",
            1,
            type="paragraph",
            text="\n".join(
                f"Serie {i} · línea {j} — Texto sintético para comprobar el desplazamiento y la fidelidad al exportar."
                for j in range(1, 101)
            ),
        )
    add(
        "ex",
        "exercise",
        "lesson",
        "Ejercicio de formato",
        1,
        ["goal"],
        type="written",
        prompt="Escribe el código de muestra.",
        accepted=["CLAVE-PRÁCTICA"],
        points=1,
        objective_id="demo-v-goal",
    )
    add(
        "q",
        "question",
        "lesson",
        "Pregunta técnica",
        1,
        ["goal"],
        type="single_choice",
        prompt="Marca una opción de prueba.",
        options=[dict(id="a", text="Ё"), dict(id="b", text="Е")],
        correct_option_id="a",
        explanation="CLAVE-TEST",
        objective_id="demo-v-goal",
        points=1,
    )
    add(
        "test",
        "test",
        "lesson",
        "Test de formato",
        1,
        ["q"],
        questions=[dict(id="demo-v-q", revision=1)],
    )
    add(
        "second",
        "lesson",
        "mod",
        "Segunda ficha técnica",
        2,
        ["lesson"],
        prerequisites=["demo-v-lesson"],
    )

    def meta(rev):
        return manifest(
            "demo-visor",
            "Prueba aislada del visor",
            scope="demo",
            revision=rev,
            operation="incorporate" if rev == 1 else "update",
        )

    write(dest / "01-visor.sputnik", meta(1), es, blobs)
    write(
        dest / "02-revision.sputnik",
        meta(2),
        [
            dict(
                sec,
                revision=2,
                title="Texto y ejemplos revisados",
                reason="Actualizar el título de prueba",
            )
        ],
    )


if __name__ == "__main__":
    generate(ROOT / "examples/block03")
