import sqlite3
import pytest
from sputnik.storage import Store
from sputnik.paths import BASE
LEGACY=BASE/"assets"/"legacy_curriculum.json"

@pytest.fixture
def store(tmp_path):
    s=Store(tmp_path/'данные con espacios'/'most.sqlite3',seed_file=LEGACY)
    yield s
    s.close()

def test_curriculum(store):
    assert [r['title'] for r in store.children()]==['A1','A2','B1','B2','C1','C2']
    assert [len(store.children(r['id'])) for r in store.children('level-a1')]==[5,6,6]
    assert store.stats()==dict(planned=17,visited=0,completed=0,sessions=0,imported=0)
    assert store.node('a1-l03')['title'].find('быть')>=0
    assert store.node('a1-l09')['status']=='partial'
    assert store.node('a1-l10')['status']=='planned'

def test_persist(tmp_path):
    path=tmp_path/'most.sqlite3'
    s=Store(path,seed_file=LEGACY); s.visit('a1-l03'); s.visit('a1-l03'); s.visit('a1-l09'); s.close()
    s=Store(path)
    try:
        assert s.last_lesson()['id']=='a1-l09'
        assert s.stats()['visited']==2 and s.stats()['completed']==0
        assert s.db.execute('select visits from progress where lesson_id=?',('a1-l03',)).fetchone()[0]==2
        assert s.db.execute('select count(*) from nodes').fetchone()[0]==26
        assert s.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    finally:s.close()

def test_rollback(store):
    with pytest.raises(sqlite3.IntegrityError):
        with store.transaction() as db:
            db.execute("INSERT INTO settings VALUES('test','ё')")
            db.execute("INSERT INTO progress(lesson_id) VALUES('nonexistent')")
    assert store.db.execute("SELECT 1 FROM settings WHERE key='test'").fetchone() is None

def test_bad_visit(store):
    for id in ('missing','level-a1','a1-m01'):
        with pytest.raises(ValueError):store.visit(id)
    assert store.stats()['visited']==0

def test_future_version(tmp_path):
    p=tmp_path/'future.sqlite3'
    with sqlite3.connect(p) as db: db.execute('PRAGMA user_version=9')
    with pytest.raises(RuntimeError):Store(p)
    with sqlite3.connect(p) as db:assert db.execute('PRAGMA user_version').fetchone()[0]==9

def test_revision_history(store):
    with store.transaction() as db:
        db.execute("INSERT INTO node_revisions(node_id,revision,title,status) VALUES('a1-l03',2,'Ё — revisión','partial')")
        db.execute("UPDATE nodes SET current_revision=2 WHERE id='a1-l03'")
        db.execute("INSERT INTO sessions(id,lesson_id,lesson_revision,mode,state,snapshot_json) VALUES('test-session','a1-l03',1,'test','draft','{}')")
    assert store.node('a1-l03')['title']=='Ё — revisión'
    assert store.db.execute("SELECT lesson_revision FROM sessions").fetchone()[0]==1
    assert store.db.execute("SELECT count(*) FROM node_revisions WHERE node_id='a1-l03'").fetchone()[0]==2

def test_migration_schema(store):
    assert store.db.execute('PRAGMA user_version').fetchone()[0]==1
    assert store.db.execute('PRAGMA foreign_keys').fetchone()[0]==1
    assert not store.db.execute('PRAGMA foreign_key_check').fetchall()

def test_unicode_response(store):
    with store.transaction() as db:
        db.execute("INSERT INTO sessions(id,lesson_id,lesson_revision,mode,state,snapshot_json) VALUES('technical-session','a1-l03',1,'practice','draft','{}')")
        db.execute("INSERT INTO responses VALUES(?,?,?,?,?,?)",('technical-session','q-technical',1,'Ё, Москва́',None,'pending'))
    assert store.db.execute('select original_text from responses').fetchone()[0]=='Ё, Москва́'

def test_invalid_current_revision(store):
    with pytest.raises(sqlite3.IntegrityError):
        with store.transaction() as db:
            db.execute("UPDATE nodes SET current_revision=99 WHERE id='a1-l03'")
    assert store.node('a1-l03')['current_revision']==1
