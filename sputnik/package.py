"""Read-only technical validator for the draft format. No DB writes/extraction."""
from pathlib import Path
from zipfile import ZipFile, BadZipFile, ZIP_STORED, ZIP_DEFLATED
import json, hashlib, stat, zlib, struct
from jsonschema import Draft202012Validator, FormatChecker
from .paths import BASE

class PackageError(ValueError): pass
SCHEMA_VERSION = '1.0-draft.2'
LEGACY_VERSION = '1.0-draft.1'
MAX_FILE = 16 * 1024 * 1024

def require(ok, message):
    if not ok: raise PackageError(message)

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'Clave JSON duplicada: {key}')
        result[key] = value
    return result

def parse_json(raw):
    def no_constant(s): raise PackageError(f'Constante JSON inválida: {s}')
    try:
        data=json.loads(raw.decode('utf-8'),object_pairs_hook=unique_pairs,parse_constant=no_constant)
    except (UnicodeError, ValueError, RecursionError) as e: raise PackageError(f'JSON inválido: {e}') from e
    def depth(x,d=0):
        require(d<=40,'JSON demasiado profundo')
        if isinstance(x,dict):
            for k,v in x.items(): depth(k,d+1); depth(v,d+1)
        elif isinstance(x,list):
            for v in x: depth(v,d+1)
        elif isinstance(x,str):
            try: x.encode('utf-8')
            except UnicodeError as e: raise PackageError('Unicode inválido') from e
    depth(data)
    return data

def validate_schema(data,name,legacy=False):
    schema=json.loads((BASE/'schemas'/('legacy' if legacy else '')/f'{name}.schema.json').read_text(encoding='utf-8'))
    v=Draft202012Validator(schema,format_checker=FormatChecker())
    error=next(v.iter_errors(data),None)
    if error: raise PackageError(f'{name}: {error.json_path}: {error.message[:500]}')

def validate_package(path):
    path=Path(path)
    try:
        require(path.suffix.lower() in ('.sputnik','.most'),'Extensión requerida: .sputnik (o .most legado)')
        require(path.stat().st_size<=2*MAX_FILE,'Contenedor demasiado grande')
        with ZipFile(path) as z:
            entries=z.infolist()
            require(len(entries)==2 and {e.filename for e in entries}=={'manifest.json','content.json'},'Solo se admiten manifest.json y content.json, sin duplicados ni rutas')
            for e in entries:
                require(not e.is_dir() and stat.S_IFMT(e.external_attr>>16) in (0,stat.S_IFREG),'Entrada no regular')
                require(not e.flag_bits & 1,'Entrada cifrada no permitida')
                require(e.compress_type in (ZIP_STORED,ZIP_DEFLATED),'Compresión no permitida')
                require(0<e.file_size<=MAX_FILE and e.file_size<=max(1,e.compress_size)*200,'Tamaño o ratio de compresión no permitido')
            def read(name):
                with z.open(name) as f: data=f.read(MAX_FILE+1)
                require(len(data)<=MAX_FILE,'Archivo demasiado grande')
                return data
            m=parse_json(read('manifest.json'))
            legacy=path.suffix.lower()=='.most'
            validate_schema(m,'manifest',legacy)
            raw=read('content.json')
            require(hashlib.sha256(raw).hexdigest()==m['content_sha256'],'SHA-256 del contenido no coincide')
            c=parse_json(raw); validate_schema(c,'content',legacy)
    except (OSError,BadZipFile,RuntimeError,NotImplementedError,OverflowError,zlib.error,struct.error,EOFError) as e: raise PackageError(f'No se puede leer el paquete: {e}') from e
    t=m['target']; level, module, lesson=c['level'],c['module'],c['lesson']
    require((t['level_id'],t['module_id'],t['lesson_id'])==(level['id'],module['id'],lesson['id']),'Destino del manifiesto incoherente')
    require(module['level_id']==level['id'] and lesson['module_id']==module['id'],'Jerarquía inválida')
    require(not lesson['prerequisites'],'El piloto autónomo no admite prerrequisitos externos')
    all_ids=set()
    def add(id):
        require(id not in all_ids,f'ID duplicado: {id}'); all_ids.add(id)
    for n in (level,module,lesson): add(n['id'])
    objectives=set()
    for o in lesson['objectives']: add(o['id']); objectives.add(o['id'])
    theory=set(); caps=set()
    for section in c['theory']:
        caps.add('theory.basic'); add(section['id']); theory.add(section['id'])
        for b in section['blocks']:
            add(b['id']); theory.add(b['id'])
            if b['type']=='table': require(all(len(r)==len(b['headers']) for r in b['rows']),'Tabla no rectangular')
    require(len({s['order'] for s in c['theory']})==len(c['theory']),'Orden de secciones repetido')
    for q in c['practice']+c['test_questions']:
        add(q['id']); require(q['objective_id'] in objectives,'Objetivo inexistente')
        require(set(q['theory_ids'])<=theory,'Referencia teórica inexistente')
        caps.add('activity.'+q['type'])
        if q['type']=='single_choice':
            opts=[o['id'] for o in q['options']]; require(len(opts)==len(set(opts)),'Opciones con ID duplicado')
            require(len({o['text'] for o in q['options']})==len(opts),'Opciones textuales duplicadas')
            require(q['correct_option_id'] in opts,'Solución no corresponde a una opción')
    pool={(q['id'],q['revision']) for q in c['test_questions']}
    for exam in c['tests']:
        caps.add('exam.basic'); add(exam['id']); refs=[(q['id'],q['revision']) for q in exam['questions']]
        require(len(refs)==len(set(refs)) and set(refs)<=pool,'Preguntas de examen duplicadas o inexistentes')
    require(caps==set(m['required_capabilities']),'Capacidades declaradas no coinciden con el contenido')
    validate_editorial(m,c,legacy)
    return m,c


