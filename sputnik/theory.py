"""Semantic fields shared by Qt, search and DOCX. No database or GUI dependencies."""

import unicodedata as ud
from bisect import bisect_right
from itertools import islice
import re
from typing import NamedTuple
from .bibliography import identity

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


def fields(e, translations=True, transcription=True):
    """Study fields only; identical same-role representations appear once."""
    d = e["data"]
    t = d.get("type") if e["kind"] == "block" else None
    yield "title", e["title"]
    seen = {"ru": set(), "es": set(), "body": set()}
    if e["title_ru"]:
        yield "ru", e["title_ru"]
        seen["ru"].add(identity(e["title_ru"]))
    if "classification" in d:
        yield "class", CLASSES[d["classification"]]
    if e["kind"] == "lesson":
        for v in dict.fromkeys(d.get("objectives", [])):
            yield "item", v
        if d.get("prerequisite_text"):
            yield "body", "Prerrequisitos · " + d["prerequisite_text"]
    if t == "list":
        for v in d["items"]:
            yield "item", v
    elif t == "table":
        yield "table", [d["headers"], *d["rows"]]
    elif t == "example":
        if identity(d["ru"]) not in seen["ru"]:
            yield "ru", d["ru"]
            seen["ru"].add(identity(d["ru"]))
    elif t:
        if t != "heading" or identity(d["text"]) != identity(e["title"]):
            yield "heading" if t == "heading" else "body", d["text"]
        seen["body"].add(identity(d["text"]))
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
    ]:
        if (
            key == "es" and t != "example"
            or style == "es" and not translations
            or style == "phon" and not transcription
        ):
            continue
        value = d.get(key)
        if not isinstance(value, str) or not value:
            continue
        group = "ru" if style == "stress" else style
        if group in seen:
            norm = identity(value)
            if norm in seen[group]:
                continue
            seen[group].add(norm)
        yield style, value


def objectives(lib, lesson):
    seen = set()
    for value in lesson["data"].get("objectives", []):
        norm = identity(value)
        if norm not in seen:
            seen.add(norm)
            yield value
    for obj in lib.sub(lesson, "objective"):
        value = obj["data"].get("description") or obj["title"]
        if identity(value) in seen:
            continue
        seen.add(identity(value))
        yield value


def mirrors_objectives(lib, e):
    if e["kind"] != "block" or e["data"].get("type") != "list":
        return False
    lesson = next((p for p in lib.path(e) if p["kind"] == "lesson"), None)
    if not lesson:
        return False
    expected = [identity(v) for v in objectives(lib, lesson)]
    actual = [identity(v) for v in e["data"]["items"]]
    # Only an exact, complete repetition explicitly tied to objective entities.
    ids = {x["id"] for x in lib.sub(lesson, "objective")}
    return bool(expected and actual == expected and ids.intersection(e["refs"]))


def study_blocks(lib, section):
    return [b for b in lib.sub(section, "block") if not mirrors_objectives(lib, b)]


def resource_caption(owner, resource):
    d = resource["data"]
    desc = d.get("description", "")
    prior = {identity(v) for style, v in fields(owner)
             if isinstance(v, str) and style in ("title", "body", "heading")}
    values = [resource["title"]]
    if desc and identity(desc) not in prior and identity(desc) != identity(resource["title"]):
        values.append(desc)
    return " · ".join(values)


def resource_credit(resource):
    d = resource["data"]
    return " · ".join(dict.fromkeys(v for v in (d["source"], d["license"]) if v))


def content(lib, e, translations=True, transcription=True):
    # The same projection is rendered in Qt, exported, and searched.
    if mirrors_objectives(lib, e):
        lesson = next(p for p in lib.path(e) if p["kind"] == "lesson")
        yield "link", lesson
        return
    objective_done = False
    for style, value in fields(e, translations, transcription):
        if e["kind"] == "lesson" and style == "item":
            if not objective_done:
                yield from (("item", v) for v in objectives(lib, e))
                objective_done = True
            continue
        if style == "class" and value == CLASSES["F"]:
            continue
        yield style, value
    if e["kind"] == "lesson" and not objective_done:
        yield from (("item", v) for v in objectives(lib, e))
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
                yield from study_blocks(lib, s)

        if not self.query:
            return
        total = 0
        for e in targets():
            for i, (style, value) in enumerate(
                content(lib, e, translations, transcription)
            ):
                if style in ("missing", "link", "class"):
                    continue
                if style == "resource":
                    value = resource_caption(e, value)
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
