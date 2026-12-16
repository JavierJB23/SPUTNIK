"""Read-only presentation helpers. Persisted identifiers are never translated."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import PureWindowsPath
from html import escape

LABELS = dict(curriculum='Currículo',level='Nivel',module='Módulo',lesson='Lección',objective='Objetivo',section='Sección teórica',block='Bloque de contenido',exercise='Ejercicio',question='Pregunta',test='Test de lección',exam='Examen',annex='Anexo',resource='Recurso',reference='Referencia',lexeme='Unidad léxica',planned='Planificado',draft='Borrador',pending_review='Pendiente de revisión',reviewed='Revisado',published='Publicado',technical_fixture='Prueba técnica',archived='Archivado',not_started='No iniciado',approved='Aprobado',pending='Pendiente',rejected='Rechazado',imported='Importado correctamente',unchanged='Sin cambios',cancelled='Cancelado',rejected_or_rolled_back='Rechazado o revertido',course='Curso',demo='Demostración',incorporate='Incorporación',extend='Ampliación',update='Actualización',archive='Archivo',mixed='Operación mixta',available='Disponible',partial='Parcial',linguistic='Lingüística',pedagogical='Pedagógica',editorial='Editorial',single_choice='Elección única',written='Respuesta escrita',multiple_choice='Elección múltiple',matching='Relacionar',ordering='Ordenar',gap_fill='Completar huecos',translation='Traducción',declension='Declinación',conjugation='Conjugación',dictation='Dictado',reading='Comprensión escrita',listening='Comprensión oral',open='Respuesta abierta',dialogue='Diálogo',oral='Respuesta oral',heading='Título',paragraph='Párrafo',table='Tabla',list='Lista',example='Ejemplo',note='Nota',warning='Advertencia',rule='Regla',summary='Resumen',exception='Excepción',F='Fundamental',C='Complementario',A='Anticipo')
FIELDS=dict(description='Descripción',objectives='Objetivos',prerequisites='Prerrequisitos',prerequisite_text='Prerrequisitos',questions='Preguntas',classification='Clasificación',type='Tipo',text='Texto',text_ru='Texto ruso',text_ru_stressed='Texto ruso acentuado',transcription='Transcripción',translation='Traducción',source='Fuente',status='Estado',reviewer='Responsable',evidence='Evidencia',date='Fecha',prompt='Enunciado',options='Opciones',correct_option_id='Respuesta correcta',accepted_answers='Respuestas aceptadas',explanation='Explicación',difficulty='Dificultad',points='Puntuación',score='Puntuación',resource_ids='Recursos',theory_ids='Referencias teóricas',refs='Relaciones',references='Referencias',title='Título',title_ru='Título ruso',order='Orden',reason='Motivo',revision='Revisión',parent='Destino',archived='Archivado',data='Contenido',reviews='Revisiones',id='Identificador',sha256='SHA-256',size='Tamaño',licence='Licencia',license='Licencia',provenance='Procedencia',mime='Tipo de archivo',path='Ruta interna',rows='Filas',headers='Encabezados',items='Elementos',ru='Ruso',es='Español')

def tr(value):
    if value is None:return '—'
    if isinstance(value,bool):return 'Sí' if value else 'No'
    return LABELS.get(str(value),str(value))

def field(value):return FIELDS.get(value,LABELS.get(value,value.replace('_',' ').capitalize()))

def index_rows(rows):return {(e['_scope'],e['id']):e for e in rows}

def route(e,index):
    names=[]; seen=set()
    while e and (e['_scope'],e['id']) not in seen:
        seen.add((e['_scope'],e['id']));names.append(e['title']);e=index.get((e['_scope'],e['parent']))
    return ' / '.join(reversed(names))

def filtered(rows,scope=None,kind=None,state=None,query=''):
    idx=index_rows(rows);q=query.casefold().strip()
    return [e for e in rows if (not scope or e['_scope']==scope) and (not kind or e['kind']==kind) and (not state or ('archived' if e['archived'] else e['editorial'])==state) and q in (route(e,idx)+' '+e['id']+' '+e['title_ru']+' '+e['_date']+' r'+str(e['revision'])).casefold()]

def descendants(e,rows):
    byparent={}
    for r in rows:
        if r['_scope']==e['_scope'] and not r['archived']:byparent.setdefault(r['parent'],[]).append(r)
    pending=list(byparent.get(e['id'],[]));result=[];seen={e['id']}
    while pending:
        item=pending.pop(0)
        if item['id'] in seen:continue
        seen.add(item['id']);result.append(item);pending.extend(byparent.get(item['id'],[]))
    return result

def groups(e,rows):
    children=descendants(e,rows);idx=index_rows(rows);out=[[],[],[]]
    for r in children:
        kind=r['kind'];cur=r;seen=set()
        if kind in ('resource','reference'):
            while cur and cur['id'] not in seen and cur['id']!=e['id']:
                seen.add(cur['id'])
                if cur['kind'] in ('exercise','question','test','block','section'):
                    kind=cur['kind'];break
                cur=idx.get((r['_scope'],cur['parent']))
        if kind in ('section','block','resource','reference'):out[0].append(r)
        elif kind=='exercise':out[1].append(r)
        elif kind in ('test','question'):out[2].append(r)
    return out

def allowed_kinds(parent):
    from .exchange import PARENTS
    if parent and parent['archived']:return []
    return sorted(k for k,p in PARENTS.items() if (parent['kind'] if parent else None) in p and k!='resource')

def simple_edit(e,description=None,objectives=None,prereqs=None):
    """Overlay only explicitly edited fields; retain arbitrary structured properties."""
    result=deepcopy(e);d=result['data']
    if description is not None:d['description']=description
    if objectives is not None:d['objectives']=objectives
    if prereqs is not None:
        result['refs']=list(dict.fromkeys([x for x in result['refs'] if x not in d.get('prerequisites',[])]+prereqs));d['prerequisites']=prereqs
    return result

def value_text(value,technical=False,key=None):
    if isinstance(value,list):return '; '.join(value_text(x,technical,key) for x in value) if value else 'Ninguno'
    if isinstance(value,dict):return '; '.join(f'{field(k)}: {value_text(v,technical,k)}' for k,v in value.items()) or 'Sin datos'
    if key in ('type','status','classification','kind','editorial','scope','operation','result') or value is None or isinstance(value,bool):return tr(value) if not technical else str(value)
    return str(value)

def history_text(h,technical=False,include_items=True):
    raw=json.loads(h['details']);lines=[f"Operación {h['id']} · {h['created_at']}",f"Resultado: {tr(h['result'])}",f"Copia de seguridad: {'Sí' if h.get('backup') else 'No'}"]
    if isinstance(raw,list):
        for r in raw:
            lines.extend(['',r['title'],f"Paquete: {r['package_id']}",f"Archivo: {PureWindowsPath(r['file']).name}",f"Operación: {tr(r['operation'])} · Ámbito: {tr(r['scope'])} · Revisión: {r['revision']}",f"Resultado: {tr(r['result'])} · Recursos declarados: {r['resources']}"])
            destinations=[e['title'] for k in ('added','updated','unchanged') for e in r[k] if e['kind'] in ('level','module','lesson')]
            if destinations:lines.append('Destino: '+', '.join(destinations[:4])+(' y otros' if len(destinations)>4 else ''))
            for k,t in [('added','Incorporados'),('updated','Actualizados'),('unchanged','Sin cambios')]:
                entries=r[k];counts=Counter(e['kind'] for e in entries);lines.append(f"{t}: {len(entries)}"+(' ('+', '.join(f'{tr(a)}: {b}' for a,b in counts.items())+')' if counts else ''))
                if include_items:lines.extend('  • '+e['title']+' · '+tr(e['kind'])+' · revisión '+str(e['revision']) for e in entries)
            lines.extend('Advertencia: '+w for w in r['warnings']);lines.append('SHA-256: '+r['digest'])
    elif isinstance(raw,dict):
        for k,v in raw.items():lines.append(f"{ {'files':'Archivos','errors':'Errores','error':'Error'}.get(k,field(k)) }: {value_text(v)}")
    if technical:lines.extend(['','Datos técnicos:',json.dumps(raw,ensure_ascii=False,indent=2)])
    return '\n'.join(lines)
