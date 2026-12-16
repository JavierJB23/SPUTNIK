"""Operational exchange candidate 1.0-rc.1. No extraction, no executable content."""
import hashlib, json, math, re, stat, io, wave
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
from jsonschema import Draft202012Validator, FormatChecker
from .package import PackageError, require, parse_json, validate_package
from .paths import BASE
VERSION='1.0-rc.1'
MAX_FILE=16*1024*1024; MAX_TOTAL=64*1024*1024; MAX_ENTRIES=128
ID=r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$'
KINDS={'curriculum','level','module','lesson','objective','section','block','exercise','question','test','exam','annex','resource','reference','lexeme'}
PARENTS={'curriculum':{None},'level':{'curriculum'},'module':{'level'},'lesson':{'module'},'objective':{'lesson'},'section':{'lesson'},'block':{'section'},'exercise':{'lesson'},'question':{'lesson'},'test':{'lesson'},'exam':{'module','level'},'annex':{'level'},'resource':{'lesson','section','block','exercise','question','annex'},'reference':{'curriculum','level','module','lesson','section','block','exercise','question','annex','lexeme'},'lexeme':{'level'}}
ACTIVITIES={'single_choice','written','multiple_choice','matching','ordering','gap_fill','translation','declension','conjugation','dictation','reading','listening','open','dialogue','oral'}
CAPS={'curriculum','theory.structured','activity.storage','assessment.storage','resource.image','resource.audio','metadata','lexicon.storage'}
CAP_BY_KIND={**dict.fromkeys(['curriculum','level','module','lesson','objective'],'curriculum'),**dict.fromkeys(['section','block'],'theory.structured'),**dict.fromkeys(['exercise','question'],'activity.storage'),**dict.fromkeys(['test','exam'],'assessment.storage'),'annex':'metadata','reference':'metadata','lexeme':'lexicon.storage'}
FORMATS={'png':'image/png','jpg':'image/jpeg','wav':'audio/wav'}

def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def sha(x): return hashlib.sha256(x).hexdigest()
@lru_cache(maxsize=3)
def validator(name):
    s=json.loads((BASE/'schemas'/f'rc1-{name}.schema.json').read_text(encoding='utf-8'))
    return Draft202012Validator(s,format_checker=FormatChecker())

def schema(x,name):
    err=next(validator(name).iter_errors(x),None)
    require(err is None, f'{name}: {err.json_path}: {err.message[:400]}' if err else '')

def finite(x):
    if isinstance(x,float): require(math.isfinite(x),'Número no finito')
    elif isinstance(x,dict):
        for v in x.values(): finite(v)
    elif isinstance(x,list):
        for v in x: finite(v)

def editorial(e,scope):
    state=e['editorial']; r=e['reviews']; l,p,a=(r[k]['status'] for k in ('linguistic','pedagogical','editorial'))
    require((scope=='demo')==(state=='technical_fixture'),'Ámbito técnico y estado incompatibles')
    if state in ('technical_fixture','draft','planned'): require(l==p==a=='not_started','Estado sin revisiones')
    elif state=='pending_review': require(a=='not_started' and (l,p)!=('approved','approved') and (l,p)!=('not_started','not_started'),'Revisión pendiente incoherente')
    elif state=='reviewed': require(l==p=='approved' and a!='approved','Revisado incoherente')
    elif state=='published': require(l==p==a=='approved','Publicado exige tres aprobaciones')
    if state=='planned': require(e['kind'] in {'curriculum','level','module','lesson','objective','test','exam','annex','reference'},'Planificación no es material redactado')
    if 'approved' in (l,p): require(bool(e['references']),'Revisión sin referencias')
    for v in r.values():
        if v['status'] in ('approved','rejected'): require(all(v.get(k,'').strip() for k in ('reviewer','evidence','date')),'Revisión sin trazabilidad')
        if v['status']=='not_started': require(set(v)=={'status'},'Revisión no iniciada con evidencias')

