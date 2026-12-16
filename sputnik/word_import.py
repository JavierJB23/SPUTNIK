"""Conservative DOCX recovery; no external relationships, macros or scoring inference."""
import re, uuid, xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from .exchange import require, PackageError, sha, MAX_FILE, MAX_TOTAL, resource_check
from .academic import entity,manifest
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'

def recover(path,lesson):
    path=Path(path); require(path.suffix.lower()=='.docx' and path.stat().st_size<=MAX_TOTAL,'DOCX no compatible o demasiado grande')
    prefix='word-'+uuid.uuid4().hex; warnings=[]; blobs={}; out=[]
    section=entity(prefix,'section',lesson,'Borrador Word · '+path.stem,data={'source':path.name,'source_sha256':sha(path.read_bytes())});out.append(section)
    with ZipFile(path) as z:
        names=z.namelist(); require(len(names)<=512 and len(names)==len(set(names)) and sum(x.file_size for x in z.infolist())<=MAX_TOTAL,'DOCX excesivo o duplicado')
        for x in z.infolist():
            n=x.filename; require(not n.startswith('/') and '\\' not in n and '..' not in PurePosixPath(n).parts and ':' not in n and x.file_size<=MAX_FILE and x.file_size<=max(1,x.compress_size)*200 and not x.flag_bits&1,'Entrada DOCX insegura')
            require(not any(t in n.lower() for t in ('vbaproject','activex','embeddings/')),'DOCX con macros, objetos o contenido activo')
        def xml(n):
            raw=z.read(n); require(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(),'DTD no permitido');return ET.fromstring(raw)
        root=xml('word/document.xml'); rels={}
        if 'word/_rels/document.xml.rels' in names:
            for r in xml('word/_rels/document.xml.rels'):
                if r.get('TargetMode')=='External':warnings.append('Vínculo externo omitido');continue
                if r.get('Type','').endswith('/image'):rels[r.get('Id')]=r.get('Target','')
        def txt(node):return ''.join(t.text or '' for t in node.iter(W+'t'))
        body=root.find(W+'body');require(body is not None,'Documento sin cuerpo')
        for i,node in enumerate(body,1):
            d=None
            if node.tag==W+'p':
                t=txt(node); style=node.find(W+'pPr/'+W+'pStyle'); st=style.get(W+'val','') if style is not None else ''
                if t.strip():
                    if st.lower().startswith(('heading','título','titulo')):d={'type':'heading','text':t}
                    elif node.find(W+'pPr/'+W+'numPr') is not None:d={'type':'list','items':[t]}
                    else:d={'type':'paragraph','text':t}
            elif node.tag==W+'tbl':
                rows=[[txt(c) for c in r.findall(W+'tc')] for r in node.findall(W+'tr')]
                if rows and rows[0] and all(len(r)==len(rows[0]) for r in rows):
                    d={'type':'table','headers':['Columna '+str(j+1) for j in range(len(rows[0]))],'rows':rows};warnings.append('Tabla: encabezados sintéticos; filas originales preservadas.')
                else:warnings.append('Tabla irregular: texto recuperado sin estructura exacta'); d={'type':'paragraph','text':'\n'.join(' | '.join(r) for r in rows)} if rows else None
            elif node.tag!=W+'sectPr':warnings.append('Elemento no recuperado: '+node.tag.split('}')[-1])
            if d:out.append(entity(f'{prefix}-b{i}','block',prefix,'Bloque '+str(i),order=i,data=d))
            for j,im in enumerate(node.iter(A+'blip'),1):
                target=rels.get(im.get(R+'embed'),''); n='word/'+target
                if not target.startswith('media/') or n not in names or Path(n).suffix.lower() not in ('.png','.jpg','.jpeg'):warnings.append('Imagen no compatible omitida');continue
                raw=z.read(n); h=sha(raw); mime='image/png' if Path(n).suffix.lower()=='.png' else 'image/jpeg'; e=entity(f'{prefix}-r{i}-{j}','resource',prefix,'Imagen Word '+str(i)+'-'+str(j),data={'mime':mime,'sha256':h,'size':len(raw),'license':'Pendiente de verificar derechos de uso','source':path.name,'position':i});resource_check(e,raw);blobs[h]=raw;out.append(e)
    warnings.append('Se recuperan párrafos, títulos, listas simples y tablas; formato de carácter, numeración compleja, encabezados, pies, fórmulas y otros objetos requieren revisión. No se infieren soluciones ni calificaciones.')
    section['data']['warnings']=list(dict.fromkeys(warnings));require(len(out)>1,'No se pudo recuperar contenido utilizable');return manifest(prefix,'Borrador Word · '+path.name,operation='extend',provenance=path.name),out,blobs,section['data']['warnings']
