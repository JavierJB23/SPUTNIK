import copy, io, json, sqlite3, zipfile, shutil, os, subprocess, sys
from pathlib import Path
from collections import Counter
from contextlib import closing
import pytest
from sputnik.storage import Store,DDL
from sputnik.academic import Academy,entity,manifest,backup,restore,check_db
from sputnik.exchange import load,write,validate_any,PackageError,canonical,sha
from sputnik.paths import BASE
ROOT=BASE.parent; EX=ROOT/'examples'/'block02'; OFF=EX/'SPUTNIK_CURRICULO_A1_v1.1.sputnik'
@pytest.fixture
def academy(tmp_path):
    s=Store(tmp_path/'данные con espacios'/'sputnik.sqlite3');a=Academy(s);yield a;s.close()
def get(name):return next(EX.glob(name+'*.sputnik'))
def state(a):return {t:a.db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('academic_entities','academic_revisions','academic_packages','academic_blobs','academic_visits')}
def mk(tmp,m,es,blobs=None):p=tmp/(m['package_id']+'-'+str(m['revision'])+'.sputnik');write(p,m,es,blobs);return p

def test_official_package_matches_source(academy):
    from tools.create_curriculum import extract
    m,c,b,h=load(OFF);assert c['entities']==extract();assert len(b)==0
    assert Counter(e['kind'] for e in c['entities'])=={'curriculum':1,'level':1,'module':8,'lesson':32,'objective':64,'test':32,'exam':9,'annex':8}
    assert all(len(e['data']['curriculum_fields'])==18 for e in c['entities'] if e['kind']=='lesson')
    assert len((ROOT/'sources'/'SPUTNIK_INVENTARIO_LEXICO_A1_REGISTRO.tsv').read_text(encoding='utf-8').splitlines())==1
    p=academy.preview([OFF]);assert len(p[0]['added'])==155 and not academy.entries();assert academy.stats()['planned']==0
    academy.import_files([OFF],expected=p);assert academy.stats()==dict(planned=32,visited=0,completed=0,sessions=0,imported=0)
    levels=academy.course_children();assert [x['title'] for x in levels]==['A1','A2','B1','B2','C1','C2'];mods=academy.course_children(levels[0]['id']);assert len(mods)==8
    lessons=[l for m in mods for l in academy.course_children(m['id'])];assert [l['sort_order'] for l in lessons]==list(range(1,33));assert lessons[0]['title']=='El alfabeto cirílico';assert lessons[-1]['title']=='Mi vida en ruso: integración';assert all(l['title_ru'] for l in lessons)
    old=state(academy);assert academy.import_files([OFF])[0]['result']=='unchanged';assert state(academy)==old
    academy.visit(lessons[0]['id']);assert academy.stats()['visited']==1 and academy.stats()['completed']==0;assert academy.last()['id']==lessons[0]['id']

def test_batch_demo_isolated(academy):
    files=[get(f'{n:02d}-') for n in range(1,8)];p=academy.preview(files[::-1]);assert not academy.entries();result=academy.import_files(files[::-1],expected=p);assert len(result)==7 and all(r['result']=='imported' for r in result)
    assert len(academy.entries('demo'))==13;assert len(academy.revisions('demo','demo-q'))==2;assert academy.entry('demo-ex2','demo')['revision']==2
    assert academy.entry('demo-block','demo')['data']['rows'][1][0]=='Москва́';assert academy.entry('demo-q','demo')['data']['correct_option_id']=='a';assert academy.stats()['planned']==0 and academy.stats()['imported']==0
    h=academy.entry('demo-resource','demo')['data']['sha256'];b=academy.db.execute('SELECT bytes FROM academic_blobs WHERE hash=?',(h,)).fetchone()[0];assert sha(b)==h
    assert len(academy.history())==1 and academy.history()[0]['backup']

@pytest.mark.parametrize('num',[8,10,11,12,13,14,15,16])
def test_bad_cases_atomic(academy,num):
    academy.import_files([get(f'{i:02d}-') for i in range(1,8)]);before=state(academy)
    with pytest.raises(PackageError):academy.preview([get(f'{num:02d}-')])
    assert state(academy)==before
    with pytest.raises(PackageError):academy.import_files([get(f'{num:02d}-')])
    assert state(academy)==before;assert academy.history()[0]['result']=='rejected_or_rolled_back'

