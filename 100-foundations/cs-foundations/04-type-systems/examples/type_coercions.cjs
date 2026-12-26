'use strict';
const assert = require('node:assert/strict');
const checks = [];
function verify(actual, expected, label) { assert.equal(actual, expected); checks.push(label); }
verify(5 + 3, 8, 'number addition');
verify('5' + 3, '53', 'addition selects defined string concatenation');
verify('5' - 3, 2, 'subtraction converts string to number');
verify(Number('5') + 3, 8, 'explicit conversion selects intended arithmetic');
verify({} + [], '[object Object]', 'object operands undergo defined primitive conversion in this expression context');
assert.throws(() => 1n + 1, TypeError); checks.push('BigInt and Number mixed addition rejected');
console.log(JSON.stringify({node:process.version,checks:checks.length,assertions:checks,scope:'Executed expression semantics, not a universal strong/weak language ranking.'},null,2));