def entity_check(e,scope):
    schema(e,'entity'); editorial(e,scope); finite(e)
    require((scope=='demo')==e['id'].startswith('demo-'),'IDs demo- reservados para demostración')
    d=e['data']; k=e['kind']
    require(e['revision']<=9223372036854775807 and e['order']<=9223372036854775807,'Número fuera de rango SQLite')
    require(bool(e['title'].strip() and e['reason'].strip()),'Título y motivo no pueden estar vacíos')
    for key in ('description','prerequisite_text','text_ru','text_ru_stressed','transcription','translation','source','classification'):
        if key in d:require(isinstance(d[key],str),f'{key} debe ser texto')
    if 'classification' in d:require(d['classification'] in ('F','C','A'),'Clasificación F/C/A no válida')
    for key in ('objectives','resource_ids','theory_ids'):
        if key in d:require(isinstance(d[key],list) and all(isinstance(v,str) for v in d[key]),f'{key} debe ser lista de textos')
    for key in ('resource_ids','theory_ids'):
        if key in d:require(set(d[key])<=set(e['refs']),f'{key} debe estar en refs')
    if 'curriculum_fields' in d:
        require(isinstance(d['curriculum_fields'],dict) and all(isinstance(v,dict) and set(v)=={'label','value'} and all(isinstance(x,str) for x in v.values()) for v in d['curriculum_fields'].values()),'Campos curriculares inválidos')
    if e['editorial']=='planned':
        require(k not in ('section','block','exercise','question','resource','lexeme'),'Material no puede ser planificación')
    if k=='block':
        t=d.get('type'); require(t in {'heading','paragraph','list','table','example','rule','exception','note','warning','summary'},'Tipo de bloque no admitido')
        if t=='table':
            h=d.get('headers'); rows=d.get('rows'); require(isinstance(h,list) and bool(h) and all(isinstance(v,str) for v in h) and isinstance(rows,list) and all(isinstance(r,list) and len(r)==len(h) and all(isinstance(v,str) for v in r) for r in rows),'Tabla no rectangular o celda no textual')
        elif t=='list': require(isinstance(d.get('items'),list) and all(isinstance(v,str) for v in d['items']),'Lista inválida')
        elif t=='example': require(all(isinstance(d.get(x),str) and d[x] for x in ('ru','es')),'Ejemplo bilingüe incompleto')
        else: require(isinstance(d.get('text'),str) and bool(d['text'].strip()),'Bloque sin texto')
    if k in ('exercise','question'):
        t=d.get('type'); require(t in ACTIVITIES,'Modalidad no admitida')
        require(isinstance(d.get('prompt'),str) and bool(d['prompt'].strip()),'Enunciado obligatorio')
        require(isinstance(d.get('points'),(int,float)) and not isinstance(d['points'],bool) and d['points']>=0,'Puntuación inválida')
        require(isinstance(d.get('objective_id'),str) and d['objective_id'] in e['refs'],'Objetivo obligatorio en refs')
        if t=='single_choice':
            opts=d.get('options'); require(isinstance(opts,list) and len(opts)>=2 and all(isinstance(o,dict) and isinstance(o.get('id'),str) and isinstance(o.get('text'),str) for o in opts),'Opciones inválidas')
            require(len({o['id'] for o in opts})==len(opts)==len({o['text'] for o in opts}) and d.get('correct_option_id') in {o['id'] for o in opts},'Solución u opciones incoherentes')
        elif t=='written': require(isinstance(d.get('accepted'),list) and bool(d['accepted']) and all(isinstance(a,str) and a for a in d['accepted']),'Variantes escritas obligatorias')
        else: require('solution' in d or 'rubric' in d,'Solución o rúbrica obligatoria (almacenamiento pendiente de motor)')
    if k=='resource':
        require(isinstance(d.get('source'),str) and d['source'].strip(),'Procedencia de recurso obligatoria')
        require(d.get('mime') in FORMATS.values() and isinstance(d.get('sha256'),str) and re.fullmatch('[a-f0-9]{64}',d['sha256']) and type(d.get('size')) is int and 0<d['size']<=MAX_FILE and isinstance(d.get('license'),str) and d['license'].strip(),'Metadatos de recurso inválidos')
    if k=='lesson': require(isinstance(d.get('prerequisites',[]),list) and all(isinstance(i,str) and i in e['refs'] for i in d.get('prerequisites',[])),'Prerrequisitos deben estar en refs')
    if k in ('test','exam') and 'questions' in d:
        require(isinstance(d['questions'],list) and all(isinstance(q,dict) and set(q)=={'id','revision'} and isinstance(q['id'],str) and q['id'] in e['refs'] and type(q['revision']) is int and q['revision']>=1 for q in d['questions']),'Referencias de evaluación inválidas')
        require(len({(q['id'],q['revision']) for q in d['questions']})==len(d['questions']),'Pregunta de evaluación repetida')
        if e['editorial']=='planned':require(not d['questions'],'Evaluación planificada no debe contener preguntas')
    return 'resource.audio' if k=='resource' and d['mime']=='audio/wav' else 'resource.image' if k=='resource' else CAP_BY_KIND[k]

