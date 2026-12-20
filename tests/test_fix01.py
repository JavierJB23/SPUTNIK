import copy, hashlib, json, sqlite3, struct, zipfile
from pathlib import Path
import pytest
from sputnik import VERSION
from sputnik.paths import BASE, data_dir
from sputnik.storage import Store
from sputnik.package import validate_package, PackageError, validate_editorial, validate_schema
EX=BASE.parent/'examples'
LEGACY=BASE/'assets'/'legacy_curriculum.json'


def alternate(store,n,empty=False):
    with store.transaction() as db:
        db.execute('DELETE FROM node_revisions'); db.execute('DELETE FROM nodes')
        def add(i,p,k,o):
            db.execute('INSERT INTO nodes VALUES(?,?,?,?,1)',(i,p,k,o))
            db.execute('INSERT INTO node_revisions(node_id,revision,title,status,provenance) VALUES(?,1,?,?,?)',(i,'Ё '+i,'pending','Fixture técnico de regresión'))
        if empty:return
        add('alt-root',None,'level',2); add('empty-root',None,'level',1)
        for i in range(n):
            add(f'unit-{i}','alt-root','module',n-i)
            for j in range(i%3): add(f'item-{i}-{j}',f'unit-{i}','lesson',j+1)


@pytest.mark.parametrize('n',[0,1,2,3,4,7])
def test_dynamic(tmp_path,n):
    p=tmp_path/'db.sqlite3'; s=Store(p); alternate(s,n)
    assert [r['id'] for r in s.children()]==['empty-root','alt-root']
    assert [r['id'] for r in s.children('alt-root')]==[f'unit-{i}' for i in reversed(range(n))]
    assert s.stats()['planned']==sum(i%3 for i in range(n)); assert not s.stats()['visited']; assert not s.stats()['completed']
    s.close(); s=Store(p); assert len(s.children('alt-root'))==n; s.close()


def test_empty_and_fresh(tmp_path):
    s=Store(tmp_path/'db.sqlite3'); assert len(s.children())==6; assert not s.stats()['planned']; assert not s.stats()['imported']; alternate(s,0,True); s.close()
    s=Store(tmp_path/'db.sqlite3'); assert not s.children(); assert not s.last_lesson(); s.close()


def make_old(base):
    old=base/'MOST'; old.mkdir(parents=True); s=Store(old/'most.sqlite3',seed_file=LEGACY); s.visit('a1-l03')
    with s.transaction() as db:
        db.execute("INSERT INTO settings VALUES('custom','Ё')")
        db.execute("INSERT INTO node_revisions(node_id,revision,title,status) VALUES('a1-l03',2,'Ё — revisión','partial')")
        db.execute("UPDATE nodes SET current_revision=2 WHERE id='a1-l03'")
        db.execute("INSERT INTO sessions(id,lesson_id,lesson_revision,mode,state,snapshot_json) VALUES('old-session','a1-l03',1,'test','draft','{}')")
        db.execute("INSERT INTO responses VALUES('old-session','q',1,'Москва́',NULL,'pending')")
        db.execute("INSERT INTO content_revisions(content_id,revision,lesson_id,section,payload_json) VALUES('test-content',1,'a1-l03','theory','{}')")
    s.close();
    with sqlite3.connect(old/'most.sqlite3') as db:
        db.execute('DROP TABLE study_records')
        db.execute('DROP VIEW academic_current')
        for table in ('academic_revisions','academic_entities','academic_packages','academic_blobs','academic_import_log','academic_visits'): db.execute('DROP TABLE '+table)
        db.execute('PRAGMA user_version=1')
    (old/'resources').mkdir(); (old/'resources'/'ёлка.txt').write_text('Ё',encoding='utf-8'); (old/'backups').mkdir();(old/'backups'/'old.txt').write_text('backup'); return old


