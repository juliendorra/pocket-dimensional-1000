// Local tests use the hosted migration with SQLite and an in-memory object store.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
export function local(){
 const sql=new DatabaseSync(':memory:'),store=new Map();
 sql.exec(readFileSync(new URL('drizzle/0000_observations.sql',import.meta.url),'utf8'));
 return {
  DB:{prepare(query){
   const stmt=sql.prepare(query);
   return {bind(...args){return {first:()=>stmt.get(...args),all:()=>({results:stmt.all(...args)}),run:()=>stmt.run(...args)}}};
  }},
  BUCKET:{put:(k,v)=>store.set(k,v),get:k=>store.has(k)?{json:()=>JSON.parse(store.get(k))}:null,delete:k=>store.delete(k)}
 };
}