def resource_check(e,raw):
    d=e['data']; require(len(raw)==d['size'] and sha(raw)==d['sha256'],'Hash/tamaño recurso incorrecto')
    try:
        if d['mime']=='audio/wav':
            with wave.open(io.BytesIO(raw)) as w: require(w.getnchannels() in (1,2) and w.getnframes()>0 and w.getframerate()<=192000,'WAV no compatible'); require(len(w.readframes(w.getnframes()))==w.getnframes()*w.getnchannels()*w.getsampwidth(),'WAV truncado')
        else:
            from PIL import Image
            with Image.open(io.BytesIO(raw)) as im:
                require(im.format==('PNG' if d['mime']=='image/png' else 'JPEG') and im.width*im.height<=16000000,'Imagen incompatible o excesiva'); im.verify()
    except Exception as exc: raise PackageError(f'Recurso inválido: {exc}') from exc

def load(path):
    path=Path(path)
    try:
        require(path.suffix.lower()=='.sputnik','Extensión operativa .sputnik requerida')
        require(path.stat().st_size<=MAX_TOTAL,'ZIP demasiado grande')
        with ZipFile(path) as z:
            infos=z.infolist(); names=[i.filename for i in infos]
            require(2<=len(infos)<=MAX_ENTRIES and len(names)==len(set(names)) and sum(i.file_size for i in infos)<=MAX_TOTAL,'Número, duplicados o tamaño ZIP inválido')
            for i in infos:
                require(i.filename in ('manifest.json','content.json') or re.fullmatch(r'resources/[a-f0-9]{64}\.(png|jpg|wav)',i.filename),'Ruta o extensión no permitida')
                require(not i.is_dir() and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) and not i.flag_bits&1 and i.compress_type in (ZIP_STORED,ZIP_DEFLATED),'Entrada no regular, cifrada o compresión incompatible')
                require(0<i.file_size<=MAX_FILE and i.file_size<=max(1,i.compress_size)*200,'Tamaño/ratio excesivo')
            require({'manifest.json','content.json'}<=set(names),'Faltan JSON obligatorios')
            m=parse_json(z.read('manifest.json')); schema(m,'manifest'); raw=z.read('content.json'); require(sha(raw)==m['content_sha256'],'Hash del contenido incorrecto')
            c=parse_json(raw); schema(c,'content'); finite(c)
            ids=set(); caps=set(); blobs={}; expected={'manifest.json','content.json'}
            for e in c['entities']:
                require(e['id'] not in ids,'ID repetido en paquete'); ids.add(e['id']); caps.add(entity_check(e,m['scope']))
                if e['kind']=='resource' and not e['archived']:
                    d=e['data']; ext=next(k for k,v in FORMATS.items() if v==d['mime']); name=f"resources/{d['sha256']}.{ext}"; expected.add(name); require(name in names,'Recurso ausente'); b=z.read(name); resource_check(e,b); blobs[d['sha256']]=b
            require(set(names)==expected,'Entradas sin declarar'); require(set(m['capabilities'])==caps,'Capacidades incoherentes o desconocidas')
            return m,c,blobs,sha(canonical({**m,'content_sha256':sha(canonical(c))})+canonical(c))
    except PackageError: raise
    except Exception as exc: raise PackageError(f'Paquete inválido: {exc}') from exc

def write(path,manifest,entities,blobs=None):
    """Author helper, validates on reload; writes ZIP_STORED to avoid ratio limit."""
    from zipfile import ZipFile
    m=dict(manifest); c={'entities':entities}; raw=canonical(c); m['content_sha256']=sha(raw); m['schema_version']=VERSION
    m['capabilities']=sorted({entity_check(e,m['scope']) for e in entities})
    with ZipFile(path,'w',compression=ZIP_STORED) as z:
        z.writestr('manifest.json',canonical(m)); z.writestr('content.json',raw)
        for e in entities:
            if e['kind']=='resource' and not e['archived']:
                d=e['data']; ext=next(k for k,v in FORMATS.items() if v==d['mime']); name=f"resources/{d['sha256']}.{ext}"
                if name not in z.namelist(): z.writestr(name,(blobs or {})[d['sha256']])
    return load(path)

def validate_any(path):
    """Historical formats validate only; never auto-convert or publish."""
    try:
        require(Path(path).suffix.lower() in ('.sputnik','.most') and Path(path).stat().st_size<=MAX_TOTAL,'Extensión o tamaño no permitido')
        with ZipFile(path) as z:
            info=z.getinfo('manifest.json'); require(info.file_size<=MAX_FILE and info.file_size<=max(1,info.compress_size)*200,'Manifiesto excesivo'); m=parse_json(z.read(info))
    except Exception as e: raise PackageError(str(e)) from e
    if m.get('schema_version')==VERSION: return load(path)[:2]
    return validate_package(path)
