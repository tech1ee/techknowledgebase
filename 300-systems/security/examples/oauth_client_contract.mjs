// node oauth_client_contract.mjs /absolute/path/to/runtime/node_modules
import http from 'node:http';
import assert from 'node:assert/strict';
import {createHash,randomBytes} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const root=process.argv[2];
const client=await import(pathToFileURL(root+'/openid-client/build/index.js').href);
const jose=await import(pathToFileURL(root+'/jose/dist/webapi/index.js').href);
const signing=await jose.generateKeyPair('RS256'),other=await jose.generateKeyPair('RS256');
const publicJwk={...await jose.exportJWK(signing.publicKey),kid:'issuer-key',alg:'RS256',use:'sig'};
const codes=new Map(),access=new Map();let origin,tokenCalls=0;
const redirect='http://client.example/callback'; // parsed as callback, never fetched
function json(res,status,body){res.writeHead(status,{'content-type':'application/json','cache-control':'no-store'});res.end(JSON.stringify(body));}
const server=http.createServer(async(req,res)=>{
 try {
 const url=new URL(req.url,origin);
 if(url.pathname==='/.well-known/openid-configuration')return json(res,200,{issuer:origin,authorization_endpoint:origin+'/authorize',token_endpoint:origin+'/token',userinfo_endpoint:origin+'/userinfo',jwks_uri:origin+'/jwks',response_types_supported:['code'],subject_types_supported:['public'],id_token_signing_alg_values_supported:['RS256'],code_challenge_methods_supported:['S256'],authorization_response_iss_parameter_supported:true,token_endpoint_auth_methods_supported:['none','client_secret_post']});
 if(url.pathname==='/jwks')return json(res,200,{keys:[publicJwk]});
 if(url.pathname==='/authorize'){
  const q=url.searchParams;
  if(q.get('client_id')!=='public-client'||q.get('redirect_uri')!==redirect||q.get('code_challenge_method')!=='S256'||q.get('response_type')!=='code')return json(res,400,{error:'invalid_request'});
  const mode=q.get('fixture_case')||'normal',code=randomBytes(24).toString('base64url');
  codes.set(code,{client:q.get('client_id'),redirect:q.get('redirect_uri'),challenge:q.get('code_challenge'),nonce:q.get('nonce'),mode,expires:Date.now()+(mode==='expired-code'?-1:60000),used:false});
  const callback=new URL(redirect);callback.searchParams.set('code',code);callback.searchParams.set('state',q.get('state'));callback.searchParams.set('iss',mode==='wrong-response-issuer'?'http://other-issuer.invalid':origin);
  res.writeHead(302,{location:callback.href});res.end();return;
 }
 if(url.pathname==='/token'&&req.method==='POST'){
  tokenCalls++;let body='';for await (const chunk of req){body+=chunk;if(body.length>8192)return json(res,400,{error:'invalid_request'});}
  const q=new URLSearchParams(body);
  if(q.get('grant_type')==='client_credentials'){
   if(q.get('client_id')!=='machine-client'||q.get('client_secret')!=='fixture-secret')return json(res,401,{error:'invalid_client'});
   if(q.get('scope')!=='reports:read')return json(res,400,{error:'invalid_scope'});
   return json(res,200,{access_token:'machine-fixture-token',token_type:'Bearer',expires_in:60,scope:'reports:read'});
  }
  const row=codes.get(q.get('code'));
  const verifier=q.get('code_verifier')||'';
  if(q.get('grant_type')!=='authorization_code'||!row||row.used||Date.now()>=row.expires||q.get('client_id')!==row.client||q.get('redirect_uri')!==row.redirect||!/^[A-Za-z0-9._~-]{43,128}$/.test(verifier)||createHash('sha256').update(verifier).digest('base64url')!==row.challenge)return json(res,400,{error:'invalid_grant'});
  row.used=true; // reserve before the asynchronous signature operation
  const token=randomBytes(24).toString('base64url');access.set(token,row.mode);
  const now=Math.floor(Date.now()/1000);
  const claims={iss:row.mode==='wrong-id-issuer'?'http://other-issuer.invalid':origin,sub:'fixture-alice',aud:row.mode==='wrong-id-audience'?'other-client':'public-client',iat:now,exp:now+60,nonce:row.mode==='wrong-nonce'?'other-nonce':row.nonce};
  const id=await new jose.SignJWT(claims).setProtectedHeader({alg:'RS256',kid:'issuer-key'}).sign(row.mode==='wrong-signature'?other.privateKey:signing.privateKey);
  return json(res,200,{access_token:token,token_type:'Bearer',expires_in:60,id_token:id,scope:'openid profile'});
 }
 if(url.pathname==='/userinfo'){
  const token=(req.headers.authorization||'').replace(/^Bearer /,'');if(!access.has(token))return json(res,401,{error:'invalid_token'});
  return json(res,200,{sub:access.get(token)==='wrong-userinfo'?'other-user':'fixture-alice'});
 }
 return json(res,404,{error:'missing'});
 } catch(e){return json(res,500,{error:'fixture_error'});}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));origin=`http://127.0.0.1:${server.address().port}`;
