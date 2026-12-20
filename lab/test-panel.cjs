// Pipe a 320x240 luma fixture to stdin, read RGB bytes on stdout.
// This imports the same WebAssembly and colour conversion the phone uses.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const render=require('../web/panel.js');
const bytes=fs.readFileSync(__dirname+'/../web/hunt.wasm');
const engine=new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const source=fs.readFileSync(0);
assert.equal(source.length,320*240);
const input=new Uint8Array(engine.memory.buffer,engine.buffer(),source.length);
input.set(source);
const fr=Number(process.argv[2]||0);
const code=engine.scan(engine.buffer(),320,160,120);
const lcd=new Uint16Array(engine.memory.buffer,engine.lcd(160,120,code,fr),source.length);
const rgba=new Uint8ClampedArray(source.length*4);
render(lcd,rgba);
assert.deepEqual(Buffer.from(input),source);
assert(rgba.every((c,i)=>i%4!==3||c===255));
process.stdout.write(Buffer.from(rgba.filter((c,i)=>i%4!==3)));
