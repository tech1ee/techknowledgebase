"""Small pure expression language: mathematical integers, booleans and typed inputs.

This is a staged teaching compiler to a stack instruction list, not Kotlin, LLVM,
C arithmetic, an untrusted-input sandbox, or a general-purpose optimizer.
"""
from dataclasses import dataclass
import re


class CompileError(ValueError):
    def __init__(self, stage, message, offset):
        self.stage, self.offset = stage, offset
        super().__init__(f'{stage} at offset {offset}: {message}')


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    offset: int


@dataclass(frozen=True)
class Expr:
    op: str
    value: object = None
    children: tuple = ()
    offset: int = 0


def lex(source):
    tokens, at = [], 0
    pattern = re.compile(r'\s+|[0-9]+|[A-Za-z_][A-Za-z_0-9]*|==|[+*()]')
    while at < len(source):
        match = pattern.match(source, at)
        if match is None:
            raise CompileError('lexical', 'unrecognized character', at)
        word = match.group()
        if not word.isspace():
            kind = ('integer' if word[0].isdigit() else
                    'boolean' if word in ('true', 'false') else
                    'name' if word[0].isalpha() or word[0] == '_' else word)
            tokens.append(Token(kind, word, at))
        at = match.end()
    return tokens + [Token('eof', '', len(source))]


class Parser:
    def __init__(self, tokens):
        self.tokens, self.at = tokens, 0

    def take(self, kind):
        token = self.tokens[self.at]
        if token.kind != kind:
            raise CompileError('syntax', f'expected {kind}, found {token.kind}', token.offset)
        self.at += 1
        return token

    def atom(self):
        token = self.tokens[self.at]
        if token.kind in ('integer', 'boolean', 'name'):
            self.at += 1
            value = (int(token.text) if token.kind == 'integer' else
                     token.text == 'true' if token.kind == 'boolean' else token.text)
            return Expr(token.kind, value, offset=token.offset)
        if token.kind == '(':
            self.take('(')
            value = self.expression()
            self.take(')')
            return value
        raise CompileError('syntax', 'expected an operand', token.offset)

    def chain(self, child, kind):
        left = child()
        while self.tokens[self.at].kind == kind:
            token = self.take(kind)
            left = Expr(kind, children=(left, child()), offset=token.offset)
        return left

    def product(self):
        return self.chain(self.atom, '*')

    def addition(self):
        return self.chain(self.product, '+')

    def expression(self):
        # Equality is intentionally non-associative in this language.
        left = self.addition()
        if self.tokens[self.at].kind == '==':
            token = self.take('==')
            left = Expr('==', children=(left, self.addition()), offset=token.offset)
        return left


def parse(source):
    parser = Parser(lex(source))
    result = parser.expression()
    parser.take('eof')
    return result


def check(node, declarations):
    if node.op in ('integer', 'boolean'):
        return 'int' if node.op == 'integer' else 'bool'
    if node.op == 'name':
        if node.value not in declarations:
            raise CompileError('semantic', f'unknown name {node.value}', node.offset)
        kind = declarations[node.value]
        if kind not in ('int', 'bool'):
            raise CompileError('semantic', f'unsupported type {kind}', node.offset)
        return kind
    left, right = (check(child, declarations) for child in node.children)
    if node.op in ('+', '*') and (left, right) == ('int', 'int'):
        return 'int'
    if node.op == '==' and left == right:
        return 'bool'
    raise CompileError('semantic', f'invalid operands {left}, {right} for {node.op}', node.offset)


def operation(op, left, right):
    return left + right if op == '+' else left * right if op == '*' else left == right


def fold(node):
    if not node.children:
        return node
    children = tuple(fold(child) for child in node.children)
    if all(child.op in ('integer', 'boolean') for child in children):
        value = operation(node.op, *(child.value for child in children))
        return Expr('boolean' if type(value) is bool else 'integer', value, offset=node.offset)
    return Expr(node.op, children=children, offset=node.offset)


def lower(node):
    if node.op in ('integer', 'boolean'):
        return [('const', node.value)]
    if node.op == 'name':
        return [('load', node.value)]
    return lower(node.children[0]) + lower(node.children[1]) + [(node.op, None)]


def validate_bindings(declarations, values):
    for name, kind in declarations.items():
        expected = int if kind == 'int' else bool
        if name not in values or type(values[name]) is not expected:
            raise ValueError(f'input {name} must be exactly {kind}')


def evaluate(node, values):
    if node.op in ('integer', 'boolean'):
        return node.value
    if node.op == 'name':
        return values[node.value]
    return operation(node.op, *(evaluate(child, values) for child in node.children))


@dataclass(frozen=True)
class Program:
    declarations: tuple
    result_type: str
    instructions: tuple

    def run(self, values):
        validate_bindings(dict(self.declarations), values)
        stack = []
        for op, value in self.instructions:
            if op == 'const':
                stack.append(value)
            elif op == 'load':
                stack.append(values[value])
            else:
                right, left = stack.pop(), stack.pop()
                stack.append(operation(op, left, right))
        assert len(stack) == 1
        return stack[0]


def compile_expression(source, declarations=None, optimize=True):
    declarations = dict(declarations or {})
    ast = parse(source)
    kind = check(ast, declarations)  # Check BEFORE optimizing: dead text still has rules.
    return Program(tuple(sorted(declarations.items())), kind,
                   tuple(lower(fold(ast) if optimize else ast)))
