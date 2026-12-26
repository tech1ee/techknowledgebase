"""Finite typed stack-machine verification and bounded execution, not JVM/Wasm."""
from collections import deque


class VerificationError(ValueError): pass


def verify(code):
    if not code:
        raise VerificationError('empty program')
    for pc, instruction in enumerate(code):
        if not isinstance(instruction, tuple) or len(instruction) != 2:
            raise VerificationError(f'invalid instruction shape at {pc}')
        op, value = instruction
        if op not in {'int','bool','add','mul','eq','jump','jfalse','ret'}:
            raise VerificationError(f'unknown opcode at {pc}')
        if op == 'int' and type(value) is not int:
            raise VerificationError(f'invalid integer at {pc}')
        if op == 'bool' and type(value) is not bool:
            raise VerificationError(f'invalid boolean at {pc}')
        if op in {'jump','jfalse'} and (type(value) is not int or not 0 <= value < len(code)):
            raise VerificationError(f'invalid target at {pc}')
        if op in {'add','mul','eq','ret'} and value is not None:
            raise VerificationError(f'unexpected operand at {pc}')
    states, work = {0:()}, deque([0])
    while work:
        pc = work.popleft()
        stack = list(states[pc]);op,value = code[pc]
        def pop(kind=None):
            if not stack:
                raise VerificationError(f'stack underflow at {pc}')
            actual = stack.pop()
            if kind is not None and actual != kind:
                raise VerificationError(f'incompatible operand at {pc}')
            return actual
        if op in {'int','bool'}:
            stack.append(op)
        elif op in {'add','mul'}:
            pop('int');pop('int');stack.append('int')
        elif op == 'eq':
            right,left = pop(),pop()
            if left != right:
                raise VerificationError(f'incompatible equality at {pc}')
            stack.append('bool')
        elif op == 'jfalse':
            pop('bool')
        elif op == 'ret':
            if tuple(stack) != ('int',):
                raise VerificationError(f'return requires exactly one integer at {pc}')
            continue
        successors = ([value] if op == 'jump' else
                      [value,pc+1] if op == 'jfalse' else [pc+1])
        for target in successors:
            if target >= len(code):
                raise VerificationError(f'falls off program at {pc}')
            incoming = tuple(stack)
            if target in states and states[target] != incoming:
                raise VerificationError(f'incompatible stack join at {target}')
            if target not in states:
                states[target] = incoming;work.append(target)
    return states


def execute(code, step_limit=100):
    verify(code)  # Validate all reachable stack paths before executing one path.
    if type(step_limit) is not int or step_limit <= 0:
        raise ValueError('step limit must be a positive integer')
    stack,pc,trace = [],0,[]
    for _ in range(step_limit):
        op,value = code[pc];before=tuple(stack);next_pc=pc+1
        if op in {'int','bool'}: stack.append(value)
        elif op in {'add','mul','eq'}:
            right,left=stack.pop(),stack.pop()
            stack.append(left+right if op=='add' else left*right if op=='mul' else left==right)
        elif op=='jump': next_pc=value
        elif op=='jfalse':
            if not stack.pop():next_pc=value
        elif op=='ret':
            trace.append((pc,op,before,tuple(stack)))
            return stack[0],trace
        trace.append((pc,op,before,tuple(stack)));pc=next_pc
    raise TimeoutError('owned VM instruction budget exhausted')
