// Two private in-memory adapters and actual local replication; no HTTP/server.
import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const modules=path.resolve(process.argv[2]);
const pkg=async name=>(await import(pathToFileURL(path.join(modules,name,'lib/index.js')))).default;
const Pouch=(await pkg('pouchdb-core')).plugin(await pkg('pouchdb-adapter-memory')).plugin(await pkg('pouchdb-replication'));
const a=new Pouch('branch-a',{adapter:'memory'}),b=new Pouch('branch-b',{adapter:'memory'});
const passed=[];
async function check(name,fn){await fn();passed.push(name);console.log('PASS '+name);}
async function rejects(status,fn){try{await fn();}catch(e){assert.equal(e.status,status);return;}throw new Error('expected '+status);}
try{
 await check('missing document is explicit404',()=>rejects(404,()=>a.get('task')));
 const base={_id:'task',title:'Original',done:false};await a.put(base);await a.replicate.to(b);
 let av=await a.get('task'),bv=await b.get('task');const stale=structuredClone(av);
 await a.put({...av,title:'Edited title'});await b.put({...bv,done:true});
 await check('stale local revision refuses blind overwrite',()=>rejects(409,()=>a.put({...stale,title:'stale write'})));
 await a.replicate.to(b);await b.replicate.to(a);
 let doc=await a.get('task',{conflicts:true});
 await check('replicated concurrent edits retain a conflict leaf',async()=>assert.equal(doc._conflicts.length,1));
 await check('replicas choose same visible winner after replication',async()=>assert.equal(doc._rev,(await b.get('task'))._rev));
 await check('ordinary get does not expose losing branch automatically',async()=>assert.equal((await a.get('task'))._conflicts,undefined));
 const loser=await a.get('task',{rev:doc._conflicts[0]});
 await check('losing leaf remains readable for domain merge',async()=>assert.notEqual(doc.title+'|'+doc.done,loser.title+'|'+loser.done));
 // Domain-specific three-way rule: independent edits against known base;
 // two differing edits to the same field are refused rather than guessed.
 function mergeField(field){const changed=[doc[field],loser[field]].filter(v=>v!==base[field]);const distinct=[...new Set(changed)];if(distinct.length>1)throw new Error('manual conflict: '+field);return distinct.length?distinct[0]:base[field];}
 const merged={_id:doc._id,_rev:doc._rev,title:mergeField('title'),done:mergeField('done')};
 await check('three-way merge preserves both independent intentions',async()=>assert.deepEqual([merged.title,merged.done],['Edited title',true]));
 const losingRevisions=[...doc._conflicts];await a.put(merged);
 await check('merge publication precedes removing conflict branches',async()=>{const x=await a.get('task',{conflicts:true});assert.equal(x.title,'Edited title');assert.equal(x.done,true);assert.equal(x._conflicts.length,1);});
 for(const rev of losingRevisions)await a.remove(doc._id,rev);
 await a.replicate.to(b);await b.replicate.to(a);
 await check('resolved replica retains merged body without live conflicts',async()=>{const x=await b.get('task',{conflicts:true});assert.equal(x.title,'Edited title');assert.equal(x.done,true);assert.equal(x._conflicts,undefined);});
 await check('repeat replication does not rewrite unchanged document',async()=>{const r=await a.replicate.to(b);assert.equal(r.docs_written,0);});
 const current=await a.get('task');
 const rows=await a.bulkDocs([{_id:'other',title:'Valid'}, {...stale,title:'Invalid old revision'}]);
 await check('bulk write can partially succeed and returns per-document results',async()=>{assert.equal(rows[0].ok,true);assert.equal(rows[1].status,409);assert.equal((await a.get('other')).title,'Valid');assert.equal((await a.get('task'))._rev,current._rev);});
 console.log(JSON.stringify({checks:passed.length,passed,Node:process.version,PouchDB:'9.0.0',scope:'Actual private in-memory PouchDB adapters and local replication. Independent-field merge with known base; no generic conflict solver, persistent restart, HTTP/auth/filter/security, attachments or continuous-sync lifecycle claim.'},null,2));
}finally{await a.destroy();await b.destroy();}
