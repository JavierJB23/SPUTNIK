import sys, copy, io, json, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sputnik.academic import entity,manifest
from sputnik.exchange import write,sha,canonical
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; EX=ROOT/'examples'/'block02'
def E(id,kind,parent,title,**kw):return entity('demo-'+id,kind,'demo-'+parent if parent else None,title,editorial='technical_fixture',**kw)
def M(id,**kw):return manifest('demo-'+id,'PRUEBA TÉCNICA · '+id,scope='demo',**kw)
def save(name,m,es,blobs=None):return write(EX/(name+'.sputnik'),m,es,blobs)
root=E('root','curriculum',None,'Prueba técnica');level=E('level','level','root','Nivel de prueba');module=E('module','module','level','Módulo de prueba');lesson=E('lesson','lesson','module','Lección sintética',data={'prerequisites':[]});goal=E('obj','objective','lesson','Objetivo sintético');sec=E('sec','section','lesson','Sección de prueba');block=E('block','block','sec','Tabla técnica',data={'type':'table','headers':['RU','ES'],'rows':[['Ё','Unicode'],['Москва́','Acento combinante']]});q=E('q','question','lesson','Pregunta de prueba',refs=['demo-obj','demo-block'],data={'type':'single_choice','prompt':'Identifica el símbolo de prueba','objective_id':'demo-obj','options':[{'id':'a','text':'Ё'},{'id':'b','text':'X'}],'correct_option_id':'a','points':1,'explanation':'Fixture, sin valor académico'});ex=E('ex','exercise','lesson','Actividad de prueba',refs=['demo-obj'],data={'type':'written','prompt':'Introduce el símbolo indicado: ё','objective_id':'demo-obj','accepted':['ё'],'points':1});test=E('test','test','lesson','Test sintético',refs=['demo-q'],data={'questions':[{'id':'demo-q','revision':1}]})
dep=[{'id':'demo-full','min_revision':1}]
save('01-leccion-tecnica',M('full'),[root,level,module,lesson,goal,sec,block,q,ex,test]);
extra=copy.deepcopy(ex);extra.update(id='demo-ex2',title='Actividad adicional');save('02-ampliacion-ejercicios',M('extra-ex',operation='extend',dependencies=dep),[extra]);
newblock=E('block2','block','sec','Párrafo adicional',data={'type':'paragraph','text':'Contenido sintético de prueba · Москва́'});save('03-ampliacion-teoria',M('extra-theory',operation='extend',dependencies=dep),[newblock]);
q2=copy.deepcopy(q);q2.update(revision=2,reason='Ajuste técnico del enunciado');q2['data']['prompt']='Selecciona el símbolo Ё (prueba)';save('04-actualizacion-pregunta',M('question-update',operation='update',dependencies=dep),[q2]);
s2=copy.deepcopy(sec);s2.update(revision=2,title='Sección técnica revisada',reason='Ajuste de título');save('05-actualizacion-seccion',M('section-update',operation='update',dependencies=dep),[s2]);
b=io.BytesIO();Image.new('RGB',(16,16),(20,45,64)).save(b,'PNG');raw=b.getvalue();h=sha(raw);r=E('resource','resource','sec','Imagen técnica',data={'mime':'image/png','sha256':h,'size':len(raw),'license':'Creado por Diseño Sputnik para pruebas','source':'Generación técnica'});save('06-recurso-valido',M('resource',operation='extend',dependencies=dep),[r],{h:raw});
x=copy.deepcopy(extra);x.update(revision=2,title='Actividad adicional revisada',reason='Revisión superior');save('07-revision-superior',M('extra-ex',revision=2,operation='update',dependencies=[{'id':'demo-extra-ex','min_revision':1}]),[x]);
old=copy.deepcopy(q);save('08-revision-obsoleta',M('obsolete',operation='update',dependencies=dep),[old]);
(EX/'09-duplicado.sputnik').write_bytes((EX/'01-leccion-tecnica.sputnik').read_bytes());
x=copy.deepcopy(root);x['title']='Conflicto intencionado';save('10-conflicto',M('full'),[x]);
save('11-dependencia-ausente',M('missing',operation='extend',dependencies=[{'id':'demo-absent','min_revision':1}]),[newblock]);
def invalid(name,fn):
    with zipfile.ZipFile(EX/'01-leccion-tecnica.sputnik') as z:m=json.loads(z.read('manifest.json'));c=json.loads(z.read('content.json'))
    extra=fn(m,c); raw=canonical(c)
    if name!='12-hash-incorrecto':m['content_sha256']=sha(raw)
    with zipfile.ZipFile(EX/(name+'.sputnik'),'w') as z:
        z.writestr('manifest.json',canonical(m));z.writestr('content.json',raw)
        if extra:z.writestr(extra,b'unsafe')
invalid('12-hash-incorrecto',lambda m,c:c['entities'][0].update(title='Alterado'))
invalid('13-ruta-insegura',lambda m,c:'../escape.txt')
invalid('14-editorial-incoherente',lambda m,c:c['entities'][0].update(editorial='published'))
invalid('15-capacidad-incompatible',lambda m,c:m['capabilities'].append('execute.javascript'))
# additional missing ref
bad=copy.deepcopy(extra);bad['id']='demo-orphan';bad['parent']='demo-absent';save('16-padre-ausente',M('orphan',operation='extend',dependencies=dep),[bad]);
