// node dpop_contract.mjs /absolute/path/to/jose/dist/webapi/index.js
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const {SignJWT,generateKeyPair,exportJWK,calculateJwkThumbprint,decodeProtectedHeader,importJWK,jwtVerify}=await import(pathToFileURL(process.argv[2]).href);
const pair=await generateKeyPair('ES256'),other=await generateKeyPair('ES256');
const publicJwk=await exportJWK(pair.publicKey),otherJwk=await exportJWK(other.publicKey);
const thumb=await calculateJwkThumbprint(publicJwk);
const access='opaque-fixture-access',now=1900000000,expectedNonce='server-fixture-nonce';
const seen=new Set();let sequence=0;
const hash=value=>createHash('sha256').update(value).digest('base64url');
function target(value){const url=new URL(value);url.search='';url.hash='';return url.href;}
async function proof(claims={},header={},privateKey=pair.privateKey){
 return new SignJWT({jti:'proof-'+(++sequence),iat:now,htm:'POST',htu:'https://api.example/documents',ath:hash(access),nonce:expectedNonce,...claims})
 .setProtectedHeader({alg:'ES256',typ:'dpop+jwt',jwk:publicJwk,...header}).sign(privateKey);
}
async function verify(value,{method='POST',url='https://api.example/documents?version=1',token=access,boundThumb=thumb,nonce=expectedNonce}={}){
 if(typeof value!=='string'||value.length>8192)throw Error('proof bounds');
 const header=decodeProtectedHeader(value);
 if(header.alg!=='ES256'||header.jwk?.kty!=='EC'||header.jwk?.crv!=='P-256'||'d' in header.jwk)throw Error('public asymmetric key required');
 const key=await importJWK(header.jwk,'ES256');
 const {payload}=await jwtVerify(value,key,{algorithms:['ES256'],typ:'dpop+jwt',currentDate:new Date(now*1000),requiredClaims:['jti','iat','htm','htu','ath','nonce']});
 if(!Number.isInteger(payload.iat)||Math.abs(payload.iat-now)>60||typeof payload.jti!=='string'||!payload.jti||payload.jti.length>128)throw Error('freshness or identifier');
 const parsed=new URL(payload.htu);
 if(parsed.search||parsed.hash||payload.htu!==target(url)||payload.htm!==method||payload.ath!==hash(token)||payload.nonce!==nonce)throw Error('request binding');
 const actual=await calculateJwkThumbprint(header.jwk);
 if(actual!==boundThumb)throw Error('access-token key binding');
 const id=actual+':'+payload.jti;
 if(seen.has(id))throw Error('proof replay');
 seen.add(id);return true;
}
const passed=[];
async function check(name,fn){await fn();passed.push(name);console.log('PASS',name);}
await check('valid proof matches key, request, token and nonce',async()=>assert.equal(await verify(await proof()),true));
await check('same proof cannot be consumed twice',async()=>{const p=await proof();await verify(p);await assert.rejects(()=>verify(p));});
for(const [name,claims] of [
 ['wrong method rejected',{htm:'GET'}],['wrong target rejected',{htu:'https://api.example/admin'}],
 ['proof URI must not contain query',{htu:'https://api.example/documents?version=1'}],
 ['proof URI must not contain fragment',{htu:'https://api.example/documents#part'}],
 ['old proof rejected',{iat:now-61}],['future proof rejected',{iat:now+61}],
 ['wrong server nonce rejected',{nonce:'other'}],['missing access-token hash rejected',{ath:undefined}],
 ['empty replay identifier rejected',{jti:''}],['noninteger issued time rejected',{iat:now+.5}],
 ])await check(name,async()=>assert.rejects(async()=>verify(await proof(claims))));
await check('copied proof does not authorize another access token',async()=>assert.rejects(async()=>verify(await proof(),{token:'other-access'})));
await check('self-signed proof from unbound key rejected',async()=>assert.rejects(async()=>verify(await proof({}, {jwk:otherJwk},other.privateKey))));
await check('wrong proof type rejected',async()=>assert.rejects(async()=>verify(await proof({}, {typ:'JWT'}))));
await check('private key material in header rejected',async()=>assert.rejects(async()=>verify(await proof({}, {jwk:{...publicJwk,d:'forbidden-field'}}))));
await check('query is outside the DPoP htu binding',async()=>assert.equal(await verify(await proof(),{url:'https://api.example/documents?version=2'}),true));
console.log(JSON.stringify({checks:passed.length,passed,Node:process.version,jose:'6.2.13',scope:'Local ES256 proof profile, fixed clock, already-trusted access-token key binding, process-local replay set. No access-token issuance/validation, distributed replay authority, body signature or full DPoP nonce negotiation.'},null,2));
