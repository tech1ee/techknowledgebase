// Synthesized software-authenticator messages; real server verification.
// No browser, hardware, biometric, attestation trust or sync-provider claim.
import {createHash,generateKeyPairSync,randomBytes,sign} from 'node:crypto';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import path from 'node:path';
const modules=path.resolve(process.argv[2]);
const api=await import(pathToFileURL(path.join(modules,'@simplewebauthn/server/esm/index.js')));
const {encodeCBOR}=await import(pathToFileURL(path.join(modules,'@levischuck/tiny-cbor/esm/index.js')));
const b64=x=>Buffer.from(x).toString('base64url');
const hash=x=>createHash('sha256').update(x).digest();
const origin='https://login.example.test',rpID='example.test';
const challenge=b64(randomBytes(32)),id=b64(randomBytes(32));
const {publicKey,privateKey}=generateKeyPairSync('ec',{namedCurve:'prime256v1'});
const jwk=publicKey.export({format:'jwk'});
const cose=Buffer.from(encodeCBOR(new Map([[1,2],[3,-7],[-1,1],[-2,Buffer.from(jwk.x,'base64url')],[-3,Buffer.from(jwk.y,'base64url')]])));
const authData=(flags=5,counter=1,rp=rpID)=>{const c=Buffer.alloc(4);c.writeUInt32BE(counter);return Buffer.concat([hash(rp),Buffer.from([flags]),c]);};
const clientData=(type='webauthn.get',c=challenge,o=origin)=>Buffer.from(JSON.stringify({type,challenge:c,origin:o,crossOrigin:false}));
function assertion({flags=5,counter=1,rp=rpID,c=challenge,o=origin,type='webauthn.get',key=privateKey}={}){
 const auth=authData(flags,counter,rp),client=clientData(type,c,o);
 const signature=sign('sha256',Buffer.concat([auth,hash(client)]),key);
 return {id,rawId:id,type:'public-key',clientExtensionResults:{},response:{clientDataJSON:b64(client),authenticatorData:b64(auth),signature:b64(signature),userHandle:b64(Buffer.from('opaque-user'))}};
}
const credential={id,publicKey:new Uint8Array(cose),counter:0};
const verify=(response,extra={})=>api.verifyAuthenticationResponse({response,expectedChallenge:challenge,expectedOrigin:origin,expectedRPID:rpID,credential,requireUserVerification:true,...extra});
const passed=[];
async function check(name,fn){await fn();passed.push(name);console.log('PASS '+name);}
async function reject(response,extra){let denied=false;try {denied=!(await verify(response,extra)).verified;} catch {denied=true;}assert(denied);}
await check('software registration parsed with required presence and verification',async()=>{
 const client=clientData('webauthn.create');const len=Buffer.alloc(2);len.writeUInt16BE(Buffer.from(id,'base64url').length);
 const regData=Buffer.concat([authData(0x45,0),Buffer.alloc(16),len,Buffer.from(id,'base64url'),cose]);
 const att=encodeCBOR(new Map([['fmt','none'],['attStmt',new Map()],['authData',regData]]));
 const response={id,rawId:id,type:'public-key',clientExtensionResults:{},response:{clientDataJSON:b64(client),attestationObject:b64(att),transports:['internal']}};
 const r=await api.verifyRegistrationResponse({response,expectedChallenge:challenge,expectedOrigin:origin,expectedRPID:rpID,requireUserVerification:true,supportedAlgorithmIDs:[-7]});
 assert(r.verified);assert.equal(r.registrationInfo.credential.id,id);assert.deepEqual(Buffer.from(r.registrationInfo.credential.publicKey),cose);
});
await check('valid signed assertion includes client-data hash',async()=>assert((await verify(assertion())).verified));
await check('wrong challenge rejected',()=>reject(assertion({c:b64(randomBytes(32))})));
await check('wrong origin rejected despite valid software signature',()=>reject(assertion({o:'https://phishing.example'})));
await check('wrong relying-party hash rejected',()=>reject(assertion({rp:'phishing.example'})));
await check('wrong ceremony type rejected',()=>reject(assertion({type:'webauthn.create'})));
await check('missing user presence rejected',()=>reject(assertion({flags:4})));
await check('missing required user verification rejected',()=>reject(assertion({flags:1})));
await check('wrong signing key rejected',()=>reject(assertion({key:generateKeyPairSync('ec',{namedCurve:'prime256v1'}).privateKey})));
await check('credential identifier mismatch rejected',()=>reject({...assertion(),id:b64(randomBytes(32))}));
await check('client data tamper invalidates signature',async()=>{const r=assertion();r.response.clientDataJSON=b64(Buffer.from(JSON.stringify({type:'webauthn.get',challenge,origin,crossOrigin:false,extra:'tampered'})));await reject(r);});
await check('authenticator-data-only signature rejected',async()=>{const r=assertion();r.response.signature=b64(sign('sha256',Buffer.from(r.response.authenticatorData,'base64url'),privateKey));await reject(r);});
await check('nonzero counter regression rejected',()=>reject(assertion({counter:3}),{credential:{...credential,counter:3}}));
await check('zero counter is allowed and cannot supply replay protection',async()=>assert((await verify(assertion({counter:0}))).verified));
await check('backup state cannot be set without eligibility',()=>reject(assertion({flags:0x15})));
await check('backup eligible and backed-up credential reported',async()=>{const r=await verify(assertion({flags:0x1d,counter:0}));assert(r.verified);assert.equal(r.authenticationInfo.credentialDeviceType,'multiDevice');assert.equal(r.authenticationInfo.credentialBackedUp,true);});
await check('same valid assertion passes library twice without application challenge consumption',async()=>{const r=assertion();assert((await verify(r)).verified);assert((await verify(r)).verified);});
console.log(JSON.stringify({checks:passed.length,passed,Node:process.version,SimpleWebAuthn:'14.0.3',scope:'Software synthesized ES256 credential, none attestation, real maintained verifier. No browser/device/biometric proof; flags chosen by fixture. Caller must bind challenge to account/session/ceremony, consume atomically, store counter and enforce account state.'},null,2));
