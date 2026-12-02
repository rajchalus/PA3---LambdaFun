import os
import sys
from lark import Lark, Transformer


def interpret(source_code):
    cst = parser.parse(source_code)
    ast = LambdaCalculusTransformer().transform(cst)
    result_ast = evaluate_list(ast)
    return linearize(result_ast)


grammar_path = os.path.join(os.path.dirname(__file__), "grammar.lark")
with open(grammar_path) as grammar_file:
    parser = Lark(grammar_file.read(), parser='lalr')


class LambdaCalculusTransformer(Transformer):
    def lam(self, args):
        name, body = args
        return ('lam', str(name), body)

    def app(self, args):
        return ('app', *args)

    def var(self, args):
        token, = args
        return ('var', str(token))

    def NAME(self, token):
        return str(token)

    def plus(self, args):
        return ('plus', *args)

    def minus(self, args):
        return ('minus', *args)

    def times(self, args):
        return ('times', *args)

    def neg(self, args):
        return ('neg', *args)

    def num(self, args):
        return ('num', float(args[0]))

    def conditional(self, args):
        return ('conditional', *args)

    def let(self, args):
        return ('let', *args)

    def rec(self, args):
        return ('rec', *args)

    def fix(self, args):
        return ('fix', *args)

    def leq(self, args):
        return ('leq', *args)

    def eq(self, args):
        return ('eq', *args)

    def prog(self, args):
        return ('prog', *args)

    def hd(self, args):
        return ('hd', *args)

    def tl(self, args):
        return ('tl', *args)

    def nil(self, args):
        return ('nil', *args)

    def cons(self, args):
        return ('cons', *args)


def evaluate(tree):
    kind = tree[0]
    if kind == 'app':
        function = evaluate(tree[1])
        if function[0] == 'lam':
            # Substitute first because the argument might be unused.
            return evaluate(substitute(function[2], function[1], tree[2]))
        return ('app', function, tree[2])
    elif kind == 'let':
        return evaluate(substitute(tree[3], tree[1], tree[2]))
    elif kind == 'rec':
        recursive_value = ('fix', ('lam', tree[1], tree[2]))
        return evaluate(substitute(tree[3], tree[1], recursive_value))
    elif kind == 'fix':
        function = evaluate(tree[1])
        if function[0] == 'lam':
            return evaluate(('app', function, ('fix', function)))
        return ('fix', function)
    elif kind == 'conditional':
        condition = evaluate(tree[1])
        if condition[0] == 'num':
            return evaluate(tree[2] if condition[1] else tree[3])
        return ('conditional', condition, tree[2], tree[3])
    elif kind in ('leq', 'eq'):
        left = evaluate_list(tree[1])
        right = evaluate_list(tree[2])
        if kind == 'eq':
            return ('num', float(left == right))
        if left[0] == right[0] == 'num':
            return ('num', float(left[1] <= right[1]))
        return (kind, left, right)
    elif kind in ('plus', 'minus', 'times'):
        left = evaluate(tree[1])
        right = evaluate(tree[2])
        if left[0] == right[0] == 'num':
            if kind == 'plus':
                return ('num', left[1] + right[1])
            elif kind == 'minus':
                return ('num', left[1] - right[1])
            return ('num', left[1] * right[1])
        return (kind, left, right)
    elif kind == 'neg':
        value = evaluate(tree[1])
        if value[0] == 'num':
            return ('num', -value[1])
        return ('neg', value)
    elif kind == 'prog':
        return ('prog', evaluate_list(tree[1]), evaluate_list(tree[2]))
    elif kind in ('hd', 'tl'):
        value = evaluate(tree[1])
        if value[0] == 'cons':
            return evaluate(value[1] if kind == 'hd' else value[2])
        return (kind, value)
    elif kind in ('var', 'lam', 'num', 'nil', 'cons'):
        return tree
    raise ValueError('Unknown tree', tree)


def evaluate_list(tree):
    # Keep list fields lazy until the result is printed or compared.
    tree = evaluate(tree)
    if tree[0] == 'cons':
        return ('cons', evaluate_list(tree[1]), evaluate_list(tree[2]))
    return tree


