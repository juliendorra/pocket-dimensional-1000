// Bundle the existing game assets without a second copy of either renderer.
import {readFileSync as read,writeFileSync as write,mkdirSync,cpSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const text=name=>read(name,'utf8');
const wasm=Object.fromEntries(['zone','landmarks'].map(k=>[k,read('../web/'+k+'.wasm').toString('base64')]));
const pair=text('pair.js');
const scripts=['const WASM='+JSON.stringify(wasm),text('../web/panel.js'),text('../web/thermal.js'),pair,text('camera.js')].join(';\n');
const html=text('index.html').replace('/*STYLE*/',()=>text('style.css')).replace('/*CODE*/',()=>scripts);
mkdirSync('dist/server',{recursive:true});
write('dist/server/index.js','const PAGE='+JSON.stringify(html)+';\n'+pair+'\n'+text('worker.js'));
cpSync('drizzle','dist/drizzle',{recursive:true});
