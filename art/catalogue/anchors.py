"""Use lab/anchors.cjs to export game renders and attachment coordinates first."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
import json,sys,io
src=Path(sys.argv[1])
photos=json.loads(Path('web/atlas/sources.json').read_text())
pages=json.loads((src/'evidence.json').read_text())
pdf=canvas.Canvas(sys.argv[2],pagesize=(1344,874),pageCompression=1)
pdf.setTitle('PD1000 / How a creature attaches to a photograph')
for face,s in [('body','Sans'),('bold','Sans-Bold'),('code','SansMono-Bold')]:
    pdfmetrics.registerFont(TTFont(face,'/usr/share/fonts/truetype/dejavu/DejaVu'+s+'.ttf'))
navy='#111f38'
blue='#1b49c9'
def label(x,y,t,size=13,font='body',color=navy):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font,size)
    pdf.drawString(x,y,t)
def dot(x,y,r,c):
    pdf.setFillColor(HexColor(c))
    pdf.setStrokeColor(HexColor('#13213d'))
    pdf.setLineWidth(.7)
    pdf.circle(x,y,r,stroke=1,fill=1)
def picture(x,y,mode):
    data=(src/f'{i}-{mode}.gray').read_bytes()
    pdf.drawImage(ImageReader(io.BytesIO(b'P5\n640 480\n255\n'+data)),x,y,416,312)
for i,page in enumerate(pages):
    photo=photos[page['frame']-1]
    pdf.setFillColor(HexColor('#f6f5f0'))
    pdf.rect(0,0,1344,874,stroke=0,fill=1)
    label(32,841,'POCKET DIMENSIONAL 1000    /    ATTACHMENT STUDY     %02d   +   %02d'%(i+1,len(pages)),14,'code',blue)
    label(32,798,'One exposure, three anatomies',32,'bold')
    label(898,839,page['name']+'   /   PHOTO %02d'%page['frame'],15,'code',blue)
    label(898,808,'In game    '+['Relief','Filaments','Hybrid'][page['style']],16,'bold')
    for j,(style,title,desc) in enumerate(zip(['threads','relief','hybrid'],['Original filaments','Relief','Hybrid'],['Wide searches pull long curves towards edges.','Short shifts keep the skeleton recognizable.','Long fans grow from the outer joints.'])):
        x=32+j*432
        label(x,753,title,21,'bold')
        label(x,729,desc,14)
        picture(x,405,style)
        pts=page['marks'][j]
        label(x,380,'SOURCE   /   %d EDGE HITS + CENTRE'%(len(pts)//4-1),13,'code',blue)
        picture(x,60,'source')
        for k in reversed(range(0,len(pts),4)):
            a,b,u,v=pts[k:k+4]
            a,b,u,v=x+a*.65,372-b*.65,x+u*.65,372-v*.65
            pdf.setStrokeColor(HexColor('#0085ff'))
            pdf.setLineWidth(1.7)
            pdf.line(a,b,u,v)
            dot(a,b,2.1,'#00cafa')
            dot(u,v,3 if k else 5.2,'#ff4532' if k else '#ffdc23')
    for j,(txt,c) in enumerate([('Search origin','#00cafa'),('Found edge','#ff4532'),('Centre','#ffdc23')]):
        x=37+j*141
        dot(x,30,4.5,c)
        label(x+12,26,txt,12,'bold')
    label(466,31,photo['title'][:83]+'   /   '+photo['author'],11)
    pdf.linkURL(photo['source'],(462,28,1310,46))
    label(466,13,'Source   /   '+photo['license']+'   ·   Wikimedia Commons',11,'body',blue)
    pdf.linkURL(photo['terms'],(462,10,810,28))
    label(880,13,'Crop, grayscale, deformation and annotation   /   CC BY-SA 4.0',11,'body',blue)
    pdf.linkURL('https://creativecommons.org/licenses/by-sa/4.0/',(872,10,1310,28))
    pdf.showPage()
pdf.save()