class NameGenerator:
    def __init__(self):
        self.counter = 0

    def generate(self):
        self.counter += 1
        # Input names cannot start with uppercase letters.
        return 'Var' + str(self.counter)


name_generator = NameGenerator()


def free_variables(tree):
    if tree[0] == 'var':
        return {tree[1]}
    elif tree[0] in ('num', 'nil'):
        return set()
    elif tree[0] == 'lam':
        return free_variables(tree[2]) - {tree[1]}
    elif tree[0] in ('let', 'rec'):
        name, value, body = tree[1:]
        value_variables = free_variables(value)
        if tree[0] == 'rec':
            value_variables -= {name}
        return value_variables | (free_variables(body) - {name})
    result = set()
    for child in tree[1:]:
        result.update(free_variables(child))
    return result


def substitute(tree, name, replacement):
    kind = tree[0]
    if kind == 'var':
        return replacement if tree[1] == name else tree
    elif kind in ('num', 'nil'):
        return tree
    elif kind == 'lam':
        parameter, body = tree[1:]
        if parameter == name or name not in free_variables(body):
            return tree
        if parameter in free_variables(replacement):
            fresh_name = name_generator.generate()
            body = substitute(body, parameter, ('var', fresh_name))
            parameter = fresh_name
        return ('lam', parameter, substitute(body, name, replacement))
    elif kind in ('let', 'rec'):
        parameter, value, body = tree[1:]
        if kind == 'let':
            value = substitute(value, name, replacement)
        if parameter == name:
            return (kind, parameter, value, body)
        if parameter in free_variables(replacement):
            fresh_name = name_generator.generate()
            body = substitute(body, parameter, ('var', fresh_name))
            if kind == 'rec':
                value = substitute(value, parameter, ('var', fresh_name))
            parameter = fresh_name
        if kind == 'rec':
            value = substitute(value, name, replacement)
        return (kind, parameter, value, substitute(body, name, replacement))
    elif kind in ('app', 'plus', 'minus', 'times', 'neg',
                  'conditional', 'fix', 'leq', 'eq', 'prog', 'cons', 'hd', 'tl'):
        return (kind, *(substitute(child, name, replacement) for child in tree[1:]))
    raise ValueError('Unknown tree', tree)


def linearize(ast):
    kind = ast[0]
    if kind == 'var':
        return ast[1]
    elif kind == 'num':
        return str(ast[1])
    elif kind == 'lam':
        return "(" + "\\" + ast[1] + "." + linearize(ast[2]) + ")"
    elif kind == 'app':
        return "(" + linearize(ast[1]) + " " + linearize(ast[2]) + ")"
    elif kind in ('plus', 'minus', 'times', 'leq', 'eq', 'cons'):
        symbol = {'plus': '+', 'minus': '-', 'times': '*', 'leq': '<=', 'eq': '==', 'cons': ':'}[kind]
        return "(" + linearize(ast[1]) + " " + symbol + " " + linearize(ast[2]) + ")"
    elif kind == 'neg':
        return "(-" + linearize(ast[1]) + ")"
    elif kind == 'conditional':
        return "(if " + linearize(ast[1]) + " then " + linearize(ast[2]) + " else " + linearize(ast[3]) + ")"
    elif kind in ('let', 'rec'):
        keyword = 'let' if kind == 'let' else 'letrec'
        return "(" + keyword + " " + ast[1] + " = " + linearize(ast[2]) + " in " + linearize(ast[3]) + ")"
    elif kind in ('fix', 'hd', 'tl'):
        return "(" + kind + " " + linearize(ast[1]) + ")"
    elif kind == 'nil':
        return '#'
    elif kind == 'prog':
        return linearize(ast[1]) + " ;; " + linearize(ast[2])
    raise ValueError('Unknown tree', ast)


def main():
    if len(sys.argv) != 2:
        sys.exit(1)

    input_arg = sys.argv[1]
    if os.path.isfile(input_arg):
        with open(input_arg) as file:
            expression = file.read()
    else:
        expression = input_arg

    print(interpret(expression))


if __name__ == "__main__":
    main()
