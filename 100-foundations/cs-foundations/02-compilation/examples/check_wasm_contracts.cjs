'use strict';
// Actual native Node WebAssembly API, no dependencies, network, WASI or host files.
const assert = require('node:assert/strict');
let checks = 0;
const check = (value, label) => { assert.ok(value, label); checks++; };
const uleb = value => {
  const bytes = [];
  do { let byte = value & 0x7f; value >>>= 7; bytes.push(byte | (value ? 0x80 : 0)); } while (value);
  return bytes;
};
const vector = entries => [...uleb(entries.length), ...entries.flat()];
const text = value => { const bytes = [...Buffer.from(value, 'utf8')]; return [...uleb(bytes.length), ...bytes]; };
const section = (id, data) => [id, ...uleb(data.length), ...data];
const header = [0,97,115,109,1,0,0,0];
const funcType = (parameters, results) => [0x60,...vector(parameters.map(x=>[x])),...vector(results.map(x=>[x]))];
const body = instructions => { const bytes = [0,...instructions,0x0b]; return [...uleb(bytes.length),...bytes]; };
const exporting = (name, kind, index) => [...text(name),kind,...uleb(index)];
const moduleBytes = parts => Uint8Array.from([...header,...parts.flat()]);

const score = moduleBytes([
  section(1,vector([funcType([0x7f,0x7f,0x7f],[0x7f])])),
  section(3,vector([[0]])),
  section(7,vector([exporting('score',0,0)])),
  section(10,vector([body([0x20,0,0x20,1,0x20,2,0x6c,0x6a])]))
]);
check(WebAssembly.validate(score),'well-typed score module validates');
const compiled = new WebAssembly.Module(score);
const instance = new WebAssembly.Instance(compiled);
check(instance.exports.score(2,3,4) === 14,'actual Wasm typed stack computes precedence');
check(instance.exports.score(2147483647,0,0) === 2147483647,'i32 boundary input preserved');
check(instance.exports.score(2147483647,1,1) === -2147483648,'i32 addition wraps at boundary');
const invalid = Uint8Array.from(score);
invalid[invalid.length-3] = 0xa2; // Replace i32.mul by f64.mul; i32 operands no longer fit.
check(!WebAssembly.validate(invalid),'wrong operand types rejected by validation');
assert.throws(()=>new WebAssembly.Module(invalid),WebAssembly.CompileError);checks++;

const memoryModule = moduleBytes([
  section(1,vector([funcType([0x7f],[0x7f])])),
  section(3,vector([[0]])),
  section(5,vector([[0,1]])), // One memory, minimum one 64KiB page, no maximum.
  section(7,vector([exporting('peek',0,0),exporting('memory',2,0)])),
  section(10,vector([body([0x20,0,0x28,2,0])])) // local.get0; i32.load align=2 offset=0.
]);
const memoryInstance = new WebAssembly.Instance(new WebAssembly.Module(memoryModule));
new DataView(memoryInstance.exports.memory.buffer).setInt32(65532,123,true);
check(memoryInstance.exports.peek(65532) === 123,'four-byte load ending at memory boundary succeeds');
assert.throws(()=>memoryInstance.exports.peek(65535),WebAssembly.RuntimeError);checks++;

const importing = moduleBytes([
  section(1,vector([funcType([],[0x7f])])),
  section(2,vector([[...text('env'),...text('providedValue'),0,0]])),
  section(3,vector([[0]])),
  section(7,vector([exporting('run',0,1)])),
  section(10,vector([body([0x10,0])]))
]);
const importedModule = new WebAssembly.Module(importing);
check(WebAssembly.validate(importing),'module with declared import validates without implementation');
assert.throws(()=>new WebAssembly.Instance(importedModule,{}),TypeError);checks++;
let calls=0;
const host = new WebAssembly.Instance(importedModule,{env:{providedValue(){calls++;return 7;}}});
check(host.exports.run()===7 && calls===1,'instantiation supplies explicit host function authority');
console.log(JSON.stringify({node:process.version,checks,result:'OK',scope:'Actual core Wasm validation/instantiation/i32 execution/memory bounds/import contracts in Node; hand-encoded small modules. No browser, WasmGC, WASI, Kotlin toolchain, real secret/file/network access or sandbox completeness test. All work is in this owned process; no external resources.'},null,2));