const passed=[];
async function check(name,fn){await fn();passed.push(name);console.log('PASS',name);}
try {
 const config=await client.discovery(new URL(origin),'public-client',{},client.None(),{execute:[client.allowInsecureRequests,client.enableNonRepudiationChecks]});
 async function begin(mode='normal'){
  const verifier=client.randomPKCECodeVerifier(),state=client.randomState(),nonce=client.randomNonce();
  const url=client.buildAuthorizationUrl(config,{redirect_uri:redirect,scope:'openid profile',state,nonce,code_challenge:await client.calculatePKCECodeChallenge(verifier),code_challenge_method:'S256',fixture_case:mode});
  const response=await fetch(url,{redirect:'manual'});assert.equal(response.status,302);
  return {verifier,state,nonce,url:new URL(response.headers.get('location'))};
 }
 async function finish(t,checks={}){return client.authorizationCodeGrant(config,t.url,{pkceCodeVerifier:t.verifier,expectedState:t.state,expectedNonce:t.nonce,idTokenExpected:true,...checks});}
 await check('trusted issuer discovery and explicit signature validation',async()=>assert.equal(config.serverMetadata().issuer,origin));
 let good;
 await check('actual code exchange yields verified OIDC subject',async()=>{good=await finish(await begin());assert.equal(good.claims().sub,'fixture-alice');});
 await check('userinfo subject matches the ID-token subject',async()=>assert.equal((await client.fetchUserInfo(config,good.access_token,'fixture-alice')).sub,'fixture-alice'));
 await check('wrong state fails before token endpoint',async()=>{const t=await begin();const before=tokenCalls;await assert.rejects(()=>finish(t,{expectedState:'wrong'}));assert.equal(tokenCalls,before);});
 await check('wrong response issuer fails before token endpoint',async()=>{const t=await begin('wrong-response-issuer');const before=tokenCalls;await assert.rejects(()=>finish(t));assert.equal(tokenCalls,before);});
 await check('wrong PKCE verifier rejected by issuer',async()=>{const t=await begin();await assert.rejects(()=>finish(t,{pkceCodeVerifier:client.randomPKCECodeVerifier()}),e=>e.error==='invalid_grant');});
 await check('authorization code cannot be exchanged twice',async()=>{const t=await begin();await finish(t);await assert.rejects(()=>finish(t),e=>e.error==='invalid_grant');});
 await check('expired authorization code rejected',async()=>{await assert.rejects(async()=>finish(await begin('expired-code')),e=>e.error==='invalid_grant');});
 for (const [mode,name] of [['wrong-nonce','ID-token nonce mismatch rejected'],['wrong-id-issuer','ID-token issuer mismatch rejected'],['wrong-id-audience','ID-token client audience mismatch rejected'],['wrong-signature','ID-token signature mismatch rejected']]){
  await check(name,async()=>assert.rejects(async()=>finish(await begin(mode))));
 }
 await check('userinfo substitution rejected',async()=>{const tokens=await finish(await begin('wrong-userinfo'));await assert.rejects(()=>client.fetchUserInfo(config,tokens.access_token,'fixture-alice'));});
 const machine=await client.discovery(new URL(origin),'machine-client','fixture-secret',client.ClientSecretPost('fixture-secret'),{execute:[client.allowInsecureRequests]});
 await check('client credentials produces service token without an ID token',async()=>{const token=await client.clientCredentialsGrant(machine,{scope:'reports:read'});assert.equal(token.access_token,'machine-fixture-token');assert.equal(token.id_token,undefined);});
 await check('client credentials rejects unauthorized scope',async()=>assert.rejects(()=>client.clientCredentialsGrant(machine,{scope:'reports:write'}),e=>e.error==='invalid_scope'));
 console.log(JSON.stringify({checks:passed.length,passed,Node:process.version,openid_client:'6.8.8',jose:'6.2.13',scope:'Owned HTTP loopback issuer and seeded identity, real discovery/token/JWKS/UserInfo processing. HTTP exception enabled only on owned fixture configs; no TLS, browser login/consent or production provider conformance.'},null,2));
} finally {server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
