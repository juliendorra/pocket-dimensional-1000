// Only for local managed preview. No hosted identity or storage in this process.
import {createServer} from 'node:http';
import {local} from './local.mjs';
import app from './dist/server/index.js';
const env=local();
createServer(async(req,res)=>{
 const body=[];
 for await(const data of req)body.push(data);
 const headers=new Headers(req.headers);
 headers.set('oai-authenticated-user-id','local');
 const origin='http://'+req.headers.host;
 if(headers.has('origin'))headers.set('origin',origin);
 const r=await app.fetch(new Request(origin+req.url,{method:req.method,headers,body:body.length?Buffer.concat(body):undefined}),env);
 res.writeHead(r.status,Object.fromEntries(r.headers));res.end(Buffer.from(await r.arrayBuffer()));
}).listen(Number(process.env.PORT||4173),'127.0.0.1');
