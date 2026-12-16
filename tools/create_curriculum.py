"""Extract exact planning, never create lesson material."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sputnik.academic import entity,manifest
from sputnik.exchange import write,sha
ROOT=Path(__file__).resolve().parents[1]; SRC=ROOT/'sources'/'SPUTNIK_CURRICULO_A1_v1.1_OFICIAL.txt'
NAME='SPUTNIK_CURRICULO_A1_v1.1.sputnik'
# Fingerprint of the approved 15/12/2026 source, independently matched to
# the original BUILD01 package and the official document. Never hash normalized text.
APPROVED_SOURCE_SHA256='a3d366c52a15e6ce322c92bf374f41d2acfca69903142408b7576d746e486464'

class CurriculumIntegrityError(ValueError):
    """The document is not the exact approved byte sequence."""

def normalize_text(raw):
    """Decode for parsing only; preserve all Unicode characters/combining marks."""
    return raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')

def verify_source(path=None):
    raw=(SRC if path is None else Path(path)).read_bytes()
    digest=sha(raw)
    if digest!=APPROVED_SOURCE_SHA256:
        newline_only=sha(raw.replace(b'\r\n',b'\n'))==APPROVED_SOURCE_SHA256
        detail=(' Solo difieren saltos CRLF; restaura los bytes LF originales (no regeneres el paquete).'
                if newline_only else ' El contenido o la codificación no coincide con la fuente aprobada.')
        raise CurriculumIntegrityError(f'SHA-256 curricular incorrecto: esperado {APPROVED_SOURCE_SHA256}; obtenido {digest}.'+detail)
    return raw

def extract():
    raw=verify_source(); text=normalize_text(raw); source=SRC.name+' · SHA-256 '+sha(raw)
    idx=text.split('C. ÍNDICE CURRICULAR CONSOLIDADO',1)[1].split('D. FICHAS CURRICULARES INDIVIDUALES',1)[0]
    fichas=text.split('D. FICHAS CURRICULARES INDIVIDUALES',1)[1].split('E. MAPA',1)[0]
    fields={}
    for match in re.finditer(r'^01\. Identificación y título ES: (L\d\d) — ([^\n]+)\n(.*?)(?=^Nota editorial:)',fichas,re.M|re.S):
        lid,title,body=match.groups(); parts=list(re.finditer(r'^(\d\d)\. ([^:\n]+):\s*',body,re.M)); values={}
        for i,p in enumerate(parts):values[p[1]]={'label':p[2],'value':body[p.end():parts[i+1].start() if i+1<len(parts) else len(body)].strip()}
        assert len(values)==17,(lid,len(values)); values['01']={'label':'Identificación y título ES','value':lid+' — '+title}; fields[lid]=values
    assert len(fields)==32,len(fields)
    def planned(id,kind,parent,title,**kw): return entity(id,kind,parent,title,editorial='planned',references=[source],**kw)
    root='sputnik-a1-v11'; lev='a1-official'; out=[planned(root,'curriculum',None,'Currículo oficial A1 v1.1',data={'approval_date':'2026-12-15','authority':'Javier · Encargo Académico 004','source_sha256':sha(raw),'lexical_target':780,'lexical_validated':0,'planning_only':True}),planned(lev,'level',root,'A1',order=1,data={'description':'Ruso como lengua extranjera para hispanohablantes adultos (autoestudio).','curriculum_version':'1.1'})]
    biblio=text.split('O. FUENTES Y LÍMITES',1)[-1] if 'O. FUENTES Y LÍMITES' in text else text[text.index('S1. Consejo de Europa'):text.index('P. REQUISITOS ACADÉMICOS PARA DISEÑO SPUTNIK')]
    biblio=biblio.split('P. REQUISITOS ACADÉMICOS PARA DISEÑO SPUTNIK',1)[0]
    out[0]['data']['bibliographic_references']={m.group(1):m.group(2).strip() for m in re.finditer(r'^(S\d+)\. (.*?)(?=^S\d+\. |\Z)',biblio,re.M|re.S)}
    assert len(out[0]['data']['bibliographic_references'])==10
    modules=list(re.finditer(r'^(M\d\d) — (.+?) / (.+)\nObjetivo: (.+)\nLéxico nuevo previsto: (\d+); acumulado: (\d+)\.',idx,re.M))
    for i,m in enumerate(modules):
        mid,es,ru,goal,new,total=m.groups(); module=lev+'-'+mid.lower(); out.append(planned(module,'module',lev,es,title_ru=ru,order=i+1,data={'code':mid,'description':goal,'lexical_target':int(new),'lexical_total':int(total)}))
        segment=idx[m.end():modules[i+1].start() if i+1<len(modules) else len(idx)]
        for l in re.finditer(r'^\s*(L\d\d)\. (.+?) — (.+?) \| \+(\d+) unidades',segment,re.M):
            lid,title,ru,lex=l.groups(); f=fields[lid]; assert title==f['01']['value'].split(' — ',1)[1] and ru==f['02']['value'],lid
            deps=[]
            for a,b in re.findall(r'L(\d\d)(?:–L?(\d\d))?',f['06']['value']):deps.extend(range(int(a),int(b or a)+1))
            deps=list(dict.fromkeys(f'{lev}-l{x:02d}' for x in deps)); id=lev+'-'+lid.lower(); goals=[f['04']['value'],f['05']['value']]
            out.append(planned(id,'lesson',module,title,title_ru=ru,order=int(lid[1:]),refs=deps,data={'code':lid,'objectives':goals,'prerequisites':deps,'prerequisite_text':f['06']['value'],'curriculum_fields':f,'lexical_target':int(lex),'planned_test':id+'-test'}))
            for j,g in enumerate(goals,1):out.append(planned(f'{id}-obj-{j}','objective',id,g,order=j,data={'classification':'F','category':'academic' if j==1 else 'communicative'}))
            out.append(planned(id+'-test','test',id,'Test previsto · '+lid,data={'coverage':f['16']['value'],'questions':[]}))
        out.append(planned(lev+'-em'+mid[1:],'exam',module,'Examen acumulativo de módulo · EM'+mid[1:],data={'questions':[]}))
    out.append(planned(lev+'-ef','exam',lev,'Examen final A1 · EF-A1',data={'questions':[],'weights':[15,15,15,15,20,20],'threshold_total':80,'threshold_each':65,'duration_minutes_orientative':195}))
    section=text.split('K. PLAN DE ANEXOS ACADÉMICOS TRANSVERSALES',1)[1].split('Exportación:',1)[0]
    for i,(code,title,desc) in enumerate(re.findall(r'^(K\d\d) ([^:\n]+): (.*?)(?=^K\d\d |\Z)',section,re.M|re.S),1):out.append(planned(lev+'-'+code.lower(),'annex',lev,title,order=i,data={'code':code,'description':desc.strip()}))
    from collections import Counter
    assert Counter(e['kind'] for e in out)=={'curriculum':1,'level':1,'module':8,'lesson':32,'objective':64,'test':32,'exam':9,'annex':8},Counter(e['kind'] for e in out)
    return out
if __name__=='__main__':write(ROOT/'examples'/'block02'/NAME,manifest('sputnik-curriculum-a1-v11','Currículo oficial A1 v1.1',author='Profesor Sputnik · currículo aprobado por Javier',provenance=SRC.name+' · extracción estructurada de Diseño Sputnik'),extract())
