"""Transactional academic repository. All newly managed resource bytes live in SQLite."""
import json, sqlite3, uuid, datetime, os, tempfile, hashlib
from pathlib import Path
from contextlib import closing
from .exchange import load, canonical, sha, PARENTS, PackageError, require, entity_check, resource_check, VERSION
DDL2=[
"CREATE TABLE academic_entities(scope TEXT NOT NULL,id TEXT NOT NULL,kind TEXT NOT NULL,current_revision INTEGER NOT NULL,PRIMARY KEY(scope,id),FOREIGN KEY(scope,id,current_revision) REFERENCES academic_revisions(scope,id,revision) DEFERRABLE INITIALLY DEFERRED)",
"CREATE TABLE academic_revisions(scope TEXT NOT NULL,id TEXT NOT NULL,revision INTEGER NOT NULL,payload TEXT NOT NULL,hash TEXT NOT NULL,package_id TEXT NOT NULL,package_revision INTEGER NOT NULL,approved_for_student INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(scope,id,revision),FOREIGN KEY(scope,id) REFERENCES academic_entities(scope,id))",
"CREATE TABLE academic_packages(scope TEXT NOT NULL,id TEXT NOT NULL,revision INTEGER NOT NULL,digest TEXT NOT NULL,manifest TEXT NOT NULL,filename TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(scope,id,revision))",
"CREATE TABLE academic_blobs(hash TEXT PRIMARY KEY,bytes BLOB NOT NULL)",
"CREATE TABLE academic_import_log(id INTEGER PRIMARY KEY,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,result TEXT NOT NULL,details TEXT NOT NULL,backup TEXT)",
"CREATE TABLE academic_visits(id TEXT PRIMARY KEY,visits INTEGER NOT NULL,last_opened TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
"CREATE VIEW academic_current AS SELECT e.scope,e.id,e.kind,e.current_revision,r.payload,r.approved_for_student,r.created_at FROM academic_entities e JOIN academic_revisions r ON r.scope=e.scope AND r.id=e.id AND r.revision=e.current_revision"
]

def check_db(db, versions=(1,2,3)):
    db.execute('PRAGMA trusted_schema=OFF')
    require([r[0] for r in db.execute('PRAGMA integrity_check')]==['ok'],'SQLite no íntegro'); require(not db.execute('PRAGMA foreign_key_check').fetchall(),'Referencias SQLite dañadas')
    v=db.execute('PRAGMA user_version').fetchone()[0]; require(v in versions,'Versión SQLite incompatible')
    expected={'nodes','node_revisions','settings','progress','sessions','responses','content_revisions'}
    if v>=2: expected|={'academic_entities','academic_revisions','academic_packages','academic_blobs','academic_import_log','academic_visits'}
    require(expected<={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")},'Tablas requeridas ausentes')
    # Accept only known table/view definitions, not an arbitrary executable SQLite schema.
    from .storage import DDL, DDL3
    known=DDL+(DDL2 if v>=2 else [])+(DDL3 if v==3 else [])
    actual={r[0]:r[1] for r in db.execute("SELECT name,sql FROM sqlite_master WHERE type IN ('table','view','trigger','index') AND name NOT LIKE 'sqlite_%'")}
    def norm(x):return ' '.join(x.split())
    expected_sql={sql.replace('UNIQUE INDEX','INDEX').split()[2].split('(')[0]:norm(sql) for sql in known}
    require({k:norm(x) for k,x in actual.items()}==expected_sql,'Esquema de copia no reconocido')
    if v>=2:
        blobs=set()
        for h,b in db.execute('SELECT hash,bytes FROM academic_blobs'):
            require(sha(b)==h,'Recurso almacenado dañado');blobs.add(h)
        for id,rev,scope,payload,h in db.execute('SELECT id,revision,scope,payload,hash FROM academic_revisions'):
            require(sha(payload.encode())==h,'Hash de revisión almacenada incorrecto');e=json.loads(payload)
            require(e['id']==id and e['revision']==rev,'Identidad de revisión incorrecta');entity_check(e,scope)
            if e['kind']=='resource' and not e['archived']:require(e['data']['sha256'] in blobs,'Faltan bytes de recurso')
    return v

def backup(db, directory, prefix='sputnik'):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    name=prefix+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]+'.sqlite3'; path=directory/name
    fd,tmp=tempfile.mkstemp(prefix='.backup-',dir=directory);os.close(fd)
    try:
        with closing(sqlite3.connect(tmp)) as dst: db.backup(dst); check_db(dst)
        os.replace(tmp,path); return path
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def backup_info(path):
    p=Path(path).resolve()
    with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as db:
        v=check_db(db)
        return {'schema':v,'size':p.stat().st_size,'modified':datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds')}

def restore(store,path):
    path=Path(path).resolve(); require(path!=store.path.resolve(),'No se puede restaurar la base activa sobre sí misma')
    # Stage a consistent source snapshot before modifying the live destination.
    with tempfile.TemporaryDirectory(prefix='sputnik-restore-') as d:
        stage=Path(d)/'snapshot.sqlite3'
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage)) as staged:
            check_db(src);src.backup(staged);v=check_db(staged)
        if v<3:
            from .storage import Store
            upgraded=Store(stage);upgraded.close()
        before=backup(store.db,store.path.parent/'backups','before-restore')
        with closing(sqlite3.connect(stage)) as src:
            check_db(src,(3,))
            try:src.backup(store.db);check_db(store.db,(3,))
            except BaseException:
                with closing(sqlite3.connect(before)) as recovery:recovery.backup(store.db)
                raise
    return before