def test_exact_duplicate(academy):
    academy.import_files([get('01-')]);before=state(academy);r=academy.import_files([get('09-')]);assert r[0]['result']=='unchanged';assert state(academy)==before

def test_atomic_mixed_batch(academy):
    before=state(academy)
    with pytest.raises(PackageError):academy.import_files([OFF,get('01-'),get('11-')])
    assert state(academy)==before

def test_cancel_preview_does_not_write(academy):
    before=state(academy);history=academy.history();academy.preview([OFF]);assert state(academy)==before and academy.history()==history

def test_changed_preview_rejected(academy,tmp_path):
    p=tmp_path/'new.sputnik';shutil.copy(OFF,p);r=academy.preview([p]);m,c,b,h=load(p);c['entities'][0]['data']['new']='change';write(p,m,c['entities']);before=state(academy)
    with pytest.raises(PackageError,match='previsualización'):academy.import_files([p],expected=r)
    assert state(academy)==before

def test_missing_entity_ref(academy,tmp_path):
    e=entity('orphan','module','missing','X');p=mk(tmp_path,manifest('orphan','X'),[e]);before=state(academy)
    with pytest.raises(PackageError,match='Padre'):academy.import_files([p]);
    assert state(academy)==before

def alt(n):
    es=[entity('alt-c','curriculum',None,'Alternative',editorial='planned'),entity('alt-l','level','alt-c','X1',editorial='planned')]
    for i in range(n):
        es.append(entity('mod-'+str(i),'module','alt-l','M'+str(i),order=n-i,editorial='planned'))
        for j in range(i%3):es.append(entity(f'l-{i}-{j}','lesson','mod-'+str(i),f'L{i}-{j}',order=j,editorial='planned'))
    return es
@pytest.mark.parametrize('n',[0,1,2,4,8])
def test_alternative(academy,tmp_path,n):
    p=mk(tmp_path,manifest('alt','Alternativo'),alt(n));academy.import_files([p]);assert len(academy.course_children('alt-l'))==n;assert academy.stats()['planned']==sum(i%3 for i in range(n));assert academy.stats()['visited']==0

def test_prereq_cycle(academy,tmp_path):
    es=alt(2);es[-1]['refs']=['l-1-0'];es[-1]['data']['prerequisites']=['l-1-0'];p=mk(tmp_path,manifest('alt','Alt'),es)
    with pytest.raises(PackageError):academy.import_files([p]);assert not academy.entries()

def test_same_revision_entity_conflict(academy,tmp_path):
    academy.import_files([OFF]);m,c,b,h=load(OFF);e=copy.deepcopy(c['entities'][2]);e['title']='Distinto';p=mk(tmp_path,manifest('other','Conflict',operation='update'),[e]);before=state(academy)
    with pytest.raises(PackageError,match='Conflicto de entidad'):academy.import_files([p]);assert state(academy)==before

def test_archive_no_cascade(academy,tmp_path):
    academy.import_files([get('01-')]);e=academy.entry('demo-sec','demo');e={k:v for k,v in e.items() if not k.startswith('_')};e.update(revision=2,archived=True,reason='archive');p=mk(tmp_path,manifest('arc','Archive',scope='demo',operation='archive'),[e]);before=state(academy)
    with pytest.raises(PackageError,match='Padre'):academy.import_files([p]);assert state(academy)==before

def test_archive_leaf_preserves_revision(academy,tmp_path):
    academy.import_files([get('01-')]);e=academy.entry('demo-ex','demo');e={k:v for k,v in e.items() if not k.startswith('_')};e.update(revision=2,archived=True,reason='archive');p=mk(tmp_path,manifest('arc','Archive',scope='demo',operation='archive'),[e]);academy.import_files([p]);assert academy.entry('demo-ex','demo')['archived'];assert len(academy.revisions('demo','demo-ex'))==2;assert not any(x['id']=='demo-ex' for x in academy.entries('demo'))

def published(e):
    e['editorial']='published';e['references']=['Synthetic metadata for tests, not academic certification'];e['reviews']={k:{'status':'approved','reviewer':'Technical test','date':'2026-12-15','evidence':'Synthetic test only'} for k in e['reviews']};return e

