"""Read-only projection of current RC1 revisions and local study records."""

import json
from collections import defaultdict
from .exchange import resource_check


class Library:
    def __init__(self, academy, scope="course"):
        if scope not in ("course", "demo"):
            raise ValueError("Ámbito desconocido")
        self.scope = scope
        self.db = academy.db
        self.rows = {}
        self.children = defaultdict(list)
        raw = {e["id"]: e for e in academy.entries(scope)}

        def visible(e):
            while e:
                if scope == "course":
                    if not (
                        academy.approved(e)
                        or (
                            e["editorial"] == "planned"
                            and e["kind"]
                            in ("curriculum", "level", "module", "lesson", "objective")
                        )
                    ):
                        return False
                elif e["editorial"] != "technical_fixture":
                    return False
                if not e["parent"]:
                    return True
                e = raw.get(e["parent"])
            return False

        for key, e in raw.items():
            if visible(e):
                self.rows[key] = e
                self.children[e["parent"]].append(e)
        self.origins = {
            r[0]: f"{r[1]} · r{r[2]}"
            for r in self.db.execute(
                "SELECT id,package_id,package_revision FROM academic_revisions JOIN academic_entities USING(scope,id) WHERE scope=? AND revision=current_revision",
                (scope,),
            )
        }
        self.lessons = sorted(
            (e for e in self.rows.values() if e["kind"] == "lesson"),
            key=lambda e: [(x["order"], x["id"]) for x in self.path(e)],
        )

    def path(self, e):
        path = [e]
        while path[0]["parent"]:
            path.insert(0, self.rows[path[0]["parent"]])
        return path

    def sub(self, e, kind):
        return [x for x in self.children[e["id"]] if x["kind"] == kind]

    def related(self, e, kind):
        result = {x["id"]: x for x in self.sub(e, kind)}
        for key in e["refs"]:
            x = self.rows.get(key)
            if (
                x
                and x["kind"] == kind
                and not any(p["kind"] in ("exercise", "question") for p in self.path(x))
            ):
                result[key] = x
        return list(result.values())

    def blob(self, e):
        if e is not self.rows.get(e["id"]) or e["kind"] != "resource":
            raise ValueError("Recurso no autorizado")
        row = self.db.execute(
            "SELECT bytes FROM academic_blobs WHERE hash=?", (e["data"]["sha256"],)
        ).fetchone()
        if not row:
            raise ValueError("Falta el recurso")
        resource_check(e, row[0])
        return row[0]

    def tests(self, lesson):
        for test in self.sub(lesson, "test"):
            qs = test["data"].get("questions", [])
            items = [self.rows.get(q["id"]) for q in qs]
            if qs and all(
                x
                and x["kind"] == "question"
                and x["parent"] == lesson["id"]
                and x["revision"] == q["revision"]
                for x, q in zip(items, qs)
            ):
                yield test, items

    def records(self, lid):
        return [
            dict(r)
            for r in self.db.execute(
                "SELECT * FROM study_records WHERE scope=? AND lesson=? ORDER BY modified DESC,id DESC",
                (self.scope, lid),
            )
        ]

    def status(self, r):
        e = self.rows.get(r["target"])
        if not e or r["lesson"] not in [p["id"] for p in self.path(e)]:
            return "Destino no disponible"
        return "Revisión posterior disponible" if e["revision"] != r["revision"] else ""

    def add(self, lid, target, note=None):
        e = self.rows[target]
        if (
            self.rows[lid]["kind"] != "lesson"
            or lid not in [p["id"] for p in self.path(e)]
            or e["kind"] not in ("lesson", "section", "block")
        ):
            raise ValueError("Destino incorrecto")
        with self.db:
            self.db.execute(
                "INSERT INTO study_records(scope,lesson,target,revision,title,note) VALUES(?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                (self.scope, lid, target, e["revision"], e["title"], note),
            )

    def change(self, r, note=None):
        with self.db:
            args = (r["id"], self.scope, r["lesson"])
            if note is None:
                self.db.execute(
                    "DELETE FROM study_records WHERE id=? AND scope=? AND lesson=?",
                    args,
                )
            else:
                self.db.execute(
                    "UPDATE study_records SET note=?,modified=CURRENT_TIMESTAMP WHERE id=? AND scope=? AND lesson=? AND note IS NOT NULL",
                    (note, *args),
                )


def preference(db, key, default):
    row = db.execute(
        "SELECT value FROM settings WHERE key=?", ("study." + key,)
    ).fetchone()
    if row:
        try:
            v = json.loads(row[0])
            if isinstance(v, type(default)):
                return v
        except ValueError:
            pass
    return default


def remember(db, key, value):
    with db:
        db.execute(
            "INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            ("study." + key, json.dumps(value, ensure_ascii=False)),
        )
