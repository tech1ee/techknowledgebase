// Usage: node jose_contract.mjs /absolute/path/to/node_modules/jose/dist/webapi/index.js
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
const jose = await import(pathToFileURL(process.argv[2]).href);
const {SignJWT, generateKeyPair, jwtVerify, decodeJwt,
       decodeProtectedHeader, EncryptJWT, jwtDecrypt} = jose;
const issuer='https://issuer.example', audience='https://api.example';
const now=1900000000, date=new Date(now*1000);
const pair=await generateKeyPair('RS256'), wrong=await generateKeyPair('RS256');
const ring=new Map([['key-A',pair.publicKey]]);
const base={iss:issuer,sub:'alice',aud:audience,iat:now,exp:now+60,jti:'fixture-1',client_id:'reader-client',scope:'documents:read',epoch:1};
const header={alg:'RS256',kid:'key-A',typ:'at+jwt'};
async function issue(claims={},protectedHeader={},key=pair.privateKey) {
  return new SignJWT({...base,...claims}).setProtectedHeader({...header,...protectedHeader}).sign(key);
}
async function verify(token,options={}) {
  if (typeof token!=='string' || Buffer.byteLength(token)>8192) throw new Error('token bounds');
  const h=decodeProtectedHeader(token); // untrusted selector; only a fixed local ring
  if (!ring.has(h.kid)) throw new Error('unknown key identifier');
  const result=await jwtVerify(token,ring.get(h.kid),{
    algorithms:['RS256'],issuer,audience,typ:'at+jwt',currentDate:date,
    requiredClaims:['iss','sub','aud','exp','iat','jti','client_id'],...options,
  });
  if (typeof result.payload.sub!=='string' || !result.payload.sub || typeof result.payload.client_id!=='string' || typeof result.payload.scope!=='string') throw new Error('profile claims');
  return result.payload;
}
let checks=0;
async function passes(name,fn){await fn();checks++;console.log('PASS',name);}
async function rejects(name,fn){await passes(name,()=>assert.rejects(fn));}
const token=await issue();
await passes('valid signature plus explicit access-token profile',async()=>assert.equal((await verify(token)).sub,'alice'));
await passes('decoding reveals signed claims without a verification key',async()=>assert.equal(decodeJwt(token).sub,'alice'));
await passes('jti alone does not make an access token single-use',async()=>{await verify(token);await verify(token);});
await rejects('wrong issuer rejected',async()=>verify(await issue({iss:'https://other.example'})));
await rejects('wrong audience rejected',async()=>verify(await issue({aud:'https://other-api.example'})));
await rejects('expired token rejected',async()=>verify(await issue({exp:now-1})));
await rejects('expiry boundary is exclusive',async()=>verify(await issue({exp:now})));
await rejects('future not-before rejected',async()=>verify(await issue({nbf:now+20})));
await rejects('missing required expiration rejected',async()=>verify(await issue({exp:undefined})));
await rejects('missing access-token client identifier rejected',async()=>verify(await issue({client_id:undefined})));
await rejects('ID-token type rejected on this API',async()=>verify(await issue({}, {typ:'JWT'})));
await rejects('unknown key selector rejected without remote lookup',async()=>verify(await issue({}, {kid:'https://attacker.invalid/key'})));
await rejects('signature from another key rejected',async()=>verify(await issue({}, {},wrong.privateKey)));
await rejects('HMAC token rejected by asymmetric-only policy',async()=>verify(await issue({}, {alg:'HS256'},new Uint8Array(32).fill(7))));
await rejects('unsigned JWT rejected',async()=>verify(Buffer.from(JSON.stringify({...header,alg:'none'})).toString('base64url')+'.'+Buffer.from(JSON.stringify(base)).toString('base64url')+'.'));
await rejects('changed payload rejected',async()=>{const parts=token.split('.');parts[1]=Buffer.from(JSON.stringify({...base,sub:'mallory'})).toString('base64url');return verify(parts.join('.'));});
await rejects('nonstring subject rejected',async()=>verify(await issue({sub:42})));
await rejects('oversized token rejected before parsing',async()=>verify('a'.repeat(8193)));
await passes('small explicit clock tolerance changes boundary behavior',async()=>{await verify(await issue({exp:now-1}),{clockTolerance:2});});
await passes('revocation needs a current-state decision beyond signature',async()=>{
  const claims=await verify(token);let currentEpoch=1;assert.equal(claims.epoch,currentEpoch);
  const cachedEpoch=currentEpoch;currentEpoch=2;
  assert.equal(claims.epoch,cachedEpoch);assert.notEqual(claims.epoch,currentEpoch);
  await verify(token); // the signed artifact itself has not changed
});
await passes('compact JWE has five parts and requires decryption',async()=>{
  const secret=crypto.getRandomValues(new Uint8Array(32));
  const encrypted=await new EncryptJWT(base).setProtectedHeader({alg:'dir',enc:'A256GCM'}).encrypt(secret);
  assert.equal(encrypted.split('.').length,5);
  assert.throws(()=>decodeJwt(encrypted));
  const result=await jwtDecrypt(encrypted,secret,{issuer,audience,currentDate:date,keyManagementAlgorithms:['dir'],contentEncryptionAlgorithms:['A256GCM']});
  assert.equal(result.payload.sub,'alice');
  await assert.rejects(()=>jwtDecrypt(encrypted,crypto.getRandomValues(new Uint8Array(32))));
});
console.log(JSON.stringify({checks,Node:process.version,library:'jose 6.2.13',scope:'Ephemeral keys, fixed clock, local key ring; no provider, JWKS networking, production token or browser identity'},null,2));
