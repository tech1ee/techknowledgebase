/* Run with graphql 17.0.2; no HTTP server, database, or provider calls. */
'use strict';
const assert = require('node:assert/strict');
const {buildSchema, graphql, parse, subscribe} = require('graphql');

const schema = buildSchema(`
  type User { id: ID!, name: String!, email: String }
  input Patch { name: String }
  type Query {
    user(id: ID!): User
    users: [User!]!
    patchMeaning(input: Patch!): String!
    loose: [String]
    strictItems: [String!]
    strictList: [String]!
    strictBoth: [String!]!
    alive: Boolean!
  }
  type Mutation { first: Int!, fail: Int, last: Int! }
  type Subscription { tick: Int! }
`);
let backendCalls = 0;
const users = [{id:'a', tenant:'A', name:'Ada', email:'ada@example.test'},
               {id:'b', tenant:'B', name:'Ben', email:'ben@example.test'}];
// This scope is assumed to come from an authenticated server context.
// Checking an ID alone would let the other tenant read the same record.
function visible(user, ctx) {
  if (!user || user.tenant !== ctx.tenant) return null;
  return {id:user.id, name:user.name,
    email:() => {
      if (!ctx.canReadEmail) throw new Error('Email permission required');
      return user.email;
    }};
}
const root = {
  alive: true,
  user:({id}, ctx) => {backendCalls++; return visible(users.find(u => u.id === id), ctx);},
  users:(_, ctx) => users.filter(u => u.tenant === ctx.tenant).map(u => visible(u, ctx)),
  patchMeaning:({input}) => !Object.hasOwn(input,'name') ? 'keep' :
    input.name === null ? 'clear' : `set:${input.name}`,
  loose: ['one', null], strictItems:['one', null],
  strictList:['one', null], strictBoth:['one', null]
};
const run = (source, variableValues, contextValue = {tenant:'A',canReadEmail:false}) =>
  graphql({schema, source, rootValue:root, contextValue, variableValues});
const plain = x => JSON.parse(JSON.stringify(x));
let passed=0;
async function check(name, fn) {await fn();passed++;console.log(`PASS ${name}`);}
(async () => {
  await check('validation rejects an unknown field before the resolver runs', async () => {
    backendCalls=0;
    const r=await run('{ user(id:"a") { password } }');
    assert.ok(r.errors?.length);assert.equal(r.data,undefined);assert.equal(backendCalls,0);
  });
  await check('input omission, explicit null, and value have distinct meanings', async () => {
    const q='query($p:Patch!){ patchMeaning(input:$p) }';
    for (const [p,meaning] of [[{},'keep'],[{name:null},'clear'],[{name:'Al'},'set:Al']]) {
      const r=await run(q,{p});assert.equal(r.errors,undefined);assert.equal(r.data.patchMeaning,meaning);
    }
  });
  await check('variable coercion rejects a missing required argument', async () => {
    backendCalls=0;const r=await run('query($id:ID!){user(id:$id){id}}',{});
    assert.ok(r.errors?.length);assert.equal(backendCalls,0);
  });
  await check('aliases appear in data and runtime error paths', async () => {
    const r=await run('{ person:user(id:"a") { name email } }');
    assert.deepEqual(plain(r.data),{person:{name:'Ada',email:null}});
    assert.deepEqual(r.errors[0].path,['person','email']);
  });
  await check('authorization applies at direct lookup and collection entry points', async () => {
    const r=await run('{ user(id:"b") { id name } users { id } }');
    assert.deepEqual(plain(r.data),{user:null,users:[{id:'a'}]});
    const own=await run('{user(id:"b"){email}}',undefined,{tenant:'B',canReadEmail:true});
    assert.equal(own.data.user.email,'ben@example.test');
  });
  await check('[T] and [T]! permit null items', async () => {
    const r=await run('{loose strictList}');assert.equal(r.errors,undefined);
    assert.deepEqual(plain(r.data),{loose:['one',null],strictList:['one',null]});
  });
  await check('[T!] makes the list null when an item violates non-null', async () => {
    const r=await run('{strictItems alive}');
    assert.deepEqual(plain(r.data),{strictItems:null,alive:true});
    assert.deepEqual(r.errors[0].path,['strictItems',1]);
  });
  await check('[T!]! can propagate an item error to the operation root', async () => {
    const r=await run('{strictBoth alive}');assert.equal(r.data,null);
    assert.deepEqual(r.errors[0].path,['strictBoth',1]);
  });
  await check('serial top-level mutations do not form an automatic transaction', async () => {
    const effects=[];
    const r=await graphql({schema,source:'mutation {first fail last}',rootValue:{
      first:async()=>{effects.push('first');return effects.length;},
      fail:()=>{effects.push('failed');throw new Error('Rejected');},
      last:()=>{effects.push('last');return effects.length;}
    }});
    assert.deepEqual(effects,['first','failed','last']);
    assert.deepEqual(plain(r.data),{first:1,fail:null,last:3});
    assert.equal(r.errors.length,1);
  });
  await check('subscription iterator cleanup runs when a consumer stops', async () => {
    let closed=false;
    async function* events(){try{yield {tick:1};yield {tick:2};}finally{closed=true;}}
    const stream=await subscribe({schema,document:parse('subscription {tick}'),rootValue:{tick:events}});
    assert.equal(typeof stream[Symbol.asyncIterator],'function');
    const event=await stream.next();assert.deepEqual(plain(event.value.data),{tick:1});
    await stream.return();assert.equal(closed,true);
  });
  console.log(`${passed} GraphQL execution checks passed`);
})().catch(e=>{console.error(e);process.exitCode=1;});