def test_publication_requires_admin(academy,tmp_path):
    academy.import_files([OFF]);id='a1-official-l01';s=published(entity('sec-x','section',id,'Synthetic test scope'));b=published(entity('blk-x','block','sec-x','Technical data',data={'type':'paragraph','text':'Synthetic data'}));p=mk(tmp_path,manifest('pub-test','Synthetic metadata for isolated DB test',operation='extend'),[s,b]);academy.import_files([p]);assert not academy.materials(id);assert academy.stats()['imported']==0
    academy.authorize('course','sec-x',1);assert academy.stats()['imported']==0
    academy.authorize('course','blk-x',1);assert academy.stats()['imported']==1;assert academy.materials(id)[0][1][0]['data']['text']=='Synthetic data';assert academy.course_node(id)['status']=='partial'
    with pytest.raises(PackageError):academy.authorize('course',id,1)
    b.update(revision=2,reason='revised');p=mk(tmp_path,manifest('pub-revision','Revised',operation='update'),[b]);academy.import_files([p]);assert academy.stats()['imported']==0

def test_demo_cannot_authorize(academy):
    academy.import_files([get('01-')]);
    with pytest.raises(PackageError):academy.authorize('demo','demo-sec',1)

def test_backup_restore_resources_history(academy,tmp_path):
    academy.import_files([OFF,get('01-'),get('06-')]);before=state(academy);path=backup(academy.db,tmp_path/'backup with spaces');academy.import_files([get('02-')]);assert state(academy)!=before
    old=restore(academy.store,path);assert old.exists();assert state(academy)==before and academy.stats()['planned']==32;assert check_db(academy.db)==3
    with closing(sqlite3.connect(old)) as db:assert db.execute('SELECT count(*) FROM academic_entities').fetchone()[0]>before['academic_entities']

def test_restore_invalid_preserves_data(academy,tmp_path):
    academy.import_files([OFF]);p=tmp_path/'bad.sqlite3';p.write_bytes(b'bad');before=state(academy)
    with pytest.raises(Exception):restore(academy.store,p)
    assert state(academy)==before

def test_backup_corrupt_blob_detected(academy,tmp_path):
    academy.import_files([get('01-'),get('06-')]);
    with academy.store.transaction() as db:db.execute("UPDATE academic_blobs SET bytes=x'00'")
    with pytest.raises(PackageError,match='Recurso'):backup(academy.db,tmp_path)

def test_fix02_v1_migration(tmp_path):
    p=tmp_path/'unicode Ё'/'sputnik.sqlite3';p.parent.mkdir();
    with sqlite3.connect(p) as db:
        db.execute('PRAGMA foreign_keys=ON')
        for sql in DDL:db.execute(sql)
        db.execute('PRAGMA user_version=1');db.execute("INSERT INTO settings VALUES('initial_curriculum_v1','1')");db.execute("INSERT INTO settings VALUES('custom','Москва́')")
        db.execute("INSERT INTO nodes VALUES('old-root',NULL,'level',1,1)");db.execute("INSERT INTO node_revisions(node_id,revision,title,status) VALUES('old-root',1,'A1','pending')")
        db.execute("INSERT INTO nodes VALUES('old-mod','old-root','module',1,1)");db.execute("INSERT INTO node_revisions(node_id,revision,title,status) VALUES('old-mod',1,'Old','pending')")
        db.execute("INSERT INTO nodes VALUES('old-lesson','old-mod','lesson',1,1)");db.execute("INSERT INTO node_revisions(node_id,revision,title,status) VALUES('old-lesson',1,'Old lesson','pending')");db.execute("INSERT INTO progress(lesson_id,visits) VALUES('old-lesson',3)")
    s=Store(p);a=Academy(s);assert check_db(s.db)==3;assert s.stats()['visited']==1;assert s.db.execute("SELECT value FROM settings WHERE key='custom'").fetchone()[0]=='Москва́';copies=list((p.parent/'backups').glob('before-schema2*'));assert len(copies)==1
    with closing(sqlite3.connect(copies[0])) as db:assert db.execute('PRAGMA user_version').fetchone()[0]==1
    a.import_files([OFF]);assert a.stats()['visited']==0 and s.stats()['visited']==1;s.close();s=Store(p);assert len(list((p.parent/'backups').glob('before-schema2*')))==1;assert Academy(s).stats()['planned']==32;s.close()

