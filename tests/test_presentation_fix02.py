import json,copy,hashlib
from collections import Counter
from pathlib import Path
import pytest
from sputnik.presentation import tr,filtered,route,index_rows,groups,allowed_kinds,simple_edit,history_text
from sputnik.storage import Store
from sputnik.academic import Academy,entity
from sputnik.exchange import KINDS,ACTIVITIES,PARENTS
from sputnik.paths import BASE
EX=BASE.parent/'examples'/'block02'
OFF=EX/'SPUTNIK_CURRICULO_A1_v1.1.sputnik'
@pytest.fixture
def academy(tmp_path):
    s=Store(tmp_path/'perfil русский'/'sputnik.sqlite3');a=Academy(s);yield a;s.close()

@pytest.mark.parametrize('key',sorted(KINDS|ACTIVITIES|{'planned','draft','pending_review','reviewed','published','technical_fixture','archived','not_started','imported','unchanged','rejected','cancelled'}))
def test_localized_labels(key):
    assert tr(key)!=key and '_' not in tr(key)

def test_hierarchy_and_filters(academy):
    academy.import_files([OFF]);rows=academy.entries();idx=index_rows(rows)
    assert len(rows)==155 and len(filtered(rows,kind='lesson'))==32
    l=idx['course','a1-official-l01'];assert 'El alfabeto cirílico' in route(l,idx);assert 'Primer contacto' in route(l,idx)
    assert len(filtered(rows,scope='demo'))==0
    assert len(filtered(rows,kind='lesson',state='planned',query='alfabeto cirílico'))==1
    assert [len(g) for g in groups(l,rows)]==[0,0,1]
    assert len(filtered(rows,kind='objective'))==64
    assert len(filtered(rows,kind='exam'))==9
    assert len(filtered(rows,kind='annex'))==8

def test_contextual_creation(academy):
    assert allowed_kinds(None)==['curriculum'];academy.import_files([OFF]);rows=academy.entries()
    for e in rows:
        assert set(allowed_kinds(e))=={k for k,p in PARENTS.items() if e['kind'] in p and k!='resource'}
    l=academy.entry('a1-official-l01');l['archived']=True;assert allowed_kinds(l)==[]

def test_simple_preservation(academy):
    academy.import_files([OFF]);l=academy.entry('a1-official-l02');old=copy.deepcopy(l)
    l['data']['arbitrary']={'deep':['Москва́','Ё']};edited=simple_edit(l,'Descripción', ['Objetivo'],[])
    assert l['data']['curriculum_fields']==old['data']['curriculum_fields']==edited['data']['curriculum_fields']
    assert edited['data']['arbitrary']==l['data']['arbitrary'];assert edited['id']==l['id'] and edited['revision']==l['revision'];assert edited['data']['objectives']==['Objetivo'];assert edited['data']['prerequisites']==[]
    assert set(edited['refs'])==set(l['refs'])-set(l['data']['prerequisites'])
    assert l['data']['objectives']==old['data']['objectives']

def test_imported_history_in_spanish(academy):
    academy.import_files([OFF]);h=academy.history()[0];t=history_text(h)
    assert 'Importado correctamente' in t and 'Lección: 32' in t and 'Módulo: 8' in t and '155' in t
    assert '"added"' not in t and '"scope"' not in t and 'SHA-256' in t
    assert '"added"' in history_text(h,True)
    assert h['details']==academy.history()[0]['details']

def test_demo_grouping_no_course_contamination(academy):
    academy.import_files([OFF]);before=academy.stats();academy.import_files([next(EX.glob(f'{n:02d}-*')) for n in range(1,8)])
    rows=academy.entries();lesson=next(e for e in rows if e['_scope']=='demo' and e['kind']=='lesson');g=groups(lesson,rows)
    assert all(x['_scope']=='demo' for group in g for x in group)
    assert any(e['kind']=='exercise' for e in g[1]) and any(e['kind']=='question' for e in g[2]);assert academy.stats()==before

def test_reopen_imported_database_no_reimport(tmp_path):
    p=tmp_path/'perfil.sqlite3';s=Store(p);a=Academy(s);a.import_files([OFF]);a.visit('a1-official-l01');s.db.execute("INSERT INTO settings VALUES('student_name','Javier')");s.db.commit();snapshot=list(s.db.iterdump());s.close()
    s=Store(p);a=Academy(s);assert list(s.db.iterdump())==snapshot;assert len(a.entries())==155;assert a.stats()['visited']==1 and a.stats()['completed']==0;assert len(a.history())==1;assert len(a.revisions('course','a1-official-l01'))==1;s.close()
