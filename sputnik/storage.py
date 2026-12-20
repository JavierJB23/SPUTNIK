"""SQLite: schema version 3; v1 tables preserved and academic repository additive."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .paths import BASE, data_dir

SCHEMA_VERSION = 3
DDL3 = [
    "CREATE TABLE study_records(id INTEGER PRIMARY KEY, scope TEXT NOT NULL, lesson TEXT NOT NULL, target TEXT NOT NULL, revision INTEGER NOT NULL, title TEXT NOT NULL, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, modified TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(scope,target,revision) REFERENCES academic_revisions(scope,id,revision))",
    "CREATE UNIQUE INDEX one_marker ON study_records(scope,lesson,target,revision) WHERE note IS NULL"
]
DDL = [
"""CREATE TABLE nodes(id TEXT PRIMARY KEY, parent_id TEXT REFERENCES nodes(id), kind TEXT NOT NULL CHECK(kind IN ('level','module','lesson')), sort_order INTEGER NOT NULL, current_revision INTEGER NOT NULL CHECK(current_revision>=1), CHECK((kind='level' AND parent_id IS NULL) OR (kind!='level' AND parent_id IS NOT NULL)), FOREIGN KEY(id,current_revision) REFERENCES node_revisions(node_id,revision) DEFERRABLE INITIALLY DEFERRED)""",
"""CREATE TABLE node_revisions(node_id TEXT NOT NULL REFERENCES nodes(id), revision INTEGER NOT NULL CHECK(revision>=1), title TEXT NOT NULL, title_ru TEXT NOT NULL DEFAULT '', status TEXT NOT NULL CHECK(status IN ('available','partial','planned','pending')), provenance TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(node_id,revision))""",
"""CREATE TABLE content_revisions(content_id TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>=1), lesson_id TEXT NOT NULL REFERENCES nodes(id), section TEXT NOT NULL CHECK(section IN ('theory','exercises','test')), payload_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(content_id,revision))""",
"""CREATE TABLE progress(lesson_id TEXT PRIMARY KEY REFERENCES nodes(id), visits INTEGER NOT NULL DEFAULT 0 CHECK(visits>=0), last_opened TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, completed_at TEXT)""",
"""CREATE TABLE sessions(id TEXT PRIMARY KEY, lesson_id TEXT NOT NULL REFERENCES nodes(id), lesson_revision INTEGER NOT NULL, mode TEXT NOT NULL CHECK(mode IN ('practice','test')), state TEXT NOT NULL CHECK(state IN ('draft','active','submitted','review_pending','closed')), snapshot_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(lesson_id,lesson_revision) REFERENCES node_revisions(node_id,revision))""",
"""CREATE TABLE responses(session_id TEXT NOT NULL REFERENCES sessions(id), question_id TEXT NOT NULL, question_revision INTEGER NOT NULL, original_text TEXT NOT NULL, normalized_text TEXT, review_state TEXT NOT NULL, PRIMARY KEY(session_id,question_id))""",
"""CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)""",
"""CREATE VIEW curriculum AS SELECT n.id,n.parent_id,n.kind,n.sort_order,n.current_revision,r.title,r.title_ru,r.status,r.provenance FROM nodes n JOIN node_revisions r ON r.node_id=n.id AND r.revision=n.current_revision""",
]

class Store:
    def __init__(self, path=None, *, seed_file=None):
        self.path = Path(path) if path is not None else data_dir() / 'sputnik.sqlite3'
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute('PRAGMA foreign_keys=ON')
            self.migrate()
            self.seed(seed_file)
        except Exception:
            self.db.close()
            raise

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield self.db
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def migrate(self):
        from .academic import DDL2, backup
        current=self.db.execute('PRAGMA user_version').fetchone()[0]
        if current==2: backup(self.db,self.path.parent/'backups','before-schema3')
        if current==1: backup(self.db,self.path.parent/'backups','before-schema2')
        with self.transaction() as db:
            v = db.execute('PRAGMA user_version').fetchone()[0]
            if v > SCHEMA_VERSION:
                raise RuntimeError('Base de datos de una versión posterior; no se modificará.')
            if v == 0:
                for sql in DDL: db.execute(sql)
                db.execute('PRAGMA user_version=1')
            if v in (0,1):
                for sql in DDL2: db.execute(sql)
                db.execute('PRAGMA user_version=2')
            if v < 3:
                for sql in DDL3: db.execute(sql)
                db.execute('PRAGMA user_version=3')

    def seed(self, seed_file=None):
        rows = json.loads((Path(seed_file) if seed_file else BASE / 'assets' / 'curriculum.json').read_text(encoding='utf-8'))
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM settings WHERE key='initial_curriculum_v1'").fetchone(): return
            if db.execute('SELECT 1 FROM nodes LIMIT 1').fetchone():
                db.execute("INSERT INTO settings VALUES('initial_curriculum_v1','1')"); return
            for r in rows:
                db.execute('INSERT INTO nodes VALUES(?,?,?,?,1)', (r['id'],r['parent'],r['kind'],r['order']))
                db.execute('INSERT INTO node_revisions(node_id,revision,title,status,provenance) VALUES(?,1,?,?,?)', (r['id'],r['title'],r['status'],r['legacy']))
            db.execute("INSERT INTO settings VALUES('initial_curriculum_v1','1')")

    def children(self, parent=None):
        return self.db.execute('SELECT * FROM curriculum WHERE parent_id IS ? ORDER BY sort_order,id', (parent,)).fetchall()

    def node(self, id):
        return self.db.execute('SELECT * FROM curriculum WHERE id=?',(id,)).fetchone()

    def visit(self, id):
        with self.transaction() as db:
            if not db.execute("SELECT 1 FROM nodes WHERE id=? AND kind='lesson'", (id,)).fetchone(): raise ValueError('Lección inexistente')
            db.execute('INSERT INTO progress(lesson_id,visits) VALUES(?,1) ON CONFLICT(lesson_id) DO UPDATE SET visits=visits+1,last_opened=CURRENT_TIMESTAMP',(id,))
            db.execute("INSERT INTO settings VALUES('last_lesson',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(id,))

    def last_lesson(self):
        row=self.db.execute("SELECT value FROM settings WHERE key='last_lesson'").fetchone()
        return self.node(row[0]) if row else None

    def stats(self):
        return dict(self.db.execute("SELECT (SELECT count(*) FROM nodes WHERE kind='lesson') AS planned, (SELECT count(*) FROM progress WHERE visits>0) AS visited, (SELECT count(*) FROM progress WHERE completed_at IS NOT NULL) AS completed, (SELECT count(*) FROM sessions) AS sessions, (SELECT count(DISTINCT lesson_id) FROM content_revisions) AS imported").fetchone())

    def content(self, lesson, section):
        return self.db.execute('''SELECT c.* FROM content_revisions c WHERE lesson_id=? AND section=? AND revision=(SELECT max(revision) FROM content_revisions WHERE content_id=c.content_id) ORDER BY content_id''',(lesson,section)).fetchall()

    def close(self): self.db.close()
