"""Static design representations, not screenshots of Qt. Fonts are system fonts only."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,zipfile
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'sputnik/assets'; O=ROOT/'docs'; INK='#142D40'; RED='#A33D32'; CREAM='#F5F2E9'; GOLD='#D5A35B'; GREEN='#386D59'; WHITE='#FFFEFA'; MUTED='#49616E'; BORDER='#DAD7CB'
SANS='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; SERIF='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def font(n,style='regular'):return ImageFont.truetype({'regular':SANS,'bold':BOLD,'serif':SERIF}[style],n)
def text(d,xy,s,n=18,color=INK,style='regular'):d.text(xy,s,font=font(n,style),fill=color)
def rounded(d,xy,fill=WHITE,outline=BORDER,r=12):d.rounded_rectangle(xy,r,fill=fill,outline=outline,width=1)
def line(d,xy,color=BORDER):d.line(xy,fill=color,width=1)
def btn(d,x,y,w,s,fill=INK,fg=WHITE):rounded(d,(x,y,x+w,y+44),fill,fill,7);text(d,(x+13,y+11),s,16,fg,'bold')
def paste(im,name,box):
    p=Image.open(A/name).convert('RGBA');p.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS);im.paste(p,(box[0]+(box[2]-p.width)//2,box[1]+(box[3]-p.height)//2),p)
def base(active,title,sub):
    im=Image.new('RGB',(1440,880),CREAM);d=ImageDraw.Draw(im);d.rectangle((0,0,1440,32),fill='#E7E8EA');text(d,(15,7),'СПУТНИК — Academia de Lengua Rusa',14);text(d,(1235,7),'Representación conceptual',13,MUTED)
    d.rectangle((0,32,232,880),fill=INK);paste(im,'sputnik-icon.png',(59,53,114,114));text(d,(21,179),'ACADEMIA DE LENGUA RUSA',12,GOLD)
    text(d,(20,226),'APRENDIZAJE',12,GOLD,'bold');text(d,(20,366),'ADMINISTRACIÓN',12,GOLD,'bold')
    names=['Inicio / Главная','Mi curso / Мой курс','Biblioteca académica','Configuración'];ys=[254,305,394,445]
    for i,(name,y) in enumerate(zip(names,ys)):
        if i==active:rounded(d,(10,y,222,y+46),'#29465A','#29465A',7);d.rectangle((10,y+6,13,y+40),fill=GOLD)
        # simple outline glyphs echo the local SVG navigation resources
        x=24;cy=y+23
        if i==0:d.line([(x,cy),(x+8,cy-8),(x+16,cy),(x+14,cy),(x+14,cy+8),(x+2,cy+8),(x+2,cy)],fill=CREAM,width=2)
        elif i==1:d.rectangle((x,cy-8,x+16,cy+8),outline=CREAM,width=2);d.line((x+8,cy-8,x+8,cy+8),fill=CREAM,width=2)
        elif i==2:
            for k in range(3):d.rectangle((x+k*6,cy-8,x+k*6+4,cy+8),outline=CREAM,width=1)
        else:d.ellipse((x,cy-8,x+16,cy+8),outline=CREAM,width=2);d.ellipse((x+5,cy-3,x+11,cy+3),outline=CREAM,width=1)
        text(d,(48,y+13),name,14,CREAM,'bold' if active==i else 'regular')
    text(d,(20,823),'BLOCK 02 · BUILD01',13,GOLD);text(d,(20,849),'Campus local · sin conexión',12,GOLD)
    text(d,(260,57),title,30,INK,'serif');text(d,(260,100),sub,15,MUTED);return im,d
# Post-import real zero-material state. Not a real run.
im,d=base(0,'Добро пожаловать!','Cada palabra es un paso más en tu viaje.');paste(im,'sputnik-logo.png',(262,130,260,205));text(d,(565,166),'BIENVENIDO A TU ACADEMIA',14,RED,'bold');text(d,(565,195),'Tu compañero en el aprendizaje del ruso.',22,INK,'serif');text(d,(565,234),'Твой спутник в изучении русского языка',18,MUTED)
rounded(d,(260,352,1412,515),INK,INK,13);text(d,(282,369),'TU VIAJE DE APRENDIZAJE',14,GOLD,'bold');text(d,(282,402),'Tu curso está preparado',27,CREAM,'serif');text(d,(282,443),'Todavía no hay lecciones disponibles para estudiar.',18,CREAM);btn(d,1080,430,300,'Explorar mi curso',GOLD,INK)
for i,(k,v) in enumerate([('Lecciones planificadas','32'),('Consultadas','0'),('Completadas','0'),('Con material disponible','0')]):
    x=260+i*292;rounded(d,(x,531,x+278,647));text(d,(x+16,549),k,15,MUTED);text(d,(x+16,580),v,35,GREEN,'bold')
rounded(d,(260,663,1412,749));text(d,(280,676),'ESTADO ACADÉMICO',13,RED,'bold');text(d,(280,709),'Consultar una ficha no equivale a estudiar una lección. El tiempo de estudio todavía no se mide.',17)
rounded(d,(260,765,1412,856));text(d,(280,780),'PRÓXIMOS PASOS',13,RED,'bold');btn(d,280,804,235,'Biblioteca académica');btn(d,529,804,220,'Importar contenido');im.save(O/'PREVIEW_INICIO_BLOCK02.png')
# Course exact title from source/pack
with zipfile.ZipFile(ROOT/'examples/block02/SPUTNIK_CURRICULO_A1_v1.1.sputnik') as z: ents=json.loads(z.read('content.json'))['entities']
mods=[e for e in ents if e['kind']=='module'];ls=[e for e in ents if e['kind']=='lesson'];l=ls[0]
im,d=base(1,'Mi curso','Explora tus niveles, objetivos y materiales de aprendizaje.');rounded(d,(260,143,700,856));rounded(d,(715,143,1412,856));text(d,(278,158),'Nivel / módulo / lección',15,INK,'bold');text(d,(576,158),'Estado',14,INK,'bold');line(d,(275,190,685,190));text(d,(281,205),'▾  A1',18,INK,'bold');text(d,(576,209),'Planificado',13,GREEN)
ys=246;text(d,(296,ys),'▾  01  '+mods[0]['title'],15,INK,'bold');ys+=39
for i,e in enumerate(ls[:4]):
    if i==0:rounded(d,(275,ys-5,685,ys+30),'#DDE7E6','#DDE7E6',5)
    t=e['title'];text(d,(318,ys),f'{i+1:02d} · {t[:31]}'+('…' if len(t)>31 else ''),14);ys+=40
for i,m in enumerate(mods[1:],2):
    t=m['title'];text(d,(296,ys),'›  '+f'{i:02d}  '+t[:33]+('…' if len(t)>33 else ''),14);ys+=38
for x in ['A2','B1','B2','C1','C2']:
    text(d,(281,ys),'›  '+x,14,MUTED);ys+=32
    if ys>833:break
text(d,(735,164),l['title'],27,INK,'serif');text(d,(735,207),l['title_ru'],19,MUTED);text(d,(735,242),'Planificada · Currículo incorporado',15,GREEN)
for i,(x,t) in enumerate([(735,'TEORÍA'),(843,'EJERCICIOS'),(989,'TEST')]):
    w=[100,140,80][i];rounded(d,(x,280,x+w,320),RED if i==0 else '#E8E4D9',RED if i==0 else '#E8E4D9',5);text(d,(x+12,291),t,15,WHITE if i==0 else INK,'bold')
line(d,(735,325,1390,325));text(d,(735,345),'Objetivos',21,INK,'bold')
# wrapped body text
from textwrap import wrap
y=385
for goal in l['data']['objectives']:
    for t in wrap(goal,65):text(d,(735,y),t,17);y+=27
    y+=18
text(d,(735,y),'Prerrequisitos: Ninguno',17,INK,'bold');y+=60;rounded(d,(735,y,1390,y+100),'#F5F2E9',BORDER);text(d,(755,y+18),'Todavía no hay teoría publicada para esta lección.',18,MUTED);text(d,(755,y+51),'La ficha curricular no equivale a contenido disponible.',15,MUTED)
im.save(O/'PREVIEW_CURSO_BLOCK02.png')
# Library: course only, actual entity data, no invented counts
im,d=base(2,'Biblioteca académica','Organiza los currículos y materiales. Las pruebas técnicas permanecen separadas del curso.')
for i,(t,w) in enumerate([('Contenido',135),('Importar',115),('Historial',115),('Revisiones',135),('Archivo',100)]):
    x=260+sum([135,115,115,135,100][:i]);rounded(d,(x,143,x+w-5,185),RED if i==0 else '#E8E4D9',RED if i==0 else '#E8E4D9',5);text(d,(x+13,154),t,16,WHITE if i==0 else INK,'bold')
rounded(d,(260,198,1412,243));text(d,(276,210),'Buscar título, ID, ruta, fecha o revisión…',16,MUTED)
for i,(s,w) in enumerate([('Curso  ▾',135),('Todos los tipos  ▾',188),('Todos los estados  ▾',200)]):
    x=260+sum([145,198,210][:i]);rounded(d,(x,252,x+w,292));text(d,(x+12,263),s,15)
rounded(d,(260,305,865,750));rounded(d,(878,305,1412,750));text(d,(275,320),'Elemento',15,INK,'bold');text(d,(660,320),'Tipo',15,INK,'bold');text(d,(758,320),'Rev.',15,INK,'bold');line(d,(270,348,854,348))
rows=[ents[0],ents[1],mods[0],ls[0],ls[1],ls[2],ls[3],mods[1],ls[4]]
for i,e in enumerate(rows):
    y=358+i*40
    if i==3:rounded(d,(269,y-3,856,y+31),'#DDE7E6','#DDE7E6',4)
    title=e['title'];text(d,(275,y),title[:39]+('…' if len(title)>39 else ''),14);text(d,(660,y),e['kind'],13,MUTED);text(d,(765,y),'1',14)
text(d,(895,324),l['title'],22,INK,'serif');text(d,(895,363),l['title_ru'],17,MUTED);text(d,(895,399),'a1-official-l01 · lesson · r1',14,MUTED);text(d,(895,426),'Estado: planificación aprobada',15,GREEN,'bold');text(d,(895,466),'Objetivos académicos',17,INK,'bold');y=497
for t in wrap(l['data']['objectives'][0],50):text(d,(895,y),t,15);y+=23
text(d,(895,y+19),'Sin material académico publicado.',16,MUTED);text(d,(895,y+52),'Fuente: currículo oficial A1 v1.1',15,MUTED)
for i,(s,w) in enumerate([('Crear borrador',185),('Editar / revisar',190),('Archivar',130),('Nuevo currículo',190),('Autorizar acceso',210)]):
    x=260+sum([195,200,140,200,220][:i]);btn(d,x,770,w,s)
text(d,(260,838),'Representación ilustrativa · no es una captura de Qt en ejecución.',14,MUTED);im.save(O/'PREVIEW_BIBLIOTECA_BLOCK02.png')