def test_legacy_migration(tmp_path):
    base=tmp_path/'данные con espacios'; old=make_old(base); original=(old/'most.sqlite3').read_bytes(); new=data_dir(base)
    assert new==base/'SPUTNIK'; assert (old/'most.sqlite3').read_bytes()==original
    assert (new/'resources'/'ёлка.txt').read_text(encoding='utf-8')=='Ё'; assert (new/'backups'/'old.txt').read_text()=='backup'
    s=Store(new/'sputnik.sqlite3'); assert s.last_lesson()['id']=='a1-l03'; assert s.node('a1-l03')['current_revision']==2
    assert s.db.execute('SELECT value FROM settings WHERE key="custom"').fetchone()[0]=='Ё'
    assert s.db.execute('SELECT lesson_revision FROM sessions').fetchone()[0]==1
    assert s.db.execute('SELECT original_text FROM responses').fetchone()[0]=='Москва́'
    assert s.db.execute('SELECT count(*) FROM content_revisions').fetchone()[0]==1
    s.visit('a1-l09'); s.close(); assert data_dir(base)==new
    s=Store(new/'sputnik.sqlite3'); assert s.last_lesson()['id']=='a1-l09'; s.close()
    assert (old/'most.sqlite3').read_bytes()==original


def test_coexist_conflict(tmp_path):
    old=make_old(tmp_path); new=tmp_path/'SPUTNIK'; new.mkdir(); (new/'sputnik.sqlite3').write_bytes(b'other profile')
    before=(old/'most.sqlite3').read_bytes()
    with pytest.raises(RuntimeError,match='ambos perfiles'):data_dir(tmp_path)
    assert (new/'sputnik.sqlite3').read_bytes()==b'other profile'; assert (old/'most.sqlite3').read_bytes()==before


def test_corrupt_migration(tmp_path):
    old=tmp_path/'MOST'; old.mkdir(); (old/'most.sqlite3').write_bytes(b'broken')
    with pytest.raises(sqlite3.DatabaseError): data_dir(tmp_path)
    assert not (tmp_path/'SPUTNIK').exists(); assert not list(tmp_path.glob('.sputnik-migration-*')); assert (old/'most.sqlite3').read_bytes()==b'broken'


def test_missing_legacy_database(tmp_path):
    (tmp_path/'MOST').mkdir();
    with pytest.raises(RuntimeError):data_dir(tmp_path)
    assert not (tmp_path/'SPUTNIK').exists()


def test_fresh_profile(tmp_path):
    new=data_dir(tmp_path); s=Store(new/'sputnik.sqlite3'); assert s.stats()['planned']==0; s.close(); assert data_dir(tmp_path)==new


def test_orphan_new_profile(tmp_path):
    new=tmp_path/'SPUTNIK'; new.mkdir(); (new/'personal.txt').write_text('preserve')
    with pytest.raises(RuntimeError):data_dir(tmp_path)
    assert (new/'personal.txt').read_text()=='preserve'


def test_wal_copy(tmp_path):
    old=make_old(tmp_path)
    db=sqlite3.connect(old/'most.sqlite3'); db.execute('PRAGMA journal_mode=WAL'); db.execute("INSERT INTO settings VALUES('wal','committed')"); db.commit()
    try:
        new=data_dir(tmp_path); s=Store(new/'sputnik.sqlite3'); assert s.db.execute("SELECT value FROM settings WHERE key='wal'").fetchone()[0]=='committed'; s.close()
    finally:db.close()


@pytest.mark.parametrize('filename',[p.name for p in EX.glob('invalid-*.sputnik')])
def test_new_invalid(filename):
    with pytest.raises(PackageError):validate_package(EX/filename)


def test_new_valid():
    m,c=validate_package(EX/'valid-demo.sputnik'); assert m['schema_version']=='1.0-draft.2'; assert c['provenance']['origin_kind']=='technical'; assert c['practice'][1]['accepted']==['ё']


def package_data(name='valid-demo.sputnik'):
    with zipfile.ZipFile(EX/name) as z:return json.loads(z.read('manifest.json')),json.loads(z.read('content.json'))


def save(tmp,m,c,ext='.sputnik'):
    raw=json.dumps(c,ensure_ascii=False).encode(); m['content_sha256']=hashlib.sha256(raw).hexdigest(); p=tmp/('Ё prueba'+ext)
    with zipfile.ZipFile(p,'w') as z:z.writestr('manifest.json',json.dumps(m));z.writestr('content.json',raw)
    return p


@pytest.mark.parametrize('status,audit,ok',[('technical_fixture','technical_only',True),('technical_fixture','reviewed',False),('draft','technical_only',False),('reviewed','technical_only',False),('reviewed','reviewed',False),('draft','reviewed',False)])
def test_legacy_editorial(tmp_path,status,audit,ok):
    m,c=package_data('valid-demo.most');m['editorial_status']=status;c['provenance']['audit_status']=audit;p=save(tmp_path,m,c,'.most')
    if ok:validate_package(p)
    else:
        with pytest.raises(PackageError):validate_package(p)


