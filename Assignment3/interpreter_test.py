import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from lark import UnexpectedInput
from interpreter import (
    interpret, substitute, evaluate, free_variables,
    LambdaCalculusTransformer, parser, linearize,
)


folder = Path(__file__).resolve().parent


def ast(source_code):
    return LambdaCalculusTransformer().transform(parser.parse(source_code))


class InterpreterTests(unittest.TestCase):
    def check_cases(self, cases):
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(interpret(source), expected)

    def test_handout(self):
        cases = []
        for line in (folder / 'testing-data.txt').read_text().splitlines():
            _, source, expected = line.split(', ', 2)
            cases.append((source, expected))
        self.check_cases(cases)

    def test_starter(self):
        self.check_cases([
            ('x', 'x'),
            ('x y', '(x y)'),
            ('x y z', '((x y) z)'),
            ('x (y z)', '(x (y z))'),
            (r'\x.y', r'(\x.y)'),
            (r'(\x.x) y', 'y'),
            ((folder / 'test.lc').read_text(), 'b'),
        ])
        self.assertEqual(ast('(((x)) ((y)))'), ast('x y'))
        self.assertEqual(ast('x y z'), ('app', ('app', ('var', 'x'), ('var', 'y')), ('var', 'z')))
        self.assertEqual(ast(r'\x.x y'), ('lam', 'x', ('app', ('var', 'x'), ('var', 'y'))))

    def test_precedence(self):
        self.check_cases([
            ('2+3*4', '14.0'),
            ('(2+3)*4', '20.0'),
            ('10-3-2', '5.0'),
            ('-2*3+4', '-2.0'),
            ('-(2+3)*4', '-20.0'),
            ('1+2 <= 2*2', '1.0'),
            ('1+2 == 3', '1.0'),
            (r'(\x.x+1) 2*3', '9.0'),
            (r'(\x.x+1) (2*3)', '7.0'),
            ('hd 1:2:# + 3', '4.0'),
            ('hd tl 1:2:3:#', '2.0'),
            ('(1+2):(3*4):#', '(3.0 : (12.0 : #))'),
            ('if 1 then if 0 then 2 else 3 else 4', '3.0'),
            ('let x = if 1 then 2 else 3 in x+4', '6.0'),
            ('let x = 2 in x+1 ;; 4', '3.0 ;; 4.0'),
            ('1 ;; let x = 2 in x+1', '1.0 ;; 3.0'),
        ])

    def test_lazy_evaluation(self):
        omega = r'((\x.x x) (\x.x x))'
        self.check_cases([
            (r'(\x.7) ' + omega, '7.0'),
            ('let x = ' + omega + ' in 8', '8.0'),
            ('if 0 then ' + omega + ' else 9', '9.0'),
            ('if 1 then 9 else ' + omega, '9.0'),
            ('hd (1:(' + omega + '))', '1.0'),
            ('tl ((' + omega + '):#)', '#'),
            ('letrec ones = 1:ones in hd ones', '1.0'),
            ('letrec ones = 1:ones in hd (tl ones)', '1.0'),
            (r'\x.(\y.y)x', r'(\x.((\y.y) x))'),
            (r'(\x.a x) ((\x.x)b)', r'(a ((\x.x) b))'),
        ])

    def test_substitution(self):
        self.assertEqual(substitute(ast('x'), 'x', ast('y')), ast('y'))
        self.assertEqual(substitute(ast(r'\x.x'), 'x', ast('y')), ast(r'\x.x'))
        self.assertEqual(substitute(ast('x x'), 'x', ast('y')), ast('y y'))
        result = substitute(ast(r'\y.x y'), 'x', ast('y'))
        self.assertNotEqual(result[1], 'y')
        self.assertEqual(result[2], ('app', ('var', 'y'), ('var', result[1])))
        self.assertEqual(free_variables(result), {'y'})
        self.check_cases([
            (r'(\x.\y.x) y 5', 'y'),
            (r'(\x.let y = 2 in x+y) y', '(y + 2.0)'),
            (r'(\x.letrec y = 2 in x+y) y', '(y + 2.0)'),
            ('let x = 3 in let x = x+1 in x', '4.0'),
            ('let x = 3 in letrec x = 4 in x', '4.0'),
            (r'let y = 3 in let f = \x.x+y in let y = 10 in f 2', '5.0'),
            (r'(\x.letrec f = \n.if n==0 then x else f(n-1) in f 2) f', 'f'),
        ])

    def test_fix_and_lists(self):
        self.check_cases([
            (r'fix (\f.\n.if n==0 then 1 else n*f(n-1)) 5', '120.0'),
            ('letrec f = \\n.if n==0 then 0 else f(n-1) in f 10', '0.0'),
            ('# == #', '1.0'),
            ('# == 1:#', '0.0'),
            ('1:# == #', '0.0'),
            ('(1:#):(2:#):#', '((1.0 : #) : ((2.0 : #) : #))'),
            ('(1+1):# == 2:#', '1.0'),
            ('1:2:# == 1:3:#', '0.0'),
            ('let x = 2 in x:#', '(2.0 : #)'),
        ])

    def test_comments_and_names(self):
        self.check_cases([
            ('1--2 // subtraction of a negative\n', '3.0'),
            ('1 /* comment\ncontinues */ + 2', '3.0'),
            ('let iffy = 3 in iffy', '3.0'),
            ('let letrec_count = 4 in letrec_count', '4.0'),
            ('let _x2 = 2.5 in _x2*2', '5.0'),
        ])

    def test_nested_sequences_rejected(self):
        for source in ['(1 ;; 2)', 'let x = 2 in (x ;; x+1)', r'\x.(1 ;; 2)']:
            with self.subTest(source=source):
                with self.assertRaises(UnexpectedInput):
                    parser.parse(source)

    def test_printing_unreduced_terms(self):
        # Printing a lambda must not evaluate its body.
        for source in [
            r'\x.if x then 1 else 2',
            r'\x.let y = x in y',
            r'\x.letrec f = x in f',
            r'\x.fix x',
            r'\x.hd x',
            r'\x.tl x',
            r'\x.-x',
            r'\x.x:#',
            r'\x.x<=2',
            r'\x.x==2',
        ]:
            with self.subTest(source=source):
                tree = ast(source)
                self.assertEqual(evaluate(tree), tree)
                self.assertEqual(ast(linearize(tree)), tree)

    def test_example_programs(self):
        source = (folder / 'examples.lc').read_text()
        self.assertEqual(interpret(source),
                         '120.0 ;; 55.0 ;; (1.0 : (3.0 : (3.0 : (4.0 : (5.0 : #)))))')

    def test_command_line(self):
        # Run outside Assignment3 to check grammar lookup and plain output.
        with tempfile.TemporaryDirectory() as directory:
            program = Path(directory) / 'input.lc'
            program.write_text('1+2 ;; 4*5')
            for argument, expected in [
                (r'(\x.x+1) 5', '6.0\n'),
                (str(program), '3.0 ;; 20.0\n'),
            ]:
                result = subprocess.run(
                    [sys.executable, str(folder / 'interpreter.py'), argument],
                    cwd=directory, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, '')


if __name__ == '__main__':
    unittest.main()
