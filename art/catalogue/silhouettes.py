"""One plate for comparing the game renderer's solid masks on fixed frame 5."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import json,sys,io
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
fonts={'Helvetica-Bold':'DejaVuSans-Bold','Courier':'DejaVuSansMono','Courier-Bold':'DejaVuSansMono-Bold'}
for family in fonts.values():
    pdfmetrics.registerFont(TTFont(family,'/usr/share/fonts/truetype/dejavu/'+family+'.ttf'))
src=Path(sys.argv[1])
rows=json.loads((src/'index.json').read_text())
pdf=canvas.Canvas(str(Path(__file__).with_name('Silhouettes-237.pdf')),pagesize=(2290,1790),pageCompression=1)
pdf.setTitle('PD1000 / 237 silhouettes')
navy='#131f35'
def label(x,y,text,font,size,c):
    pdf.setFillColor(HexColor(c))
    pdf.setFont(fonts[font],size)
    pdf.drawString(x,y,text)
pdf.setFillColor(HexColor(navy))
pdf.rect(0,1652,2290,138,fill=1,stroke=0)
label(40,1740,'POCKET DIMENSIONAL 1000    /    FORM 237-B','Courier-Bold',18,'#d8ff72')
label(38,1677,'237 silhouettes','Helvetica-Bold',49,'#ffffff')
label(1600,1721,'Anatomy register    /    Registre des anatomies','Courier-Bold',20,'#ffffff')
label(1600,1688,'Same exposure    /    Même cliché     05','Courier',18,'#d8ff72')
for row in rows:
    id=row['id']
    page=row['page']
    j=id-1-20*(page-1)+max(0,page-10)
    x=45+j*110
    y=1550-132*(page-1)
    data=b'P5\n640 480\n255\n'+(src/f'{id}.mask').read_bytes()
    pdf.drawImage(ImageReader(io.BytesIO(data)),x,y,108,81)
    label(x+3,y-10,'%03d   '%id+row['en'][:4],'Courier-Bold',10,'#193fea')
    label(x+3,y-23,row['en'][5:],'Courier-Bold',10,navy)
    label(x+3,y-35,row['fr'][5:],'Courier',10,navy)
label(40,23,'PD1000    /    12 DIVISIONS     +     237 SPECIES     /     237 ESPÈCES','Courier-Bold',15,navy)
photo=json.loads((Path(__file__).parents[2]/'web/atlas/sources.json').read_text())[4]
label(1280,23,'Edge placement    /    '+photo['author']+'    /    '+photo['title']+'    /    CC BY-SA 4.0','Courier',15,navy)
pdf.linkURL(photo['source'],(1280,18,2088,42),relative=0)
pdf.linkURL(photo['terms'],(2088,18,2244,42),relative=0)
pdf.showPage()
pdf.save()
