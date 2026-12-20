"""Read-only, scoped bibliography projection for RC1. Never mutates an entity."""
from dataclasses import dataclass
import re
import unicodedata
from urllib.parse import urlsplit

# Explicit HTTP(S) only. No local paths, file://, javascript: or embedded markup.
_URL = re.compile(r'https?://[^\s<>|"\']+', re.IGNORECASE)
_LABELS = {
    "author": "Autor", "institution": "Institución", "title": "Título",
    "edition": "Edición", "url": "URL", "locator": "Localizador",
    "date": "Fecha", "access_date": "Consulta", "consulted": "Consulta",
    "claim": "Afirmación", "access": "Acceso", "observations": "Observaciones",
    "source": "Fuente", "description": "Descripción",
}


def identity(text):
    """Only canonical Unicode and whitespace equivalence, never case/accent folding."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def split_links(text):
    urls = []
    def extract(match):
        raw = match.group()
        url = raw.rstrip(".,;")
        try:
            p = urlsplit(url)
            if p.scheme.lower() not in ("http", "https") or not p.hostname or p.username or p.password:
                return raw
        except ValueError:
            return raw
        if url not in urls:
            urls.append(url)
        return ""
    body = _URL.sub(extract, text)
    body = re.sub(r"(?:\s*\|\s*)+$", "", body).strip(" |")
    return body.strip(), urls


@dataclass(frozen=True)
class SourceEntry:
    key: tuple
    title: str
    details: tuple
    links: tuple
    contexts: tuple


def _unique(values):
    seen = set()
    for value in values:
        key = identity(value)
        if key and key not in seen:
            seen.add(key)
            yield value


def _nodes(lib, root):
    yield root
    for child in lib.children.get(root["id"], ()):
        yield from _nodes(lib, child)


def _context(lib, lesson, e, multiple):
    path = lib.path(e)
    section = next((p for p in path if p["kind"] == "section"), None)
    prefix = lesson["title"] + " — " if multiple else ""
    if section:
        return prefix + section["title"]
    if any(p["kind"] == "exercise" for p in path):
        return prefix + "Ejercicios"
    if any(p["kind"] in ("question", "test", "exam") for p in path):
        return prefix + "Tests"
    return prefix + "Ficha y objetivos"


def _entity_entry(e, contexts):
    d = e["data"]
    details, links, seen = [], [], {identity(e["title"])}
    def add(raw, label=""):
        if not isinstance(raw, str) or not raw.strip():
            return
        val, urls = split_links(raw)
        for link in urls:
            if link not in links:
                links.append(link)
        if not val or identity(val) in seen:
            return
        seen.add(identity(val))
        # The pilot stores the same long citation in description and references.
        # Avoid repeating its Rxx label in the descriptive paragraph.
        prefix = re.match(r"^(R\d+\s*·\s*)", e["title"])
        if prefix and val.startswith(prefix.group()):
            val = val[len(prefix.group()):]
        if val:
            details.append((label + " · " if label else "") + val)
    add(e["title_ru"])
    # Author/title/edition first, narrative citation next, other metadata after.
    for key in ("author", "institution", "title", "edition", "description"):
        add(d.get(key), "" if key == "description" else _LABELS[key])
    for key in sorted(d.keys() - {"author", "institution", "title", "edition", "description"}):
        add(d[key], _LABELS.get(key, key.replace("_", " ").capitalize()))
    for raw in e["references"]:
        add(raw)
    return SourceEntry((e["id"], e["revision"]), e["title"], tuple(details),
                       tuple(links), tuple(_unique(contexts)))


def _matches_literal(literal, e):
    norm = identity(literal)
    aliases = [e["title"], e["title_ru"], *e["references"],
               *(v for v in e["data"].values() if isinstance(v, str))]
    if any(norm == identity(v) for v in aliases if v):
        return True
    # Short-form citation in Profesor's pilot: exact title + date, present in
    # the full reference description. No approximate title or code-only merge.
    title = identity(e["title"])
    if norm.startswith(title + " · "):
        suffix = norm[len(title + " · "):]
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2}", suffix):
            return any(suffix in v for v in aliases if isinstance(v, str))
    return False


def bibliography(lib, lessons, section=None):
    """Deduplicate current, authorized reference revisions across selected lessons.

    Includes structured descendants, explicit reference links (also shared
    across lessons), and independent literal/source fields. Matching short
    citations associate only with a unique, explicitly linked reference.
    Section export restricts discovery to that section and its descendants.
    """
    lessons = list(lessons)
    refs, contexts, literals = {}, {}, []
    for lesson in lessons:
        roots = [s for s in lib.sub(lesson, "section") if s["id"] == section] if section else [lesson]
        for root in roots:
            for e in _nodes(lib, root):
                if e["kind"] == "reference":
                    key = (e["id"], e["revision"])
                    refs[key] = e
                    contexts.setdefault(key, [])
                    continue
                context = _context(lib, lesson, e, len(lessons) > 1)
                linked = []
                for rid in e["refs"]:
                    r = lib.rows.get(rid)
                    if r and r["kind"] == "reference":
                        key = (r["id"], r["revision"])
                        refs[key] = r
                        linked.append(key)
                        contexts.setdefault(key, []).append(context)
                for raw in e["references"]:
                    literals.append((raw, linked, context))
                if e["kind"] != "resource" and isinstance(e["data"].get("source"), str):
                    literals.append((e["data"]["source"], linked, context))
    unlinked = {}
    for raw, linked, context in literals:
        # Exact aliases and verified short citations are represented once by
        # their structured revision; other text is not dropped.
        candidates = [k for k in linked if _matches_literal(raw, refs[k])]
        if not candidates:
            candidates = [k for k, e in refs.items() if _matches_literal(raw, e)]
        if len(candidates) == 1:
            contexts.setdefault(candidates[0], []).append(context)
            continue
        key = identity(raw)
        if key not in unlinked:
            unlinked[key] = (raw, [])
        unlinked[key][1].append(context)
    entries = [_entity_entry(e, contexts[key])
               for key, e in refs.items()]
    for norm, (raw, used) in unlinked.items():
        body, links = split_links(raw)
        entries.append(SourceEntry(("literal", norm), body or "Fuente en línea", (),
                                   tuple(links), tuple(_unique(used))))
    return sorted(entries, key=lambda x: (identity(x.title).casefold(), str(x.key)))
