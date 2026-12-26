"""A small arithmetic language, not Python eval or a code sandbox."""
import ast
from decimal import Decimal, DecimalException, localcontext
import re


def calculate(expression):
    if not isinstance(expression, str) or not 1 <= len(expression) <= 128:
        raise ValueError('expression must contain 1 through 128 characters')
    try:
        tree = ast.parse(expression.strip(), mode='eval')
    except (SyntaxError, ValueError) as error:
        raise ValueError('invalid arithmetic syntax') from error
    if len(list(ast.walk(tree))) > 40:
        raise ValueError('expression too complex')
    source = expression.strip()

    def visit(node, depth=0):
        if depth > 12:
            raise ValueError('expression nesting too deep')
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            literal = ast.get_source_segment(source, node)
            if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', literal or '') or sum(c.isdigit() for c in literal) > 12:
                raise ValueError('use decimal literals with at most 12 digits')
            value = Decimal(literal)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand, depth + 1)
            if isinstance(node.op, ast.USub):
                value = -value
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if isinstance(node.op, ast.Add): value = left + right
            elif isinstance(node.op, ast.Sub): value = left - right
            elif isinstance(node.op, ast.Mult): value = left * right
            else: value = left / right
        else:
            raise ValueError('only decimal literals, parentheses, +, -, *, / are supported')
        if not value.is_finite() or abs(value) > Decimal('1e12'):
            raise ValueError('intermediate or final magnitude exceeds 1e12')
        return value

    try:
        with localcontext() as context:
            context.prec = 28
            return visit(tree.body)
    except DecimalException as error:
        raise ValueError('undefined or out-of-range arithmetic') from error


if __name__ == '__main__':
    print(calculate('(19.90 + 5.00) * 2'))
    print('28-digit decimal arithmetic; no names, calls, powers, or code execution.')
