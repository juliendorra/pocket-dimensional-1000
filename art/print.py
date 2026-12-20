"""Generate bilingual sales and print files. Run with reportlab and Liberation Sans."""
from pathlib import Path
import os
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
os.chdir(Path(__file__).resolve().parent.parent)
out=Path('web/kit')
out.mkdir(exist_ok=True)
for font,cut in [('r','Regular'),('b','Bold'),('bi','BoldItalic')]:
    fm.registerFont(TTFont(font,'/usr/share/fonts/truetype/liberation/LiberationSans-'+cut+'.ttf'))
D='#00383B'; T='#005455'; O='#CE440C'; C='#FFF3DD'; W='#FFFFFF'; L='#8EE8D2'
def begin(name,w,h,title):
    global c
    c=Canvas(str(out/name),pagesize=(w*mm,h*mm),pageCompression=1)
    c.setTitle('Pocket Dimensional 1000  /  '+title);c.setAuthor('Pocket Dimensional 1000')
def box(x,y,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x*mm,y*mm,w*mm,h*mm,fill=1,stroke=0)
def text(x,y,t,size=10,font='r',color=D,width=None,align='l'):
    if width and fm.stringWidth(t,font,size)>width*mm:size*=width*mm/fm.stringWidth(t,font,size)
    c.setFont(font,size);c.setFillColor(HexColor(color))
    {'c':c.drawCentredString,'l':c.drawString,'r':c.drawRightString}[align](x*mm,y*mm,t)
def para(x,y,t,w,size=10,leading=4.75,color=D,font='r'):
    line=''
    for word in t.split():
        trial=(line+' '+word).strip()
        if fm.stringWidth(trial,font,size)>w*mm:
            text(x,y,line,size,font,color);line=word;y-=leading
        else:line=trial
    text(x,y,line,size,font,color);return y-leading
def pic(src,x,y,w,h):
    c.drawImage(src,x*mm,y*mm,w*mm,h*mm,mask='auto')
def line(coords,color=D,weight=.5,dash=False):
    c.saveState();c.setStrokeColor(HexColor(color));c.setLineWidth(weight)
    if dash:c.setDash([2,2])
    path=c.beginPath();path.moveTo(coords[0][0]*mm,coords[0][1]*mm)
    for x,y in coords[1:]:path.lineTo(x*mm,y*mm)
    c.drawPath(path);c.restoreState()
def logo(x,y,w,inv=False):
    color=C if inv else D
    text(x,y,'POCKET DIMENSIONAL',50,'b',color,w*.7)
    text(x+w,y,'1000',50,'b','#FF752E' if inv else O,w*.265,'r')
def camera(x,y,w):
    pic('web/camera.png',x,y,w,w*1095/1436)
    pic('art/blue.png',x+w*.27,y+w*.127,w*.46,w*.345)
    text(x+w*.5,y+w*.59,'POCKET DIMENSIONAL 1000',w*.078,'b',D,w*.39,'c')
def tr(a,b):return b if fr else a