def test_sql_write_failure_rollback(academy):
    # inject SQLite failure after at least one insertion; rollback includes resource bytes and package rows
    academy.db.execute("CREATE TEMP TRIGGER fail_write BEFORE INSERT ON academic_revisions WHEN NEW.id='demo-q' BEGIN SELECT RAISE(ABORT,'Injected write failure'); END")
    before=state(academy)
    with pytest.raises(sqlite3.IntegrityError):academy.import_files([get('01-')]);
    assert state(academy)==before

@pytest.mark.parametrize('name',['valid-demo.most','valid-demo.sputnik'])
def test_historical_only(academy,name):
    p=ROOT/'examples'/name;assert validate_any(p)[0]['package_id'];
    with pytest.raises(PackageError):academy.import_files([p]);assert not academy.entries()

@pytest.mark.parametrize('kind',['duplicate','encrypted','symlink','script','nonfinite','duplicate_json','bad_unicode','depth','too_many','zip_ratio','truncated'])
def test_security_inputs(tmp_path,kind):
    m,c,b,h=load(get('01-'));raw=canonical(c);p=tmp_path/'unsafe.sputnik'
    if kind=='truncated':p.write_bytes(b'PK');
    else:
        if kind=='nonfinite':raw=raw.replace(b'"data":{}',b'"data":{"x":1e999}',1)
        if kind=='duplicate_json':raw=raw.replace(b'{"entities":',b'{"entities":[],"entities":',1)
        if kind=='bad_unicode':raw=raw.replace(b'"data":{}',b'"data":{"x":"\\ud800"}',1)
        if kind=='depth':raw=raw.replace(b'"data":{}',b'"data":{"x":'+b'['*50+b'0'+b']'*50+b'}',1)
        if kind=='zip_ratio':raw=b' '*1000000+raw
        m['content_sha256']=sha(raw)
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json',canonical(m));z.writestr('content.json',raw)
            if kind=='duplicate':z.writestr('content.json',raw)
            if kind=='script':z.writestr('a.js',b'alert(1)')
            if kind=='symlink':
                zi=zipfile.ZipInfo('resources/'+('0'*64)+'.png');zi.create_system=3;zi.external_attr=(0o120777<<16);z.writestr(zi,b'x')
            if kind=='too_many':
                for i in range(130):z.writestr('resources/'+f'{i:064x}'+'.png',b'x')
        if kind=='encrypted':
            b=bytearray(p.read_bytes());i=b.index(b'PK\x01\x02');b[i+8]|=1;p.write_bytes(b)
    with pytest.raises(PackageError):load(p)

def test_docx_recovery(tmp_path,academy):
    from sputnik.word_import import recover
    from PIL import Image
    # minimal synthetic DOCX, no academic content
    p=tmp_path/'Ё documento.docx';xml='''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Москва́</w:t></w:r></w:p><w:p><w:pPr><w:numPr/></w:pPr><w:r><w:t>Ё</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>R</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>S</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'''
    with zipfile.ZipFile(p,'w') as z:z.writestr('word/document.xml',xml)
    academy.import_files([OFF]);m,es,blobs,warnings=recover(p,'a1-official-l01');assert [e['data'].get('type') for e in es[1:]]==['heading','list','table'];assert all(e['editorial']=='draft' for e in es)
    pkg=mk(tmp_path,m,es,blobs);academy.import_files([pkg]);assert academy.stats()['imported']==0;assert academy.entry(es[1]['id'])['data']['text']=='Москва́'

def test_workflow_manual_exe_only():
    s=(ROOT/'.github/workflows/build-windows.yml').read_text(encoding='utf-8');assert 'workflow_dispatch:' in s and '\n  push:' not in s and '\n  pull_request:' not in s;assert 'path: dist/SPUTNIK.exe\n' in s and 'BUILD01-Validacion' in s and 'Get-FileHash' in s and 'SPUTNIK_REQUIRE_QT' in s

def test_failure_after_writes_rolls_back(academy,monkeypatch):
    real=academy._plan;calls=0
    def fail(batch,approve=False):
        nonlocal calls
        calls+=1;result=real(batch,approve)
        if calls==2:raise sqlite3.OperationalError('Injected disk full after writes')
        return result
    monkeypatch.setattr(academy,'_plan',fail);before=state(academy)
    with pytest.raises(sqlite3.OperationalError):academy.import_files([get('01-'),get('06-')])
    assert state(academy)==before;assert academy.history()[0]['backup'] and Path(academy.history()[0]['backup']).exists()