@pytest.mark.parametrize('name,ext',[('valid-demo.most','.sputnik'),('valid-demo.sputnik','.most')])
def test_extension_version(tmp_path,name,ext):
    p=tmp_path/('renamed'+ext); p.write_bytes((EX/name).read_bytes());
    with pytest.raises(PackageError):validate_package(p)


def record(status):
    return {'status':status,**({'reviewer':'TEST metadata','date':'2026-12-15','evidence':'TEST metadata only'} if status in ('approved','rejected') else {})}


@pytest.mark.parametrize('status,states,ok',[
 ('draft',('not_started','not_started','not_started'),True),('draft',('approved','not_started','not_started'),False),
 ('pending_review',('pending','not_started','not_started'),True),('pending_review',('approved','rejected','not_started'),True),('pending_review',('approved','approved','not_started'),False),('pending_review',('pending','not_started','approved'),False),
 ('reviewed',('approved','approved','not_started'),True),('reviewed',('approved','approved','pending'),True),('reviewed',('approved','pending','not_started'),False),('reviewed',('approved','approved','approved'),False),
 ('published',('approved','approved','approved'),True),('published',('approved','approved','pending'),False),('published',('pending','approved','approved'),False),('technical_fixture',('not_started','not_started','not_started'),False)])
def test_matrix(status,states,ok):
    # Synthetic metadata solely tests state logic. Never exported as academically reviewed material.
    m,c=package_data();m['editorial_status']=status
    for n in ('level','module','lesson'):c[n]['id']='alternative-'+n
    p=c['provenance'];p['origin_kind']='academic';p['references']=[{'title':'TEST metadata','locator':'TEST','supports':'TEST'}];p['reviews']=dict(zip(('linguistic','pedagogical','editorial'),map(record,states)))
    validate_schema(c,'content')
    if ok:validate_editorial(m,c)
    else:
        with pytest.raises(PackageError):validate_editorial(m,c)


def test_no_relabel_fixture(tmp_path):
    m,c=package_data();m['editorial_status']='draft';c['provenance']['origin_kind']='academic'
    with pytest.raises(PackageError):validate_package(save(tmp_path,m,c))


def test_review_metadata_required():
    m,c=package_data();c['provenance']['reviews']['linguistic']={'status':'approved'}
    with pytest.raises(PackageError):validate_schema(c,'content')


def test_brand_resources():
    assert VERSION=='СПУТНИК v0.1 — BLOCK 03 — BUILD01'
    for name in ['sputnik-icon.png','sputnik-logo.png','identity-preview.png']:
        assert (BASE/'assets'/name).read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    for name in ['sputnik-icon.svg','sputnik-logo.svg']:
        import xml.etree.ElementTree as ET
        assert ET.parse(BASE/'assets'/name).getroot().tag.endswith('svg')
    raw=(BASE/'assets'/'sputnik.ico').read_bytes();zero,kind,count=struct.unpack_from('<HHH',raw); assert (zero,kind,count)==(0,1,7)
    sizes=set()
    for i in range(count):
        w,h,_,_,planes,bits,size,offset=struct.unpack_from('<BBBBHHII',raw,6+i*16); sizes.add(w or 256); assert w==h and size>0 and offset+size<=len(raw);assert raw[offset:offset+8]==b'\x89PNG\r\n\x1a\n'
    assert sizes=={16,24,32,48,64,128,256}


def test_legacy_draft_compatible(tmp_path):
    m,c=package_data('valid-demo.most');m['editorial_status']='draft';c['provenance']['audit_status']='pending'
    for k in ('level','module','lesson'):c[k]['id']='alternative-'+k
    c['module']['level_id']=c['level']['id'];c['lesson']['module_id']=c['module']['id'];m['target']={k+'_id':c[k]['id'] for k in ('level','module','lesson')}
    assert validate_package(save(tmp_path,m,c,'.most'))[0]['editorial_status']=='draft'


def test_false_marker_conflict(tmp_path):
    old=make_old(tmp_path); new=tmp_path/'SPUTNIK';new.mkdir();(new/'sputnik.sqlite3').write_bytes(b'other');(new/'migration-from-most.json').write_text('{}')
    with pytest.raises(RuntimeError,match='ambos perfiles'):data_dir(tmp_path)
    assert (new/'sputnik.sqlite3').read_bytes()==b'other'