begin('carton-A3.pdf',420,297,'Carton • A3')
fr=False
for guides in [True,False]:
    Y=83.5;U=213.5
    # Panel artwork, 2 mm outside bleed. Outer edges of rectangular tabs
    # are trimmed to the contour shown on the first proof.
    box(30,Y-2,374,134,D);box(32,Y,130,130,C)
    pic('art/front.png',32,Y,130,130)
    for x in [162,347]:
        box(x,Y,55,130,D);box(x,Y,2,130,O)
        c.saveState();c.translate((x+22)*mm,(U-10)*mm);c.rotate(-90);logo(0,0,110,True);c.restoreState()
        for top in [0,1]:
            box(x,Y-34 if not top else U,55,34,D)
    box(217,Y,130,130,C)
    text(225,201,'WHO ELSE IS HOME?',20,'b',D,114)
    text(225,193,'Your daily check for invisible company.',12,'bi',O,114)
    para(225,184,'You checked the doors. You checked the windows. Now check the spaces in between. Discover the invisible visitors in your home with a single press.',113,10,4.6)
    for j,(a,b) in enumerate([('Scan','Sweep slowly across curtains, leaves or a busy shelf.'),('Detect','Watch for the green presence alert.'),('Capture','Press the shutter. Your dimensional receipt reveals the filaments.')]):
        y=160-j*14;box(225,y-1,8,7,O);text(229,y+1,str(j+1),10,'b',W,None,'c')
        text(236,y+1,a,10,'b',D);para(255,y+1,b,83,9,3.8)
    line([(225,119),(339,119)],O,1)
    text(225,112,'APPAREIL DE DÉTECTION INTERDIMENSIONNELLE',11,'b',D,114)
    para(225,105,'Qui partage votre salon ? Balayez la pièce. Au signal vert, déclenchez. Les filaments apparaissent sur le reçu thermique. Deux rouleaux inclus.',114,9,4)
    text(225,89,'PD–1000    /    RECREATIONAL USE ONLY    /    USAGE RÉCRÉATIF',8,'b',T,114)
    # Opposite end closures.
    for x,y,sgn in [(217,U,1),(32,Y,-1)]:
        box(x,min(y,y+sgn*72),130,72,D)
        box(x,min(y+sgn*55,y+sgn*70),130,15,O)
        c.saveState();c.translate((x+65)*mm,(y+sgn*27.5)*mm)
        if sgn==-1:c.rotate(180)
        logo(-48,-3,96,True);c.restoreState()
    if guides:
        def cut(points):
            line(points,'#FFFFFF',.9);line(points,'#142329',.33)
        def fold(a,b):
            line([a,b],'#009DB5',.7,True)
        cut([(32,Y),(18,Y+7),(18,U-7),(32,U),(162,U)])
        cut([(217,Y),(347,Y)]);cut([(402,Y),(402,U)])
        for x in [32,162,217,347]:fold((x,Y),(x,U))
        for x in [162,347]:
            for y,d in [(Y,-1),(U,1)]:
                cut([(x,y),(x+3,y+30*d),(x+8,y+32*d),(x+47,y+32*d),(x+52,y+30*d),(x+55,y)])
                fold((x,y),(x+55,y))
        for x,y,d in [(217,U,1),(32,Y,-1)]:
            v=y+d*55;t=v+d*15
            cut([(x,y),(x,v),(x+1,v),(x+1,t-4*d),(x+5,t),(x+125,t),(x+129,t-4*d),(x+129,v),(x+130,v),(x+130,y)])
            fold((x,y),(x+130,y));fold((x+1,v),(x+129,v))
        c.saveState();c.translate(26*mm,128*mm);c.rotate(90);text(0,0,'GLUE  /  COLLE',9,'b',D);c.restoreState()
        text(20,274,'PD–1000    /    A3    /    100%',13,'b')
        text(20,264,'130 × 130 × 55 mm    •    Fit prototype',10,'b',O)
        text(20,254,'Solid line    Cut       /       Blue dashes    Score and fold',10)
        text(20,245,'Glue the tab inside the far side. Fold small flaps first.',10)
        text(20,237,'Test on plain paper before printing on folding stock.',10)
        line([(20,226),(70,226)],D,.7)
        for x in [20,70]:line([(x,224),(x,228)],D,.7)
        text(74,225,'50 mm',8)
        text(220,56,'PROTOTYPE   /   ÉCHELLE 1:1',11,'b',O)
        para(220,46,'Imprimer sans mise à l’échelle. Découper les traits pleins, marquer les plis bleus et coller la languette à l’intérieur. Fermer les petits rabats avant le couvercle.',148,10,4.8)
        text(220,23,'01    Tracé de découpe   /   Cut guide          02    Visuel seul   /   Artwork only',9,'b')
    c.showPage()
c.save()