def test_interruption_uncommitted_database(tmp_path):
    p=tmp_path/'sputnik.sqlite3';s=Store(p);s.close()
    script='''import os,sys\nfrom sputnik.storage import Store\nfrom sputnik.academic import Academy\ns=Store(sys.argv[1]);a=Academy(s);batch=a.read_batch([sys.argv[2]]);s.db.execute('BEGIN IMMEDIATE');a._plan(batch);os._exit(17)'''
    result=subprocess.run([sys.executable,'-c',script,str(p),str(get('01-'))],cwd=ROOT);assert result.returncode==17
    s=Store(p);assert not Academy(s).entries();assert check_db(s.db)==3;s.close()

def test_migration_failure_preserves_schema1(tmp_path):
    p=tmp_path/'db.sqlite3'
    with sqlite3.connect(p) as db:
        for sql in DDL:db.execute(sql)
        db.execute('PRAGMA user_version=1');db.execute('CREATE TABLE unexpected(x)')
    before=p.read_bytes()
    with pytest.raises(PackageError,match='Esquema'):Store(p)
    assert p.read_bytes()==before

def test_backup_restore_schema1(tmp_path,academy):
    p=tmp_path/'old.sqlite3'
    with sqlite3.connect(p) as db:
        for sql in DDL:db.execute(sql)
        db.execute('PRAGMA user_version=1');db.execute("INSERT INTO settings VALUES('custom','before')")
    old=p.read_bytes();academy.import_files([OFF]);restore(academy.store,p);assert p.read_bytes()==old and academy.stats()['planned']==0 and academy.db.execute("SELECT value FROM settings WHERE key='custom'").fetchone()[0]=='before'

def test_cyclic_parent_rejected(academy,tmp_path):
    es=[entity('x','lesson','y','Bad'),entity('y','module','x','Bad')];p=mk(tmp_path,manifest('cyclic','Bad'),es)
    with pytest.raises(PackageError,match='Jerarquía'):academy.import_files([p])
    assert not academy.entries()

def test_historical_archive_not_counted(tmp_path):
    s=Store(tmp_path/'old.sqlite3',seed_file=BASE/'assets'/'legacy_curriculum.json');s.visit('a1-l03');a=Academy(s);assert s.stats()['planned']==17 and s.stats()['visited']==1
    assert a.stats()['planned']==a.stats()['visited']==0 and a.last() is None and not a.course_children('level-a1');a.import_files([OFF]);assert a.stats()['planned']==32 and a.stats()['visited']==0;s.close()

def test_bulk_extension_100(academy,tmp_path):
    academy.import_files([get('01-')]);ex=academy.entry('demo-ex','demo');ex={k:v for k,v in ex.items() if not k.startswith('_')};es=[]
    for i in range(100):
        e=copy.deepcopy(ex);e.update(id=f'demo-bulk-{i}',title=f'Actividad {i}');e['data']['prompt']=f'Technical prompt {i}';es.append(e)
    p=mk(tmp_path,manifest('demo-bulk','100 fixtures',scope='demo',operation='extend'),es);r=academy.import_files([p]);assert len(r[0]['added'])==100 and len([e for e in academy.entries('demo') if e['kind']=='exercise'])==101 and academy.entry('demo-block','demo')

def test_apparent_duplicate_warning(academy,tmp_path):
    academy.import_files([get('01-')]);e=academy.entry('demo-ex','demo');e={k:v for k,v in e.items() if not k.startswith('_')};e.update(id='demo-new-id',title='Título diferente');p=mk(tmp_path,manifest('demo-dups','Dup',scope='demo',operation='extend'),[e]);r=academy.import_files([p]);assert any('Contenido idéntico' in x for x in r[0]['warnings']);assert academy.entry('demo-ex','demo') and academy.entry('demo-new-id','demo')

def test_resource_bad_bytes(tmp_path):
    m,c,b,h=load(get('06-'));e=c['entities'][0];raw=b'not an image';hash=sha(raw);e['data'].update(sha256=hash,size=len(raw));p=tmp_path/'bad.sputnik'
    with pytest.raises(PackageError,match='Recurso inválido'):write(p,m,[e],{hash:raw})
