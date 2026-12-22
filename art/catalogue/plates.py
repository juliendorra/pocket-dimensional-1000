"""Run node lab/test-catalogue.cjs /tmp/proofs first, with that directory created."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from pathlib import Path
import json,subprocess,io,sys
out=Path(__file__).parent
root=out.parents[1]
src=Path(sys.argv[1])
rows=json.loads((src/'index.json').read_text())
photos=json.loads((root/'web/atlas/sources.json').read_text())
names=['Mantle / Manteau','Sails / Voiles','Coil / Spire','Dendrite','Vortex','Plume','Corona / Couronne','Strider / Arpenteur','Colony / Colonie','Loom / Métier à tisser','Baleen / Fanons','Carapace']
pdf=canvas.Canvas(str(out/'Atlas-237.pdf'),pagesize=(1152,1176),pageCompression=1)
pdf.setTitle('Pocket Dimensional 1000 | Atlas 237')
navy='#131F35'
blue='#193fea'
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
fonts={'Helvetica':'DejaVuSans','Helvetica-Bold':'DejaVuSans-Bold','Courier':'DejaVuSansMono','Courier-Bold':'DejaVuSansMono-Bold'}
for family in fonts.values():
    pdfmetrics.registerFont(TTFont(family,'/usr/share/fonts/truetype/dejavu/'+family+'.ttf'))
def text(x,y,s,size=12,font='Helvetica',col=navy):
    font=fonts[font]
    pdf.setFillColor(HexColor(col));pdf.setFont(font,size);pdf.drawString(x,y,s)
def bar(x,y,w,h,col):
    pdf.setFillColor(HexColor(col));pdf.rect(x,y,w,h,fill=1,stroke=0)
for i,photo in enumerate(photos,1):
    bar(0,0,1152,1176,'#f4f3ef')
    bar(0,1064,1152,112,navy)
    text(32,1140,'POCKET DIMENSIONAL 1000     /     ATLAS 237     +     %02d   OF   12'%i,14,'Courier-Bold','#d8ff72')
    text(30,1086,names[i-1],40,'Helvetica-Bold','#ffffff')
    text(652,1124,'One photograph per plate. Each species is rendered on the same scene.',12,'Helvetica','#ffffff')
    text(652,1100,'Une photo par planche. Chaque espèce apparaît dans la même scène.',12,'Helvetica','#ffffff')
    for j,item in enumerate(r for r in rows if r['page']==i):
        x=32+(j%5)*219;y=866-248*(j//5)
        image=subprocess.check_output(['convert','-size','640x480','-depth','8',str(src/(str(item['id'])+'.gray')),'-quality','87','jpeg:-'])
        pdf.drawImage(ImageReader(io.BytesIO(image)),x,y,210,157.5)
        text(x,y-17,'%03d   /   '%item['id']+item['en'][:4]+'   /   '+['RELIEF','FILAMENTS','HYBRID'][item['material']],10,'Courier-Bold',blue)
        text(x,y-37,item['en'][5:],13,'Courier-Bold')
        text(x,y-53,item['fr'][5:],12,'Courier')
    bar(32,56,1087,1,navy)
    text(32,34,photo['author']+'   /   '+photo['title'].replace('旺角站 ', '')[:95],11)
    pdf.linkURL(photo['source'],(30,29,770,50),relative=0)
    text(32,16,photo['license']+'   /   Source photo on Wikimedia Commons',10,'Helvetica',blue)
    pdf.linkURL(photo['terms'],(30,9,133,26),relative=0)
    pdf.linkURL(photo['source'],(134,9,405,26),relative=0)
    text(792,31,'PD1000    /    Crop, grayscale and distortion',11)
    text(792,15,'Adaptation    /    CC BY-SA 4.0',10,'Helvetica',blue)
    pdf.linkURL('https://creativecommons.org/licenses/by-sa/4.0/',(790,9,1118,46),relative=0)
    pdf.showPage()
pdf.save()