def validate_editorial(m,c,legacy=False):
    status=m['editorial_status']; p=c['provenance']
    reserved=any(n['id']=='level-demo' or n['id'].startswith('demo-') for n in (c['level'],c['module'],c['lesson']))
    require(not reserved or status=='technical_fixture','Identificadores reservados de demostración no publicables')
    if legacy:
        require((status,p['audit_status']) in {('technical_fixture','technical_only'),('draft','pending')},'Legado editorial incoherente o revisión no trazable: regenerar en draft.2')
        if status=='technical_fixture': require(all(n['status']!='available' for n in (c['level'],c['module'],c['lesson'])),'Fixture legado no puede declararse disponible')
        return
    states={k:v['status'] for k,v in p['reviews'].items()}
    l,g,e=(states[k] for k in ('linguistic','pedagogical','editorial'))
    if p['origin_kind']=='technical':
        require(status=='technical_fixture' and all(v=={'status':'not_started'} for v in p['reviews'].values()),'Fixture técnico no puede declarar revisiones académicas')
        require(not p['references'] and all(n['status']!='available' for n in (c['level'],c['module'],c['lesson'])),'Fixture no puede declararse académico disponible ni citar revisión académica')
        return
    require(status!='technical_fixture','Origen académico incompatible con fixture')
    if status=='draft':
        require(l==g==e=='not_started','Borrador sin revisiones iniciadas')
    elif status=='pending_review':
        require(e!='approved' and (l,g)!=('approved','approved') and any(v!='not_started' for v in (l,g)),'Pendiente: debe haber revisión académica iniciada e incompleta')
        require(e=='not_started','Autorización editorial requiere ambas revisiones aprobadas')
    elif status=='reviewed':
        require(l==g=='approved' and e!='approved','Revisado exige revisión lingüística y pedagógica; publicación separada')
    elif status=='published':
        require(l==g==e=='approved','Publicado exige las tres aprobaciones')
    if 'approved' in (l,g): require(bool(p['references']) and all(all(v.strip() for v in ref.values()) for ref in p['references']),'Revisión aprobada sin referencias declaradas')
    for r in p['reviews'].values():
        if r['status'] in ('approved','rejected'):
            require(all(r[k].strip() for k in ('reviewer','evidence')),'Evidencia de revisión vacía')
