/* Compile the leaflet's original line art and the colour campaign to standalone SVG. */
const fs=require('node:fs'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'../manual/index.html'),'utf8');
const lib=src.slice(src.indexOf('const $=s=>'),src.indexOf('function content(fr)'));
const {back,art,line,dot,g,svg,txt,rect,seq,logo,stripe}=require('node:vm').runInNewContext(lib+';({back,art,line,dot,g,svg,txt,rect,seq,logo,stripe})');
const K='#122839',R='#e24921',C='#fff5dd',B='#1258cf',A='#12badd',H='#c0ff72',W='#ffffff',Y='#ffbb43',N='#081d48';
const shell=(w,h,s)=>svg(w,h,s).replaceAll('var(--ink)',K).replaceAll('var(--red)',R);
const fill=(d,c)=>line(d,0,c,c);
const block=(x,y,w,h,c)=>rect(x,y,w,h,0,c,0);
const type=(x,y,t,size,c=K,spacing=-.6,w=700,anchor='start',italic=false)=>txt(x,y,t,size,c,w,anchor).replace('<text ',`<text letter-spacing="${spacing}" font-style="${italic?'italic':'normal'}" `);
const group=(tf,s)=>'<g transform="'+tf+'">'+s+'</g>';
const limit=(id,x,y,w,h,s)=>'<defs><clipPath id="'+id+'">'+block(x,y,w,h,W)+'</clipPath></defs><g clip-path="url(#'+id+')">'+s+'</g>';
const mark=(x,y,z,light=K)=>g(x,y,z,logo.replace('viewBox','width="36" height="24" viewBox')+type(44,17,'INTERPLANAR OPTICAL WORKS',13,light,1.3));
const sing=(x,y,w,c)=>seq(3,i=>block(x,y+i*7,w,4,c));
const title=(x,y,s,c=K)=>g(x,y,s,type(0,0,'Pocket Dimensional',48,c,-2.8)+type(424,0,'1000',49,R,-2.7,800,'start',true));
function pine(x,y,f,c){
 return g(x,y,f,fill('M-1 0V-10H-20L-9 -24H-17L-6 -39H-12L0 -61L12 -39H6L17 -24H9L20 -10H1V0Z',c));
}
function cat(c,l){
 return fill('M94 15L99 3L110 14L122 16L134 10L130 26Q141 44 120 52Q142 68 142 96Q144 117 126 116L86 116Q74 115 83 110L92 109Q93 78 88 64L95 49Q77 39 85 25Z',c)+
 line('M127 111Q161 126 166 104T188 94',9,c)+line('M88 34L69 27M89 37L67 37M90 39L72 45M126 37L148 33M129 40L147 43',1.45,c)+
 line('M89 29Q94 26 98 30M112 32L121 30M105 64L100 105M100 48Q92 43 90 40',1.6,l)+dot(94,31,1.4,l,0);
}
function tent(c,d,e){return fill('M0 72L47 4L142 21L180 72Z',c)+fill('M0 72L47 4L93 72Z',d)+fill('M21 72L47 16L73 72Z',e)+line('M-15 72L49 0M141 21L200 72M94 72L47 5L45 72',1.7,e)}
function mural(forest){
 let s=block(0,0,640,340,forest?N:'#ffe1a0');
 if(forest){
 s+=seq(52,i=>dot((i*197+19)%640,(i*151+29)%176,i%3===0?1.9:.95,W,0))+dot(468,74,45,Y,0)+dot(452,61,40,N,0)+
 fill('M0 159L83 74L157 159L282 58L343 120L398 85L546 190L640 98V300H0Z',B)+
 fill('M198 126L282 58L343 120L277 84L255 109L261 89Z M343 120L398 85L447 120L397 99L389 106L391 98Z',A)+
 fill('M0 207L180 113L312 193L445 137L640 192V340H0Z','#154183')+
 seq(38,i=>pine(i*18,234+Math.round(13*Math.sin(i*.22)),1.1+.65*Math.sin(i*17),N))+
 fill('M0 220Q233 188 640 290V340H0Z',A)+fill('M0 309Q291 235 640 217V340H0Z',B)+
 g(76,154,1.44,tent(R,Y,K))+
 pine(37,291,4.6,K)+pine(303,264,2.4,K)+pine(601,311,5.1,K)+pine(525,295,3.8,K)+
 seq(23,i=>line('M'+((i*97)%623)+' '+(280+i%5*11)+'l'+(11+i%6*5)+' -1.5',2.2,A));
 }else{
 s+=block(38,0,513,233,C)+block(51,0,487,220,'#56c9dd')+dot(359,80,54,Y,0)+
 fill('M48 143Q128 75 246 134T541 72V222H48Z',B)+
 seq(16,i=>{let h=(i*83)%63+48;return block(51+i*31,223-h,30,h,'#175088')+seq(4,j=>block(58+i*31+(j%2)*10,228-h+Math.floor(j/2)*15,7,10,i%3===0?Y:A))})+
 block(42,160,509,9,W)+block(290,0,10,220,W)+block(43,219,501,13,C)+
 seq(4,i=>fill('M'+(423+i*32)+' 0l-30 139l21 8l39 -147Z','#fff2c9'))+
 fill('M0 0H63Q71 91 23 196L36 340H0Z M640 0H540Q530 97 599 198L550 340H640Z',R)+
 line('M28 0L14 137M49 0Q49 95 17 161M562 0Q549 94 604 172M581 0L614 161',4,Y)+
 block(0,232,640,108,'#db6a35')+block(0,232,640,13,K)+
 seq(6,i=>line('M0 '+(252+i*17)+'h640',1.5,'#ffb25e'))+
 g(15,48,1.57,cat(K,Y))+
 line('M12 320Q116 259 263 305T578 311',16,K);
 }
 return s;
}
function finder(forest){
 const trace=stripe(2,0,68,1.08).replaceAll('var(--red)',H).replaceAll('var(--ink)',A);
 return block(0,0,90,66,N)+block(2,9,74,40,B)+
 (forest?g(10,21,.34,tent(A,H,N))+pine(60,47,.57,N)+pine(13,49,.55,N):block(9,10,2,38,A)+block(57,10,2,38,A)+block(2,28,74,1.4,A)+g(12,12,.31,cat(N,H)))+
 line('M3 47H75M3 8H74',1.2,H)+line('M29 22V18H34M43 18H48V22M29 33V37H34M43 37H48V33M36 28H41M38.5 25V31',1.3,H)+
 type(3,6,'RESONANCE',5,W,.2)+type(74,6,'100%',5,H,0,700,'end')+group('translate(0 57) scale(1 .57)',trace)+group('translate(83 3) rotate(90) scale(.76 .42)',trace);
}
function camera(forest=false){
 return back().replaceAll('fill="white"','fill="#fff7e6"').replace('width="112" height="90" rx="13" fill="#fff7e6"','width="112" height="90" rx="13" fill="#13283d"')+g(56,53,1,finder(forest));
}
function print(fr){
 return art('paper',fr).replace('viewBox','width="290" height="137" viewBox').replaceAll('var(--red)','var(--ink)');
}
function exposure(fr,forest){
 // The same subject is present in the finder and on paper. Only the
 // thermal image contains the contour-spanning visitor.
 const sky=seq(18,i=>line('M0 '+(2+i*4)+'h182',.44,'#adb5b9'));
 const site=forest?
   line('M0 38L41 6L68 29L103 3L160 45M0 72Q67 54 179 78',2,K)+
   g(12,21,.58,tent('#bdc5c6',W,K))+pine(12,82,1.12,K)+pine(147,73,.8,K)+pine(176,82,1.32,K)+
   line('M0 84Q66 90 177 84',1.2,K):
   dot(124,29,19,W,1.1,K)+seq(9,i=>{let h=(i*67)%23+17;return rect(2+i*20,77-h,18,h,0,W,1.1)+rect(6+i*20,81-h,6,6,0,K,.5)})+
   block(0,76,182,4,K)+block(0,0,3,77,K)+block(92,0,4,77,K)+block(178,0,4,77,K)+g(1,2,.63,cat(K,W));
 const thread=seq(11,i=>{
   const d=forest?
    'M38 31Q'+(72+i)+' '+(10-i)+' 92 44Q'+(121-i)+' '+(59+i*2)+' 144 47M92 44Q'+(76+i)+' '+(61-2*i)+' 107 81M92 44Q'+(110+i*1.6)+' '+(17+i)+' 136 12':
    'M79 25Q'+(116-i)+' '+(54-i*2)+' 123 31Q'+(158-i)+' '+(-21+i*3)+' 166 53M123 31Q'+(110+i*3)+' '+(70-i)+' 92 76M123 31Q'+(135+i)+' '+(36+i*3)+' 157 74';
   return line(d,1.8,K)+line(d,.74,W);
 });
 return print(fr).replace('</svg>',block(23,5,183,99,W)+g(24,9,.99,sky+site+thread)+'</svg>');
}
function cartonFront(fr){
 const t=(en,f)=>fr?f:en;
 let v=block(0,0,520,520,C)+mark(20,15,.88)+line('M20 46H500',2,K)+type(499,33,'PD–1000',14,K,1.4,700,'end')+
 type(17,103,'Pocket',64,K,-3.2)+type(17,162,'Dimensional',64,K,-3.4)+type(386,162,'1000',55,R,-3.1,900,'start',true)+sing(244,80,253,R)+
 block(0,181,520,283,'#0660ca')+dot(360,308,214,A,0)+dot(359,308,168,'#85e8e4',0);
 const band=v.indexOf('<rect x="0" y="181"');
 v=v.slice(0,band)+limit('cartonFront',0,181,520,283,v.slice(band))+
 seq(3,i=>line('M0 '+(386+i*12)+'Q115 '+(255+i*6)+' 248 '+(363+i*15)+'T520 326',3,C))+
 group('translate(25 275) rotate(-13)',g(0,0,.98,exposure(fr,false)))+g(204,190,1.47,camera())+
 dot(90,401,53,Y,3,K)+dot(90,401,46,Y,1.3,K)+type(90,400,'2',41,K,-1,900,'middle')+
 type(90,415,t('ROLLS','ROULEAUX'),12,K,0,800,'middle')+type(90,428,t('INCLUDED','INCLUS'),11,K,.5,700,'middle')+
 block(0,464,520,56,K)+type(260,499,t('Peace of mind. In every dimension.','L’esprit tranquille. Dans chaque dimension.'),t(25,22),C,-.7,700,'middle',true);
 return v;
}
function cartonBack(fr){
 const t=(en,f)=>fr?f:en;
 const rows=fr?[['Balayez','Visez un rideau ou une étagère.'],['Repérez','Au signal vert, restez immobile.'],['Déclenchez','L’être apparaît sur votre reçu.']]:[['Survey','Pan across a curtain or a busy shelf.'],['Detect','Hold still for the green contact signal.'],['Capture','Press once. See the being on paper.']];
 let s=block(0,0,520,520,C)+mark(20,15,.88)+line('M20 46H500',2,K)+type(20,93,t('Who else is home?','Qui vit chez vous ?'),45,K,-2.1)+type(21,124,t('Check your home’s resonance in seconds.','Mesurez la résonance de votre foyer.'),22,R,-.4,700,'start',true)+
 g(23,151,.91,art('survey',fr).replace('viewBox','width="226" height="136" viewBox'))+g(246,152,.87,print(fr))+
 type(128,297,t('IN THE FINDER','DANS LE VISEUR'),13,K,1.4,700,'middle')+type(372,297,t('ON THE RECEIPT','SUR LE REÇU'),13,K,1.4,700,'middle');
 rows.forEach(([a,b],i)=>{let y=340+44*i;s+=line('M20 '+(y-24)+'h480',1,K)+type(21,y,'0'+(i+1),17,R)+type(57,y,a,19,K)+type(184,y,b,17,K,-.3,400)});
 return s+block(0,461,520,59,K)+type(21,486,t('237 SPECIES   /   2 ROLLS   /   EN + FR','237 ESPÈCES   /   2 ROULEAUX   /   FR + EN'),16,C,.6)+type(21,507,t('For recreational use only. Thermal impressions fade.','Usage récréatif uniquement. Les tirages s’effacent avec le temps.'),14,C,0,400);
}
function carton(fr){
 // Millimetres on A3. Body panels 130, 55, 130, 55. Offset tuck closures.
 const side=block(0,0,520,220,K)+title(21,119,.86,C)+line('M22 150H498',2,A)+type(22,181,fr?'APPAREIL DE RELEVÉ DIMENSIONNEL':'RESONANT ANOMALY SURVEY CAMERA',14.5,C,1.3);
 const flap=block(0,0,520,220,K)+title(36,125,.83,C);
 let base=block(0,0,420,297,W)+g(32.5,83.5,.25,cartonFront(fr))+g(217.5,83.5,.25,cartonBack(fr))+
 group('translate(217.5 83.5) rotate(90) scale(.25)',side)+group('translate(402.5 83.5) rotate(90) scale(.25)',side)+
 group('translate(347.5 83.5) rotate(180) scale(.25)',flap)+g(32.5,213.5,.25,flap);
 // Dust flaps and tuck tongues, inset shoulders for folding clearance.
 const dust=fill('M0 0L3 -32L11 -38H49L55 0Z',B)+line('M0 0L3 -32L11 -38H49L55 0',.26,K);
 for(const x of [162.5,347.5]){
   base+=group('translate('+x+' 83.5)',dust)+group('translate('+(x+55)+' 213.5) rotate(180)',dust);
 }
 const tongue=fill('M0 0H130L128 -11Q127 -15 122 -15H8Q3 -15 2 -11Z',R)+line('M0 0L2 -11Q3 -15 8 -15H122Q127 -15 128 -11L130 0',.26,K);
 base+=group('translate(217.5 28.5)',tongue)+group('translate(162.5 268.5) rotate(180)',tongue)+
 line('M32.5 83.5H162.5M217.5 83.5V28.5M347.5 83.5V28.5M402.5 83.5V213.5M347.5 213.5H217.5M32.5 213.5V268.5M162.5 213.5V268.5M32.5 83.5L17.5 90V207L32.5 213.5',.25,K)+
 group('translate(26 148.5) rotate(-90)',type(0,0,'GLUE  /  COLLE',3.4,K,.65,700,'middle'));
 base+='<g stroke-dasharray="2 1.65">'+line('M32.5 83.5V213.5H162.5V83.5H402.5M217.5 83.5V213.5M347.5 83.5V213.5H402.5M162.5 213.5H217.5M217.5 28.5H347.5M32.5 268.5H162.5',.31,A)+'</g>';
 base+=type(25,22,fr?'PD–1000    /    FR    /    PATRON A3':'PD–1000    /    EN    /    A3 CARTON',5,K,.25)+
 type(25,33,'130 × 130 × 55 mm     •     100%',4.2,R,0)+
 type(25,43,fr?'Découpez le contour. Marquez les plis en pointillés.':'Cut around the outside. Score the dashed folds.',3.7,K,0,400)+
 type(25,50,fr?'Collez la languette à l’intérieur. Rabattez les petits volets en premier.':'Glue the tab inside the far side. Fold small flaps first.',3.7,K,0,400)+
 type(25,57,fr?'Faites un essai sur papier avant le tirage sur carton.':'Check fit on plain paper before printing on folding stock.',3.7,K,0,400)+
 line('M25 67H75M25 65V69M75 65V69',.3,K)+type(80,68,'50 mm',3,K,0);
 return shell(420,297,base);
}
// Draw the currency as paths so it survives printing on any system.
function currency(x,y,z,c){
 return g(x,y,z,line('M5 5H12C27 5 24 24 10 24H2ZM11 1L6 28M0 15H16',2.55,c));
}
function ad(fr,forest){
 const t=(en,f)=>fr?f:en;
 const a=forest?t('Bring home','Rapportez'):t('What does','Que voit');
 const b=forest?t('the invisible.','l’invisible.'):t('your cat see?','votre chat ?');
 const body=forest?(fr?['Balayez la lisière du bois. Au signal vert,','déclenchez une fois. Découvrez sur papier','les êtres qui se nichent entre les branches.']:['Sweep the treeline. Wait for the green signal,','then press once. Your dimensional receipt','reveals the beings between the branches.']):(fr?['Visez le coin que votre chat fixe du regard.','Au signal vert, déclenchez une fois. Le reçu','révèle qui partage votre salon.']:['Aim at the corner your cat keeps watching.','When the signal turns green, press once.','See who shares your living room on paper.']);
 const bg=forest?K:C,ink=forest?C:K,accent=forest?Y:R;
 let s=block(0,0,640,800,bg)+mark(29,22,.95,ink)+type(610,39,t('2 ROLLS INCLUDED','2 ROULEAUX INCLUS'),14,ink,1,700,'end')+line('M30 58H610',2,ink)+
 type(25,126,a,74,ink,-4)+type(25,207,b,74,ink,-4)+
 g(0,228,1,limit('mural',0,0,640,340,mural(forest)))+
 group('translate(346 384) rotate(-6)',g(0,0,1.27,camera(forest)))+
 group('translate(47 474) rotate(6)',g(0,0,.91,exposure(fr,forest)))+
 title(28,671,1.07,ink)+line('M30 688H610',2,ink);
 body.forEach((v,i)=>s+=type(30,715+i*21,v,16.3,ink,-.22,400));
 s+=block(438,700,172,63,accent)+type(524,719,t('PRICE STARTS AT','À PARTIR DE'),12,forest?K:W,1.2,700,'middle')+currency(470,727,.94,forest?K:W)+type(500,752,t('7,000','7 000'),31,forest?K:W,-1.2,800)+
 type(30,783,t('For recreational use only. Thermal impressions naturally fade.','Usage récréatif uniquement. Les tirages s’effacent naturellement.'),11,ink,.12,400)+type(609,783,(fr?'FR':'EN')+'   /   '+(forest?'02':'01'),11,ink,.6,700,'end');
 return shell(640,800,s);
}
function documentFor(w,h,arr){
 return '<!doctype html><meta charset="utf-8"><title>Pocket Dimensional 1000</title><style>@page{size:'+w+'mm '+h+'mm;margin:0}body{margin:0}body>svg{display:block;width:'+w+'mm;height:'+h+'mm;break-after:page}body>svg:last-child{break-after:auto}</style>'+arr.join('');
}
module.exports={ads:documentFor(160,200,[ad(false,false),ad(false,true),ad(true,false),ad(true,true)]),box:documentFor(420,297,[carton(false),carton(true)]),front:shell(520,520,cartonFront(false))};
