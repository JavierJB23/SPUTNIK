"""Semantic fields shared by Qt, search and DOCX. No database or GUI dependencies."""

import unicodedata as ud
from bisect import bisect_right
from itertools import islice
import re
from typing import NamedTuple

TYPES = dict(
    heading="Encabezado",
    paragraph="Texto",
    rule="Regla",
    exception="Excepción",
    note="Nota",
    warning="Advertencia",
    summary="Resumen",
    list="Lista",
    table="Tabla",
    example="Ejemplo",
)
CLASSES = {"F": "Fundamental", "C": "Complementario", "A": "Anticipo · no evaluable"}
REF = {
    "author": "Autor",
    "institution": "Institución",
    "title": "Título",
    "edition": "Edición",
    "url": "URL",
    "locator": "Localizador",
    "date": "Fecha",
    "access_date": "Consulta",
    "consulted": "Consulta",
    "claim": "Afirmación",
    "access": "Acceso",
    "observations": "Observaciones",
    "source": "Fuente",
    "description": "Descripción",
}


def fields(e, translations=True, transcription=True):
    d = e["data"]
    t = d.get("type") if e["kind"] == "block" else None
    yield "title", e["title"]
    if e["title_ru"]:
        yield "ru", e["title_ru"]
    if "classification" in d:
        yield "class", CLASSES[d["classification"]]
    if e["kind"] == "lesson":
        for v in d.get("objectives", []):
            yield "item", v
        if d.get("prerequisite_text"):
            yield "body", "Prerrequisitos · " + d["prerequisite_text"]
    if t == "list":
        for v in d["items"]:
            yield "item", v
    elif t == "table":
        yield "table", [d["headers"], *d["rows"]]
    elif t == "example":
        yield "ru", d["ru"]
    elif t:
        yield "heading" if t == "heading" else "body", d["text"]
    for key, style in [
        ("text_ru", "ru"),
        ("text_ru_stressed", "stress"),
        ("transcription", "phon"),
        ("es", "es"),
        ("translation", "es"),
        ("description", "body"),
        ("explanation", "body"),
        ("context", "body"),
        ("notes", "body"),
        ("source", "ref"),
    ]:
        if (
            key == "es"
            and t != "example"
            or style == "es"
            and not translations
            or style == "phon"
            and not transcription
        ):
            continue
        if isinstance(d.get(key), str) and d[key]:
            yield style, d[key]
    for ref in e["references"]:
        yield "ref", ref


def citation(e):
    return "\n".join(
        [
            e["title"],
            *([e["title_ru"]] if e["title_ru"] else []),
            *(
                label + " · " + e["data"][k]
                for k, label in REF.items()
                if isinstance(e["data"].get(k), str)
            ),
            *e["references"],
        ]
    )


def content(lib, e, translations=True, transcription=True):
    yield from fields(e, translations, transcription)
    if e["kind"] == "lesson":
        for obj in lib.sub(e, "objective"):
            if obj["title"] not in e["data"].get("objectives", []):
                yield "item", obj["title"]
    for x in lib.related(e, "reference"):
        yield "ref", citation(x)
    for x in lib.related(e, "resource"):
        yield "resource", x
    for key in e["refs"]:
        other = lib.rows.get(key)
        if not other:
            yield "missing", "Referencia no disponible"
        elif other["kind"] in ("section", "block", "lesson"):
            yield "link", other


def folded(s):
    # Remove only acute marks. Diaeresis, breve and tilde remain significant.
    return ud.normalize("NFC", ud.normalize("NFD", s.casefold()).replace("\u0301", ""))


class Match(NamedTuple):
    target: str
    field: int
    cell: tuple
    start: int
    end: int
    snippet: str


def matches(text, query, flex):
    """Compute original offsets on demand, even if a field has millions of hits."""
    hay = folded(text) if flex else text
    if not query or query not in hay:
        return
    # Map the normalized span to its original base and combining marks.
    # This preserves the source text and does not treat Cyrillic е and ё as equivalent.
    spans = None
    if flex and (len(hay) != len(text) or any(ud.combining(ch) for ch in text)):
        spans = []
        start = 0
        for end in range(1, len(text) + 1):
            if end == len(text) or not ud.combining(text[end]):
                spans.extend([(start, end)] * len(folded(text[start:end])))
                start = end
        # Fallback for unusual normalization spanning multiple base characters.
        if len(spans) != len(hay):
            spans = None
    for m in re.finditer(re.escape(query), hay):
        a,b = m.span()
        if spans is not None:
            a,b = spans[a][0], spans[b-1][1]
        yield a,b,text[max(0,a-25):b+35].replace("\n"," ")


class Search:
    """One range per matching field, with lazy contextual fragments."""

    def __init__(
        self, lib, lesson, q, flex=True, translations=True, transcription=True
    ):
        self.query = folded(q) if flex else q
        self.flex = flex
        self.ends = []
        self.entries = []

        def targets():
            yield lesson
            for s in lib.sub(lesson, "section"):
                yield s
                yield from lib.sub(s, "block")

        if not self.query:
            return
        total = 0
        for e in targets():
            for i, (style, value) in enumerate(
                content(lib, e, translations, transcription)
            ):
                if style in ("missing", "link"):
                    continue
                if style == "resource":
                    value = value["title"]
                matrix = value if style == "table" else [[value]]
                for r, row in enumerate(matrix):
                    for c, text in enumerate(row):
                        n = (folded(text) if flex else text).count(self.query)
                        if n:
                            total += n
                            self.ends.append(total)
                            self.entries.append((e["id"], i, (r, c), text))

    def __len__(self):
        return self.ends[-1] if self.ends else 0

    def __getitem__(self, index):
        if not 0 <= index < len(self):
            raise IndexError(index)
        k = bisect_right(self.ends, index)
        pos = index - (self.ends[k - 1] if k else 0)
        key, i, cell, text = self.entries[k]
        a, b, fragment = next(islice(matches(text, self.query, self.flex), pos, None))
        return Match(key, i, cell, a, b, fragment)

    def __iter__(self):
        for key, i, cell, text in self.entries:
            for a, b, fragment in matches(text, self.query, self.flex):
                yield Match(key, i, cell, a, b, fragment)


def search(*args, **kwargs):
    return Search(*args, **kwargs)