def entity(id,kind,parent,title,*,order=0,title_ru='',revision=1,editorial='draft',data=None,refs=None,reason='Incorporación',references=None):
    return dict(id=id,kind=kind,parent=parent,title=title,title_ru=title_ru,order=order,revision=revision,editorial=editorial,reviews={x:{'status':'not_started'} for x in ('linguistic','pedagogical','editorial')},references=references or [],refs=refs or [],archived=False,data=data or {},reason=reason)

def manifest(id,title,*,scope='course',revision=1,operation='incorporate',dependencies=None,author='Diseño Sputnik',provenance='Registro local'):
    return dict(package_id=id,title=title,scope=scope,revision=revision,operation=operation,dependencies=dependencies or [],author=author,provenance=provenance)

class Academy:
    def __init__(self,store):self.store=store; self.db=store.db
    def entries(self,scope=None,archived=False):
        sql='SELECT * FROM academic_current'; args=[]
        if scope is not None:sql+=' WHERE scope=?'; args.append(scope)
        result=[]
        for row in self.db.execute(sql,args):
            e=json.loads(row['payload']); e['_scope']=row['scope'];e['_approved']=bool(row['approved_for_student']);e['_date']=row['created_at']
            if archived or not e['archived']:result.append(e)
        return sorted(result,key=lambda e:(e['order'],e['id']))
    def entry(self,id,scope='course'):
        row=self.db.execute('SELECT * FROM academic_current WHERE scope=? AND id=?',(scope,id)).fetchone()
        if row is None:return None
        e=json.loads(row['payload']);e['_scope']=scope;e['_approved']=bool(row['approved_for_student']);e['_date']=row['created_at'];return e
    def revisions(self,scope,id):return [dict(r) for r in self.db.execute('SELECT * FROM academic_revisions WHERE scope=? AND id=? ORDER BY revision DESC',(scope,id))]
    def history(self):return [dict(r) for r in self.db.execute('SELECT * FROM academic_import_log ORDER BY id DESC')]
    def packages(self):return [dict(r) for r in self.db.execute('SELECT * FROM academic_packages ORDER BY created_at DESC,id,revision DESC')]
    def log(self,result,details,backup_path=None):
        with self.store.transaction() as db: db.execute('INSERT INTO academic_import_log(result,details,backup) VALUES(?,?,?)',(result,canonical(details).decode(),str(backup_path) if backup_path else None))
    def read_batch(self,paths):
        require(bool(paths) and len(paths)<=32,'Selecciona entre 1 y 32 paquetes'); require(sum(Path(p).stat().st_size for p in paths)<=128*1024*1024,'Lote demasiado grande (128 MiB)')
        return [(Path(p).name,*load(p)) for p in paths]
    def _plan(self,batch,approve=False):
        # Actual write logic reused by preview and commit inside rollback/transaction.
        pending=list(batch); reports=[]; touched=set()
        while pending:
            ready=[]
            for i,(name,m,c,blobs,digest) in enumerate(pending):
                if all(self.db.execute('SELECT 1 FROM academic_packages WHERE scope=? AND id=? AND revision>=?',(m['scope'],d['id'],d['min_revision'])).fetchone() for d in m['dependencies']):
                    # Respect lower package revisions in same lot; explicit dependencies for cross-package references.
                    if not any(x[1]['scope']==m['scope'] and x[1]['package_id']==m['package_id'] and x[1]['revision']<m['revision'] for x in pending): ready.append(i)
            require(ready,'Dependencias de paquetes pendientes o cíclicas')
            i=min(ready,key=lambda i:(pending[i][1]['scope'],pending[i][1]['package_id'],pending[i][1]['revision'],pending[i][0])); name,m,c,blobs,digest=pending.pop(i)
            scope=m['scope']; pid=m['package_id']; rev=m['revision']; touched.add(scope)
            report={'file':name,'package_id':pid,'revision':rev,'title':m['title'],'format':m['schema_version'],'scope':scope,'operation':m['operation'],'author':m['author'],'provenance':m['provenance'],'dependencies':m['dependencies'],'added':[],'updated':[],'unchanged':[],'warnings':[],'resources':len(blobs),'digest':digest}
            existing=self.db.execute('SELECT digest FROM academic_packages WHERE scope=? AND id=? AND revision=?',(scope,pid,rev)).fetchone()
            latest=self.db.execute('SELECT max(revision) FROM academic_packages WHERE scope=? AND id=?',(scope,pid)).fetchone()[0]
            if existing:
                require(existing[0]==digest,f'Conflicto de paquete {pid} r{rev}');report['result']='unchanged'
                if latest>rev:report['warnings'].append(f'Ya instalada una revisión posterior: {latest}')
                reports.append(report);continue
            require(latest is None or rev>latest,f'Revisión obsoleta de paquete {pid}')
            index={(o['kind'],o['parent'],o['title'].casefold()):o['id'] for o in self.entries(scope)}
            by_content={(o['kind'],o['parent'],sha(canonical(o['data']))):o['id'] for o in self.entries(scope) if o['kind'] in ('exercise','question','block')}
            for e in c['entities']:
                id=e['id']; er=e['revision']; require(scope!='course' or not self.store.node(id),f'ID reservado por índice histórico: {id}'); payload=canonical(e).decode(); h=sha(payload.encode()); old=self.entry(id,scope)
                summary={'id':id,'kind':e['kind'],'title':e['title'],'parent':e['parent'],'editorial':e['editorial'],'revision':er,'archived':e['archived'],'reason':e['reason'],'hash':h,'preview':str(e['data'].get('text',e['data'].get('prompt',e['data'].get('description',''))))[:300]}
                if old:
                    require(old['kind']==e['kind'],f'Identidad reutilizada: {id}')
                    if er==old['revision']:
                        require(h==self.db.execute('SELECT hash FROM academic_revisions WHERE scope=? AND id=? AND revision=?',(scope,id,er)).fetchone()[0],f'Conflicto de entidad {id} r{er}');report['unchanged'].append(summary);continue
                    require(er==old['revision']+1,f'Revisión de entidad obsoleta o salto: {id}')
                    require(m['operation'] in ('update','archive','mixed'),f'Operación no autoriza actualizar {id}')
                    if m['operation']=='archive':require(e['archived'],'Operación archive solo permite archivar')
                    if old['editorial'] in ('planned','published') and e['editorial'] not in ('planned','published'):report['warnings'].append(f'{id}: la revisión nueva deja de mostrarse al alumno hasta revisión/autorización; la anterior se conserva.')
                    summary['previous_revision']=old['revision']; summary['changes']=[k for k in e if e[k]!=old.get(k)]; summary['before_title']=old['title']; report['updated'].append(summary)
                    self.db.execute('UPDATE academic_entities SET current_revision=? WHERE scope=? AND id=?',(er,scope,id))
                else:
                    require(er==1 and not e['archived'] and m['operation'] in ('incorporate','extend','mixed'),f'Alta no autorizada o revisión inicial inválida: {id}')
                    # Warn same kind/title/parent; never auto-merge.
                    key=(e['kind'],e['parent'],e['title'].casefold()); other=index.get(key)
                    if other:report['warnings'].append(f'Posible duplicado: {id} / {other}')
                    index[key]=id
                    if e['kind'] in ('exercise','question','block'):
                        ck=(e['kind'],e['parent'],sha(canonical(e['data'])));same=by_content.get(ck)
                        if same and same!=other:report['warnings'].append(f'Contenido idéntico con ID distinto: {id} / {same}')
                        by_content[ck]=id
                    report['added'].append(summary);self.db.execute('INSERT INTO academic_entities VALUES(?,?,?,?)',(scope,id,e['kind'],er))
                self.db.execute('INSERT INTO academic_revisions(scope,id,revision,payload,hash,package_id,package_revision,approved_for_student) VALUES(?,?,?,?,?,?,?,?)',(scope,id,er,payload,h,pid,rev,int(approve and scope=='course' and e['editorial']=='published' and not e['archived'])))
            for h,b in blobs.items(): self.db.execute('INSERT OR IGNORE INTO academic_blobs VALUES(?,?)',(h,b))
            self.db.execute('INSERT INTO academic_packages(scope,id,revision,digest,manifest,filename) VALUES(?,?,?,?,?,?)',(scope,pid,rev,digest,canonical(m).decode(),name));report['result']='imported';reports.append(report)
        for scope in touched:self._graph(scope)
        return reports
    def _graph(self,scope):
        rows={e['id']:e for e in self.entries(scope,True)}; active={k:e for k,e in rows.items() if not e['archived']}
        for id,e in active.items():
            p=e['parent']; require(p is None or p in active,f'Padre ausente/archivado: {id} → {p}'); require((active[p]['kind'] if p else None) in PARENTS[e['kind']],f'Jerarquía no válida: {id}')
            require(set(e['refs'])<=set(active),f'Referencias ausentes o archivadas: {id}: {set(e["refs"])-set(active)}');require(id not in e['refs'],'Autorreferencia')
        def lesson(e):
            while e and e['kind']!='lesson':e=active.get(e['parent'])
            return e['id'] if e else None
        for id,e in active.items():
            if e['kind']=='lesson':require(all(active[r]['kind']=='lesson' for r in e['data'].get('prerequisites',[])),'Prerrequisito no es lección')
            require(all(active[r]['kind']=='resource' for r in e['data'].get('resource_ids',[])),'Referencia no es recurso')
            require(all(active[r]['kind'] in ('section','block') for r in e['data'].get('theory_ids',[])),'Referencia no es teoría')
            if e['kind'] in ('exercise','question'):
                o=active[e['data']['objective_id']];require(o['kind']=='objective' and lesson(o)==lesson(e),'Objetivo de otra lección o tipo inválido')
            if e['kind'] in ('test','exam'):
                for q in e['data'].get('questions',[]):
                    require(active[q['id']]['kind']=='question' and self.db.execute('SELECT 1 FROM academic_revisions WHERE scope=? AND id=? AND revision=?',(scope,q['id'],q['revision'])).fetchone(),'Revisión de pregunta inexistente')
                    if e['kind']=='test':require(lesson(active[q['id']])==e['parent'],'Pregunta de otra lección en test')
            if e['kind']=='resource':require(self.db.execute('SELECT 1 FROM academic_blobs WHERE hash=?',(e['data']['sha256'],)).fetchone(),'Recurso no almacenado')
        # Parent graph is acyclic by allowed parent kinds; prerequisite graph explicit DFS.
        graph={id:set(e['data'].get('prerequisites',[])) for id,e in active.items() if e['kind']=='lesson'}
        from collections import deque,defaultdict
        downstream=defaultdict(list);counts={id:len(ds) for id,ds in graph.items()}
        for id,ds in graph.items():
            for dep in ds:downstream[dep].append(id)
        q=deque(id for id,n in counts.items() if n==0);done=0
        while q:
            id=q.popleft();done+=1
            for child in downstream[id]:
                counts[child]-=1
                if counts[child]==0:q.append(child)
        require(done==len(graph),'Ciclo de prerrequisitos')
    def preview(self,paths,approve=False):
        batch=self.read_batch(paths); self.db.execute('BEGIN IMMEDIATE')
        try:return self._plan(batch,approve)
        finally:self.db.rollback()
    def import_files(self,paths,approve=False,expected=None):
        bk=None
        try:
            batch=self.read_batch(paths); preview=self.preview(paths,approve)
            if expected is not None:require(preview==expected,'La previsualización ha cambiado; vuelve a comprobar')
            if any(r['result']=='imported' for r in preview):bk=backup(self.db,self.store.path.parent/'backups','before-import')
            with self.store.transaction() as db:
                result=self._plan(batch,approve);require(result==preview,'El plan ha cambiado; vuelve a comprobar')
                db.execute('INSERT INTO academic_import_log(result,details,backup) VALUES(?,?,?)',('imported' if bk else 'unchanged',canonical(result).decode(),str(bk) if bk else None))
            return result
        except Exception as e:
            try:self.log('rejected_or_rolled_back',{'files':[Path(p).name for p in paths],'error':str(e)},bk)
            except Exception:pass
            raise
    def authorize(self,scope,id,revision):
        e=self.entry(id,scope)
        require(e and scope=='course' and e['revision']==revision and e['editorial']=='published' and not e['archived'],'No se puede autorizar este estado o revisión')
        with self.store.transaction() as db:
            db.execute('UPDATE academic_revisions SET approved_for_student=1 WHERE scope=? AND id=? AND revision=?',(scope,id,revision))
            db.execute('INSERT INTO academic_import_log(result,details) VALUES(?,?)',('authorized',canonical({'id':id,'revision':revision}).decode()))
    def approved(self,e):return e and e['_scope']=='course' and not e['archived'] and e['editorial']=='published' and e['_approved']
    def materials(self,id,es=None):
        es=self.entries('course') if es is None else es; sections=[e for e in es if e['kind']=='section' and e['parent']==id and self.approved(e)]
        # The reader now resolves each reference independently; never reveal an unauthorized target.
        def ready(b):
            return self.approved(b)
        by_section={}
        for b in es:
            if b['kind']=='block' and ready(b):by_section.setdefault(b['parent'],[]).append(b)
        return [(s,by_section.get(s['id'],[])) for s in sections]
    def historical_index(self):
        return bool(self.store.db.execute("SELECT 1 FROM curriculum WHERE kind='module' AND (provenance='Índice del manual original' OR id='a1-m01') LIMIT 1").fetchone())
    def old_children(self,parent=None):
        rows=[dict(r) for r in self.store.children(parent)]
        if self.historical_index():
            # Preserve the legacy index and progress in the archive, never count/display it as current academic planning.
            if parent is not None:return []
            for r in rows:
                if r['title']=='A1':r.update(status='pending',provenance='Pendiente de incorporar el currículo académico de Sputnik.')
        return rows
    def course_children(self,parent=None,es=None):
        es=self.entries('course') if es is None else es; roots={e['id'] for e in es if e['kind']=='curriculum' and (e['editorial']=='planned' or self.approved(e))}; levels=[e for e in es if e['kind']=='level' and e['parent'] in roots and (e['editorial']=='planned' or self.approved(e))]
        if not levels:return self.old_children(parent)
        def adapt(e):return dict(id=e['id'],kind=e['kind'],title=e['title'],title_ru=e['title_ru'],sort_order=e['order'],status='partial' if e['kind']=='lesson' and any(bs for _,bs in self.materials(e['id'],es)) else 'planned',provenance='Currículo incorporado',official=True)
        if parent is None:
            names={e['title'] for e in levels}; return sorted([adapt(e) for e in levels]+[r for r in self.old_children() if r['title'] not in names],key=lambda r:(r['sort_order'],r['id']))
        if any(e['id']==parent for e in es):return [adapt(e) for e in es if e['parent']==parent and e['kind'] in ('module','lesson') and (e['editorial']=='planned' or self.approved(e))]
        # Historical levels that are not replaced remain accessible.
        return self.old_children(parent)
    def course_node(self,id):
        e=self.entry(id)
        if e and not e['archived'] and e['kind'] in ('level','module','lesson'):
            parent=None if e['kind']=='level' else e['parent']
            if parent is not None and not self.course_node(parent):return None
            return next((r for r in self.course_children(parent) if r['id']==id),None)
        r=self.store.node(id)
        if r and self.historical_index():return next((row for row in self.old_children() if row['id']==id),None)
        return dict(r) if r else None
    def visit(self,id):
        if self.entry(id):
            node=self.course_node(id);require(node and node['kind']=='lesson','Lección no disponible para consultar')
            with self.store.transaction() as db:db.execute('INSERT INTO academic_visits(id,visits) VALUES(?,1) ON CONFLICT(id) DO UPDATE SET visits=visits+1,last_opened=CURRENT_TIMESTAMP',(id,))
        else:self.store.visit(id)
    def stats(self):
        if not any(e.get('official') for e in self.course_children()):
            s=self.store.stats();s.update(imported=0,completed=0,sessions=0)
            if self.historical_index():s.update(planned=0,visited=0)
            return s
        es=self.entries('course')
        lessons=[l for level in self.course_children(es=es) for m in self.course_children(level['id'],es) for l in self.course_children(m['id'],es) if l.get('official')]
        visits={r[0] for r in self.db.execute('SELECT id FROM academic_visits')};return dict(planned=len(lessons),visited=sum(l['id'] in visits for l in lessons),completed=0,sessions=0,imported=sum(l['status']=='partial' for l in lessons))
    def last(self):
        if not any(e.get('official') for e in self.course_children()):return None if self.historical_index() else self.store.last_lesson()
        for row in self.db.execute('SELECT id FROM academic_visits ORDER BY last_opened DESC,rowid DESC'):
            n=self.course_node(row[0]);
            if n:return n
        return None
