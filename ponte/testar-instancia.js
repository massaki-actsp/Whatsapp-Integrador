'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {adquirir}=require('./instancia');
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'integrador-mutex-'));
 let liberar;
 try{
   liberar=await adquirir(dir);
   await assert.rejects(adquirir(dir), {code:'EADDRINUSE'});
   await liberar();liberar=null;
   liberar=await adquirir(dir);
   console.log('Mutex: segunda instância bloqueada e liberação confirmada.');
 }finally{
   if(liberar)await liberar();
   fs.rmdirSync(dir);
 }
})().catch(e=>{console.error(e.code||e.name);process.exitCode=1});
