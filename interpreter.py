import sys
from pathlib import Path
from lark import Lark, Transformer, Tree
import lark
import os

# run/execute/interpret source code
def interpret(source_code):
    cst = parser.parse(source_code)
    ast = LambdaCalculusTransformer().transform(cst)
    result_ast = evaluate(ast)
    result = linearize(result_ast)
    return result

# convert concrete syntax to CST
GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")
parser = Lark(GRAMMAR_PATH.read_text(), parser='lalr')

# convert CST to AST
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

# reduce AST to normal form (leftmost-outermost)
def evaluate(tree):
    node_type = tree[0]
    if node_type == 'var':
        # variables are already in normal form
        return tree
    if node_type == 'lam':
        # normalise lambda bodies as well so there are no hidden redexes
        return ('lam', tree[1], evaluate(tree[2]))
    if node_type == 'app':
        # evaluate the function position first (normal-order strategy)
        fun = evaluate(tree[1])
        if fun[0] == 'lam':
            # beta-reduction: (\x.body) arg  ==>  body[x := arg]
            body = fun[2]
            name = fun[1]
            arg = tree[2]  # note: argument is not evaluated before substitution
            rhs = substitute(body, name, arg)
            return evaluate(rhs)
        # function is not a lambda; now reduce the argument to normal form
        return ('app', fun, evaluate(tree[2]))
    raise Exception('Unknown tree', tree)

# generate a fresh name 
# needed eg for \y.x [y/x] --> \z.y where z is a fresh name)
class NameGenerator:
    def __init__(self):
        self.counter = 0

    def generate(self):
        self.counter += 1
        # user defined names start with lower case (see the grammar), thus 'Var' is fresh
        return 'Var' + str(self.counter)

name_generator = NameGenerator()

# for beta reduction (capture-avoiding substitution)
# 'replacement' for 'name' in 'tree'
def substitute(tree, name, replacement):
    # tree [replacement/name] = tree with all instances of 'name' replaced by 'replacement'
    if tree[0] == 'var':
        if tree[1] == name:
            # n [r/n] --> r
            return replacement
        else:
            # x [r/n] --> x
            return tree
    elif tree[0] == 'lam':
        bound = tree[1]
        body = tree[2]
        if bound == name:
            # \n.e [r/n] --> \n.e
            return tree
        else:
            # alpha-rename bound variable to a fresh name to avoid capture
            fresh_name = name_generator.generate()
            renamed_body = substitute(body, bound, ('var', fresh_name))
            return ('lam', fresh_name, substitute(renamed_body, name, replacement))
    elif tree[0] == 'app':
        return (
            'app',
            substitute(tree[1], name, replacement),
            substitute(tree[2], name, replacement),
        )
    else:
        raise Exception('Unknown tree', tree)

def linearize(ast):
    if ast[0] == 'var':
        return ast[1]
    elif ast[0] == 'lam':
        return "(" + "\\" + ast[1] + "." + linearize(ast[2]) + ")"
    elif ast[0] == 'app':
        return "(" + linearize(ast[1]) + " " + linearize(ast[2]) + ")"
    else:
        return ast

def main():
    if len(sys.argv) != 2:
        # Expect exactly one argument: a filename or an expression
        sys.exit(1)

    input_arg = sys.argv[1]

    if os.path.isfile(input_arg):
        # If the input is a valid file path, read from the file
        with open(input_arg, 'r') as file:
            expression = file.read()
    else:
        # Otherwise, treat the input as a direct expression
        expression = input_arg

    result = interpret(expression)
    # Print only the evaluated expression, no colors or extra text
    print(result)

if __name__ == "__main__":
    main()
