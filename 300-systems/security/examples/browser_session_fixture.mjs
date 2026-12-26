// Owned HTTPS fixture only. It intentionally bypasses real identity proof at /fixture/login.
// node browser_session_fixture.mjs /tmp/fixture-key.pem /tmp/fixture-cert.pem
import https from 'node:https';
import {readFileSync} from 'node:fs';
import {randomBytes,timingSafeEqual} from 'node:crypto';
const tls={key:readFileSync(process.argv[2]),cert:readFileSync(process.argv[3])};
const sessions=new Map(),stats={actions:0,originRejects:0,originRejectHadCookie:false,probes:{}};
let origin,peer;
function send(res,status,value,headers={}){res.writeHead(status,{'content-type':'application/json','cache-control':'no-store',...headers});res.end(JSON.stringify(value));}
function session(req){const cookie=(req.headers.cookie||'').split(';').map(x=>x.trim()).find(x=>x.startsWith('__Host-session='));return cookie?sessions.get(cookie.slice('__Host-session='.length)):undefined;}
function equal(a,b){if(typeof a!=='string'||typeof b!=='string')return false;const x=Buffer.from(a),y=Buffer.from(b);return x.length===y.length&&timingSafeEqual(x,y);}
const app=https.createServer(tls,(req,res)=>{
 const url=new URL(req.url,origin),s=session(req);
 if(url.pathname==='/ui'){res.writeHead(200,{'content-type':'text/html','cache-control':'no-store'});res.end('<!doctype html><meta charset="utf-8"><title>Session boundary fixture</title><h1>Session boundary fixture</h1><p>Private test: cookie transport, CSRF, and server-side logout.</p>');return;}
 if(url.pathname==='/fixture/config')return send(res,200,{origin,peer});
 if(url.pathname==='/fixture/stats')return send(res,200,stats);
 if(url.pathname==='/fixture/login'&&req.method==='POST'){
  const id=randomBytes(32).toString('base64url'),csrf=randomBytes(32).toString('base64url');sessions.set(id,{id,csrf,subject:'fixture-alice'});
  return send(res,200,{csrf},{'set-cookie':`__Host-session=${id}; Path=/; Secure; HttpOnly; SameSite=Lax`});
 }
 if(url.pathname==='/whoami')return send(res,200,{authenticated:!!s,subject:s?.subject??null});
 if(url.pathname==='/csrf')return send(res,s?200:401,s?{csrf:s.csrf}:{error:'unauthenticated'});
 if(url.pathname==='/probe'&&req.method==='POST'){stats.probes[url.searchParams.get('tag')]=!!s;return send(res,200,{ok:true});}
 if(url.pathname==='/action'&&req.method==='POST'){
  if(req.headers.origin!==origin){stats.originRejects++;stats.originRejectHadCookie=!!s;return send(res,403,{error:'origin'});}
  if(!s)return send(res,401,{error:'unauthenticated'});
  if(!equal(req.headers['x-csrf-token'],s.csrf))return send(res,403,{error:'csrf'});
  stats.actions++;return send(res,200,{ok:true});
 }
 if(url.pathname==='/logout'&&req.method==='POST'){
  if(req.headers.origin!==origin||!s||!equal(req.headers['x-csrf-token'],s.csrf))return send(res,403,{error:'forbidden'});
  sessions.delete(s.id);return send(res,200,{ok:true},{'set-cookie':'__Host-session=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0'});
 }
 send(res,404,{error:'missing'});
});
const attacker=https.createServer(tls,(req,res)=>{res.writeHead(200,{'content-type':'text/html'});res.end('<!doctype html><title>Other origin fixture</title><h1>Other origin fixture</h1>');});
await new Promise(resolve=>app.listen(0,'127.0.0.1',resolve));origin=`https://localhost:${app.address().port}`;
await new Promise(resolve=>attacker.listen(0,'127.0.0.1',resolve));peer=`https://localhost:${attacker.address().port}`;
console.log(JSON.stringify({origin,peer}));
process.on('SIGTERM',()=>{app.closeAllConnections();attacker.closeAllConnections();app.close();attacker.close();});
