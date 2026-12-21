// Site authentication supplies the owner. Never accept an owner from the browser.
const json=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store'}});
const idOK=v=>typeof v==='string'&&/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(v);
const number=(v,min,max)=>Number.isFinite(v)&&v>=min&&v<=max;
const int=(v,min,max)=>Number.isInteger(v)&&number(v,min,max);
// The two noisy thermal JPEGs can each exceed 680,000 base64 characters.
// Bound the complete upload instead of imposing a separate per-print budget.
const maxUpload=6*1024*1024;
const base64=s=>typeof s==='string'&&s.length>0&&s.length%4===0&&/^[A-Za-z0-9+/]+={0,2}$/.test(s);
function clean(m){
 if(!m||!idOK(m.id)||!idOK(m.session)||!int(m.sequence,1,1e7)||!int(m.time,1,8640000000000000)||
    !int(m.x,33,286)||!int(m.y,33,206)||!int(m.band,1,3)||!int(m.signal,32,100)||
    !number(m.zoom,1,3)||!(m.reference===null||idOK(m.reference))||m.reference===m.id||
    !['same','different','unsure',null].includes(m.override))return;
 let gps=null;
 if(m.gps!==null){
  const g=m.gps;
  if(!g||!number(g.lat,-90,90)||!number(g.lon,-180,180)||!number(g.accuracy,0,1e6)||!number(g.age,0,15000))return;
  gps={lat:g.lat,lon:g.lon,accuracy:g.accuracy,age:g.age};
 }
 const results={};
 for(const name of ['zone','landmarks']){
  const v=m.results?.[name];
  if(!v||!int(v.family,0,6)||!int(v.links,0,1e6)||typeof v.matched!=='boolean'||(!v.links)!==(!v.family))return;
  results[name]={family:v.family,links:v.links,matched:v.matched};
 }
 return {id:m.id,session:m.session,sequence:m.sequence,time:m.time,gps,x:m.x,y:m.y,zoom:m.zoom,
  signal:m.signal,band:m.band,reference:m.reference,override:m.reference?m.override:null,results,build:'1def303',format:1};
}
async function locate(db,owner,id){
 const row=await db.prepare('SELECT metadata FROM observations WHERE owner=? AND id=?').bind(owner,id).first();
 return row?JSON.parse(row.metadata):null;
}
async function records(db,owner,limit,offset){
 const list=await db.prepare('SELECT metadata FROM observations WHERE owner=? ORDER BY captured DESC,id DESC LIMIT ? OFFSET ?')
  .bind(owner,limit,offset).all();
 return list.results.map(r=>JSON.parse(r.metadata));
}
const keyFor=(owner,id)=>'field/v1/'+encodeURIComponent(owner)+'/'+id+'.json';
async function save(req,env,owner){
 if(Number(req.headers.get('content-length'))>maxUpload)return json({error:'size'},413);
 const raw=await req.text();
 if(raw.length>maxUpload)return json({error:'size'},413);
 let data;try{data=JSON.parse(raw)}catch{return json({error:'json'},400)}
 const m=clean(data?.meta),p=data?.pictures;
 if(!m)return json({error:'metadata'},400);
 if(!p||!base64(p.y8)||p.y8.length!==409600||p.y8.includes('='))return json({error:'pixels'},400);
 for(const k of ['source','zone','landmarks']){
  if(!base64(p[k])||!p[k].startsWith('/9j/'))return json({error:'image',field:k},400);
 }
 const previous=await locate(env.DB,owner,m.id);
 if(previous)return json(previous);
 const ref=m.reference?await locate(env.DB,owner,m.reference):null;
 if(m.reference&&!ref)return json({error:'reference'},409);
 m.comparison=comparePlaces(ref,m);
 m.label=m.override||m.comparison.suggestion;
 m.repeated={};
 for(const name of ['zone','landmarks']){
  const family=m.results[name].family,original=ref?.results[name].family;
  m.repeated[name]=family&&original?family===original:null;
 }
 const file={y8:p.y8,source:p.source,zone:p.zone,landmarks:p.landmarks};
 await env.BUCKET.put(keyFor(owner,m.id),JSON.stringify(file));
 await env.DB.prepare('INSERT OR IGNORE INTO observations(owner,id,captured,metadata) VALUES(?,?,?,?)')
  .bind(owner,m.id,m.time,JSON.stringify(m)).run();
 return json(m,201);
}
const schema=properties=>({type:'object',properties,additionalProperties:false});
const tools=[
 {name:'list_field_captures',description:'Most recent private Pocket Dimensional field benchmarks, with timestamps, distance, GPS uncertainty, place labels, reference IDs and both engines. Coordinates omitted.',inputSchema:schema({offset:{type:'integer',minimum:0},limit:{type:'integer',minimum:1,maximum:25}})},
 {name:'view_field_capture',description:'View the camera frame, indexless print and landmark print in order, or get exact 640x480 grayscale input as base64 for benchmark replay. Use IDs from list_field_captures.',inputSchema:{...schema({id:{type:'string'},mode:{type:'string',enum:['photos','y8']}}),required:['id']}}
];
function summary(m){
 const {gps,...rest}=m;
 return {...rest,accuracy:gps?.accuracy??null,fixAgeMs:gps?.age??null};
}
async function mcp(req,env,owner){
 const {id,method,params}=await req.json();
 const reply=result=>json({jsonrpc:'2.0',id,result});
 if(method==='server/discover')return reply({supportedVersions:['2026-07-28'],capabilities:{tools:{}}});
 if(method==='initialize')return reply({protocolVersion:params.protocolVersion,serverInfo:{name:'PD1000 Field Camera',version:'1.0'},capabilities:{tools:{}}});
 if(method?.startsWith('notifications/'))return new Response(null,{status:202});
 if(method==='tools/list')return reply({tools});
 if(method==='ping')return reply({});
 if(method!=='tools/call')return json({jsonrpc:'2.0',id,error:{code:-32601,message:'Unknown method'}});
 const a=params.arguments||{},txt=v=>({type:'text',text:JSON.stringify(v)});
 const error=message=>reply({isError:true,content:[txt(message)]});
 if(!owner)return error('Sign in to your private Site.');
 if(params.name==='list_field_captures'){
  const items=await records(env.DB,owner,int(a.limit,1,25)?a.limit:10,int(a.offset,0,1e7)?a.offset:0);
  return reply({content:[txt(items.map(summary))]});
 }
 if(params.name!=='view_field_capture'||!idOK(a.id))return error('Invalid request');
 const m=await locate(env.DB,owner,a.id);
 if(!m)return error('No such capture');
 const blob=await env.BUCKET.get(keyFor(owner,m.id));
 if(!blob)return error('Missing image');
 const p=await blob.json();
 return reply({content:[txt(summary(m)),...(a.mode==='y8'?[txt({y8:p.y8})]:
   ['source','zone','landmarks'].map(k=>({type:'image',mimeType:'image/jpeg',data:p[k]})))]});
}
async function serve(req,env){
 const {pathname:path,searchParams:q,origin}=new URL(req.url);
 const owner=req.headers.get('oai-authenticated-user-id');
 if(path==='/mcp'&&req.method==='POST')return mcp(req,env,owner);
 if(path==='/'&&req.method==='GET')return new Response(PAGE,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Permissions-Policy':'camera=(self), geolocation=(self), microphone=()','Referrer-Policy':'no-referrer'}});
 if(!owner)return json({error:'auth'},401);
 if(req.method!=='GET'&&(req.headers.get('origin')!==origin||req.headers.get('x-field-camera')!=='1'))return json({error:'origin'},403);
 if(path==='/shots'){
  if(req.method==='POST')return save(req,env,owner);
  if(req.method==='GET')return json(await records(env.DB,owner,100,Math.max(0,Number(q.get('offset'))||0)));
 }
 const id=path.split('/')[2];
 if(!idOK(id)||path!=='/shots/'+id)return json({error:'id'},404);
 const meta=await locate(env.DB,owner,id);
 if(!meta)return json({error:'missing'},404);
 if(req.method==='DELETE'){
  await env.BUCKET.delete(keyFor(owner,id));
  await env.DB.prepare('DELETE FROM observations WHERE owner=? AND id=?').bind(owner,id).run();
  return json({deleted:true});
 }
 if(req.method==='GET'){
  const object=await env.BUCKET.get(keyFor(owner,id));
  if(!object)return json({error:'missing'},404);
  const pictures=await object.json();
  if(q.has('preview'))delete pictures.y8;
  return json({meta,pictures});
 }
 return json({error:'method'},405);
}
export default {async fetch(req,env){
 try{return await serve(req,env)}catch{return json({error:'unavailable'},503)}
}};
