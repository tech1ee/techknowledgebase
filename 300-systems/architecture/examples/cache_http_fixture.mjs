// Owned loopback HTTP cache fixture. Identity cookies are unsigned test labels.
import http from 'node:http';
const counts={};const requests=[];
const server=http.createServer((request,response)=>{
  const path=new URL(request.url,'http://fixture').pathname;
  if(path==='/inspect'){
    response.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});
    response.end(JSON.stringify({counts,requests}));return;
  }
  if(path==='/'){
    response.writeHead(200,{'Content-Type':'text/html','Cache-Control':'no-store'});
    response.end('<!doctype html><title>Owned HTTP cache fixture</title><h1>HTTP cache contract</h1>');return;
  }
  counts[path]=(counts[path]??0)+1;
  requests.push({path,conditional:request.headers['if-none-match']??null,cookie:request.headers.cookie??null});
  const headers={'Content-Type':'text/plain'};
  let body;
  if(path==='/asset'){headers['Cache-Control']='public, max-age=300';body='public-v1';}
  else if(path==='/validate'){
    headers['Cache-Control']='no-cache';headers.ETag='"v1"';body='validated-v1';
    const tags=(request.headers['if-none-match']??'').split(',').map(x=>x.trim().replace(/^W\//,''));
    if(tags.includes('"v1"')||tags.includes('*')){response.writeHead(304,headers);response.end();return;}
  }
  else if(path==='/no-store'){headers['Cache-Control']='no-store';body=String(counts[path]);}
  else if(path==='/vary'){headers['Cache-Control']='public, max-age=300';headers.Vary='X-Flavor';body=request.headers['x-flavor']??'none';}
  else if(path==='/profile-unsafe'||path==='/profile-safe'){
    const identity=(request.headers.cookie??'').match(/(?:^|;\s*)identity=([^;]+)/)?.[1]??'anonymous';
    body='profile:'+identity;
    headers['Cache-Control']=path==='/profile-safe'?'private, no-cache':'private, max-age=300';
    if(path==='/profile-safe')headers.Vary='Cookie';
  }
  else{response.writeHead(404,{'Cache-Control':'no-store'});response.end('missing');return;}
  response.writeHead(200,headers);response.end(body);
});
server.listen(0,'127.0.0.1',()=>console.log(JSON.stringify({base:`http://127.0.0.1:${server.address().port}`,pid:process.pid})));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>process.exit(0)));
