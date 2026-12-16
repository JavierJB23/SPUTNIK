"""Visual resource regression without Qt, and FIX01 database continuity."""
import base64, hashlib, io, json, sqlite3, struct
from pathlib import Path
import xml.etree.ElementTree as ET
import pytest
from PIL import Image, ImageChops
from sputnik.paths import BASE,data_dir
from sputnik.storage import Store,SCHEMA_VERSION
A=BASE/'assets'
MASTER=A/'SPUTNIK_LOGOTIPO_OFICIAL_REFERENCIA.webp'
EX=BASE.parent/'examples'

def same(a,b):
    return a.mode==b.mode and a.size==b.size and a.tobytes()==b.tobytes()

def test_original_reference_unchanged():
    assert hashlib.sha256(MASTER.read_bytes()).hexdigest()=='8677e3ea3a21b02a6b12b6ecd78563bdf19208f96b02ecc154355e1f08f796ff'
    with Image.open(MASTER) as im: assert im.size==(1752,897)

def test_editorial_logo_exact_crop():
    with Image.open(MASTER) as im, Image.open(A/'sputnik-logo.png') as logo:
        assert same(im.convert('RGB').crop((145,72,1085,831)),logo)

def test_icon_exact_crop_paper():
    with Image.open(MASTER) as im, Image.open(A/'sputnik-icon-paper.png') as icon:
        assert same(im.convert('RGB').crop((1187,246,1621,680)),icon)

def test_transparent_icon_interior_preserved():
    with Image.open(A/'sputnik-icon.png') as icon,Image.open(A/'sputnik-icon-paper.png') as paper:
        assert icon.mode=='RGBA' and icon.size==(434,434)
        for p in [(0,0),(433,0),(0,433),(433,433)]:assert icon.getpixel(p)[3]==0
        box=(95,95,339,339)
        assert same(icon.crop(box).convert('RGB'),paper.crop(box))
        assert icon.crop(box).getchannel('A').getextrema()==(255,255)
        assert icon.getchannel('A').getextrema()==(0,255)
        x0,y0,x1,y1=icon.getchannel('A').getbbox(); assert x1-x0>420 and y1-y0>415

@pytest.mark.parametrize('name',['sputnik-logo','sputnik-icon'])
def test_svg_exact_embedded_png(name):
    root=ET.parse(A/(name+'.svg')).getroot()
    node=root.find('{http://www.w3.org/2000/svg}image')
    payload=node.attrib['{http://www.w3.org/1999/xlink}href']; assert payload.startswith('data:image/png;base64,')
    raw=base64.b64decode(payload.split(',',1)[1],validate=True)
    assert raw==(A/(name+'.png')).read_bytes()
    with Image.open(io.BytesIO(raw)) as im:assert (int(root.attrib['width']),int(root.attrib['height']))==im.size

@pytest.mark.parametrize('size',[16,24,32,48,64,128,256])
def test_ico_actual_resolution_and_alpha(size):
    raw=(A/'sputnik.ico').read_bytes(); count=struct.unpack_from('<H',raw,4)[0]
    for i in range(count):
        w,h,_,_,planes,bits,length,offset=struct.unpack_from('<BBBBHHII',raw,6+16*i)
        if (w or 256)!=size: continue
        with Image.open(io.BytesIO(raw[offset:offset+length])) as frame,Image.open(A/'sputnik-icon.png') as icon:
            assert frame.size==(size,size) and frame.mode=='RGBA';frame.load()
            assert frame.getpixel((0,0))[3]==0 and frame.getpixel((size//2,size//2))[3]>240
            assert same(frame,icon.resize((size,size),Image.Resampling.LANCZOS));return
    pytest.fail('Missing ICO resolution')

def test_dark_logo_preserves_original():
    with Image.open(A/'sputnik-logo.png') as logo,Image.open(A/'sputnik-logo-dark.png') as dark:
        assert same(logo,dark.crop((40,40,40+logo.width,40+logo.height)))

def test_new_seed_message_no_fixed_curriculum(tmp_path):
    s=Store(tmp_path/'fresh.sqlite3')
    try:
        assert len(s.children())==6 and not s.stats()['planned']
        assert s.node('level-a1')['provenance']=='Pendiente de incorporar el currículo académico de Sputnik.'
        assert not s.stats()['visited'] and not s.stats()['completed'] and not s.stats()['imported']
    finally:s.close()

def test_existing_profile_unchanged(tmp_path):
    profile=data_dir(tmp_path); path=profile/'sputnik.sqlite3'
    # Simulate the old persisted seed using its exact old A1 wording, and user settings.
    legacy=json.loads((A/'legacy_curriculum.json').read_text(encoding='utf-8'))
    seed=tmp_path/'seed.json';seed.write_text(json.dumps(legacy,ensure_ascii=False),encoding='utf-8')
    s=Store(path,seed_file=seed);s.visit('a1-l03')
    with s.transaction() as db:db.execute("INSERT INTO settings VALUES('custom','Ё')")
    s.close(); before=path.read_bytes()
    s=Store(path)
    try:
        assert s.last_lesson()['id']=='a1-l03';assert s.stats()['visited']==1
        assert s.db.execute("SELECT value FROM settings WHERE key='custom'").fetchone()[0]=='Ё'
        assert s.db.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION==2
    finally:s.close()
    assert path.read_bytes()==before


def test_brand_wiring_and_version():
    source=(BASE/'app.py').read_text(encoding='utf-8');spec=(BASE.parent/'SPUTNIK.spec').read_text(encoding='utf-8');workflow=(BASE.parent/'.github/workflows/build-windows.yml').read_text(encoding='utf-8')
    assert "brand_pixmap('sputnik-logo.png'" in source and "brand_pixmap('sputnik-icon.png'" in source
    assert 'homeOfficialLogo' in source and 'sidebarOfficialIcon' in source
    assert "icon='sputnik/assets/sputnik.ico'" in spec and 'BLOCK02-BUILD01-Windows' in workflow
    assert 'SPUTNIK_REQUIRE_QT' in workflow and 'dist/SPUTNIK.exe' in workflow