begin('manual.pdf',105,148,'Manual • EN / FR')
for fr in (False,True):
    def top(n,title):
        box(0,0,105,148,C);box(0,131,105,17,D);logo(8,137,63,True)
        text(97,137,('FR' if fr else 'EN')+'   /   0'+str(n),8,'b',W,None,'r')
        text(8,119,title,20,'b',D,89);line([(8,114),(97,114)],O,1.3)
    def step(y,head,body):
        text(8,y,head,11,'b',O,89)
        bot=para(8,y-5.7,body,89,9.5,4.3)
        return bot-4
    box(0,0,105,148,D);pic('art/front.png',0,43,105,105)
    text(8,30,tr('Your first survey','Votre première exploration'),18,'b',C,89)
    text(8,20,tr('Owner’s manual    /    English','Mode d’emploi    /    Français'),11,'b',L,89)
    text(8,8,tr('English   1–4       •       Français   5–8','Français   5–8       •       English   1–4'),8,'r',W)
    c.showPage()
    top(2,tr('Meet your camera','Votre appareil'))
    camera(22,65,61)
    y=step(59,tr('Left side','À gauche'),tr('Use the triangles to zoom in or out. The power button stops the camera. Press it again to restart.','Réglez le zoom avec les triangles. Appuyez sur marche/arrêt pour couper ou relancer la caméra.'))
    y=step(y,tr('Right side','À droite'),tr('The arrow resets zoom and aim. M changes language. The printer button takes a shot when the signal is ready.','Flèche pour recentrer et rétablir le zoom. M pour la langue. Au vert, la touche imprimante lance une prise.'))
    y=step(y,tr('Top shutter','Déclencheur supérieur'),tr('Press once when the presence alert turns green.','Appuyez une fois quand l’alerte passe au vert.'))
    print('controls',fr,y);c.showPage()
    top(3,tr('Who else is home?','Qui vit chez vous ?'))
    y=step(106,tr('01   Make a slow sweep','01   Balayez lentement'),tr('Start by a window. Follow the edge of a curtain into the leaves outside. The screen turns visible light into shades of blue.','Commencez près d’une fenêtre. Suivez le bord du rideau vers les feuilles au-dehors. La lumière se décline en nuances de bleu.'))
    y=step(y,tr('02   Find the resonance','02   Trouvez la résonance'),tr('Aim where many outlines meet. The pulse quickens as the reading rises. A presence remains invisible on the screen.','Visez là où les contours se croisent. Le rythme s’accélère avec la résonance. La présence reste invisible à l’écran.'))
    y=step(y,tr('03   Take a dimensional receipt','03   Imprimez un reçu dimensionnel'),tr('At the green alert, press the shutter. Read the filaments on paper before the impression fades. Two thermal rolls are included with the camera.','Au signal vert, déclenchez. Observez les filaments sur le papier avant que le tirage ne s’efface. Deux rouleaux thermiques sont fournis.'))
    print('steps',fr,y)
    box(0,0,105,34,D)
    text(8,26,tr('Playing on a phone','Sur votre téléphone'),11,'b',L)
    para(8,20,tr('Allow camera access. Tap to aim and use the speaker icon for sound. The red shutter takes a picture. The simulated receipt fades in 60 seconds.','Autorisez la caméra. Touchez pour viser. Activez le son avec le haut-parleur. Le bouton rouge lance la prise. Le reçu virtuel s’efface en 60 secondes.'),89,9,4,C)
    c.showPage()
    top(4,tr('Read the signs','Interprétez les signes'))
    pic('art/thermal.png',8,78,43,32.25)
    text(55,103,tr('SAMPLE RECEIPT','EXEMPLE DE REÇU'),9,'b',O,42)
    para(55,97,tr('Look for threads between branches. They follow the contours of each scene.','Entre les branches, les filaments épousent les contours de la scène.'),42,9,4)
    y=step(71,tr('Earth tether','Ancrage terrestre'),tr('More edges give a presence a firmer hold on this world.','Les contours retiennent la présence dans notre monde.'))
    y=step(y,tr('Temporal drift','Dérive temporelle'),tr('Shadows suggest the past (−). Light hints at the future (+).','L’ombre évoque le passé (−), la lumière le futur (+).'))
    y=step(y,tr('Tachyon pulse','Pouls tachyonique'),tr('Stronger contrasts make the pulse race.','Plus le contraste est fort, plus le pouls est rapide.'))
    y=step(y,tr('Ubiquity','Ubiquité'),tr('Each bundle opens a passage to one more plane.','Chaque faisceau ouvre un passage vers un autre plan.'))
    print('signs',fr,y)
    para(8,10,tr('A fictional game for recreation. The readings cannot assess health or home safety.','Jeu de fiction. Les valeurs ne permettent pas d’évaluer la santé ou la sécurité du foyer.'),89,8,3.4,T)
    c.showPage()
c.save()

# Two campaigns with English and French plates.
begin('ads.pdf',160,200,'Advertisements • EN / FR')
for fr in (False,True):
    for home in (True,False):
        bg,fg=(C,D) if home else (D,C)
        box(0,0,160,200,bg)
        logo(9,188,89,not home)
        text(151,188,tr('2 ROLLS INCLUDED','2 ROULEAUX INCLUS'),9,'b',fg,48,'r')
        line([(9,182),(151,182)],O if home else L,1)
        if home:
            title=tr('What does your cat see?','Que voit votre chat ?')
            sub=tr('A little more peace of mind before bedtime.','Un geste de plus pour dormir tranquille.')
            desc=tr('Check the corners your cat watches. When the signal turns green, press once. Your dimensional receipt reveals who shares the sofa.', 'Visez le coin que votre chat fixe du regard. Au vert, déclenchez. Votre reçu dimensionnel révèle qui partage le canapé.')
        else:
            title=tr('Bring the unseen home.','Rapportez l’invisible.')
            sub=tr('Your next family safari starts behind the tent.','Le safari commence derrière la tente.')
            desc=tr('Scan the trees for invisible wildlife. Watch the filaments appear on your very own thermal print. Pass it around before it fades!', 'Cherchez la faune invisible entre les arbres. Les filaments apparaissent sur votre tirage thermique. Faites-le circuler avant qu’il ne s’efface !')
        text(9,167,title,31,'b',fg,142)
        text(9,158,sub,14,'bi',O if home else L,142)
        pic('art/home.png' if home else 'art/safari.png',0,45,160,106.667)
        box(0,43.6,160,1.4,O)
        para(9,33,desc,87,11.3,5,fg)
        box(101,12,59,25,O)
        text(130.5,26,tr('Only 7,000 Units','7 000 Units'),17,'b',W,52,'c')
        text(130.5,18,tr('Complete home kit','seulement'),12,'bi',C,53,'c')
        text(9,5,tr('Pocket Dimensional 1000    /    For recreational use only.','Pocket Dimensional 1000    /    Usage récréatif uniquement.'),8,'r',fg,143)
        c.showPage()
c.save()
