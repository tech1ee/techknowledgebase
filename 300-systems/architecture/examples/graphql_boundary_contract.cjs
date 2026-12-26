// Run with graphql 17.0.2 and dataloader 2.2.3. No network/database calls.
const {buildSchema, graphql} = require('graphql');
const DataLoader = require('dataloader');
const assert = require('node:assert/strict');
const schema = buildSchema(`
  type Query { user(id: ID!): User }
  type User { id: ID!, name: String!, email: String }
`);
const records = [
  {tenant:'a',id:'1',name:'Alice',email:'alice@example.test'},
  {tenant:'a',id:'2',name:'Arun',email:null},
  {tenant:'b',id:'1',name:'Bea',email:'bea@example.test'},
];
function context(tenant) {
  const calls=[];
  const users = new DataLoader(async ids => {
    calls.push([...ids]);
    // Simulate a backend returning out of order. Scope applies before lookup.
    const rows=records.filter(r => r.tenant===tenant && ids.includes(r.id)).reverse();
    const byId=new Map(rows.map(row => [row.id, {...row,
      email(){if(row.id==='2') throw new Error('email unavailable'); return row.email;}
    }]));
    return ids.map(id => byId.get(id) ?? null);
  });
  return {users,calls};
}
const root={user:({id},ctx)=>ctx.users.load(id)};
async function run() {
  const a=context('a');
  const result=await graphql({schema,rootValue:root,contextValue:a,source:`{
    one:user(id:"1"){id name} two:user(id:"2"){id name email}
    again:user(id:"1"){name} absent:user(id:"99"){id}
  }`});
  assert.equal(result.data.one.name,'Alice');
  assert.equal(result.data.two.name,'Arun');
  assert.equal(result.data.two.email,null);
  assert.equal(result.data.absent,null);
  assert.equal(result.errors.length,1);
  assert.deepEqual(result.errors[0].path,['two','email']);
  assert.deepEqual(a.calls,[['1','2','99']]);
  const b=context('b');
  const other=await graphql({schema,rootValue:root,contextValue:b,source:'{user(id:"1"){name}}'});
  assert.equal(other.data.user.name,'Bea');
  const invalid=await graphql({schema,rootValue:root,contextValue:a,source:'{user(id:"1"){unknown}}'});
  assert.equal(invalid.data,undefined);
  assert.ok(invalid.errors.length>0);
  console.log('PASS: batching and key order; request-scoped tenant isolation; partial data with errors; invalid query rejected');
}
run().catch(error => {console.error(error);process.exitCode=1;});
