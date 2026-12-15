"""Extract the approved artwork; no drawing or recoloring of its interior.
Requires Pillow (build/test dependency only). Run from any directory.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import base64, io, shutil, sys
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'sputnik'/'assets'
SOURCE=ASSETS/'SPUTNIK_LOGOTIPO_OFICIAL_REFERENCIA.webp'
LOGO_BOX=(145,72,1085,831)
ICON_BOX=(1187,246,1621,680)
SIZES=(16,24,32,48,64,128,256)

def svg_wrapper(img,path):
    # Raster SVG carrier: exact image payload, not a purported vector trace.
    data=base64.b64encode(img.read_bytes()).decode('ascii')
    with Image.open(img) as im: w,h=im.size
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><image width="{w}" height="{h}" xlink:href="data:image/png;base64,{data}"/></svg>\n',encoding='utf-8')

def transparent_icon(icon):
    # Find the exterior of the dark rounded square. Fill all enclosed holes,
    # including cream rocket and gold orbit. Only soften the exterior boundary.
    red=icon.getchannel('R')
    mask=red.point(lambda v:255 if v<135 else 0)
    ImageDraw.floodfill(mask,(0,0),128)
    solid=mask.point(lambda v:0 if v==128 else 255)
    inner=solid.filter(ImageFilter.MinFilter(5)); outer=solid.filter(ImageFilter.MaxFilter(5))
    result=icon.convert('RGBA'); src=icon.load(); p=result.load(); ip=inner.load(); op=outer.load()
    for y in range(icon.height):
        for x in range(icon.width):
            if ip[x,y]==255: continue
            if op[x,y]==0: p[x,y]=(0,0,0,0); continue
            r,g,b=src[x,y]
            # Estimate coverage from cream paper and ink red-channel values.
            # Remove paper from antialiased edge; interior remains untouched.
            a=max(0,min(255,round((245-r)*255/(245-24))))
            if a<9:p[x,y]=(0,0,0,0)
            elif a>=250:p[x,y]=(r,g,b,255)
            else:p[x,y]=(24,54,69,a)
    return result

def main():
    if len(sys.argv)>1:shutil.copyfile(sys.argv[1],SOURCE)
    original=Image.open(SOURCE).convert('RGB')
    assert original.size==(1752,897), 'Unexpected approved artwork dimensions'
    logo=original.crop(LOGO_BOX); icon=original.crop(ICON_BOX)
    logo.save(ASSETS/'sputnik-logo.png'); icon.save(ASSETS/'sputnik-icon-paper.png')
    transparent=transparent_icon(icon);transparent.save(ASSETS/'sputnik-icon.png')
    svg_wrapper(ASSETS/'sputnik-logo.png',ASSETS/'sputnik-logo.svg');svg_wrapper(ASSETS/'sputnik-icon.png',ASSETS/'sputnik-icon.svg')
    # Explicitly encode each requested ICO size as PNG with an ICO directory.
    import struct
    parts=[]; entries=[]; offset=6+16*len(SIZES)
    for n in SIZES:
        buff=io.BytesIO();transparent.resize((n,n),Image.Resampling.LANCZOS).save(buff,format='PNG');blob=buff.getvalue()
        entries.append(struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(blob),offset));parts.append(blob);offset+=len(blob)
    (ASSETS/'sputnik.ico').write_bytes(struct.pack('<HHH',0,1,len(SIZES))+b''.join(entries)+b''.join(parts))
    # On a dark background, keep the full logo on its original paper panel.
    dark=Image.new('RGB',(logo.width+80,logo.height+80),'#142D40');dark.paste(logo,(40,40));dark.save(ASSETS/'sputnik-logo-dark.png')

if __name__=='__main__':main()
