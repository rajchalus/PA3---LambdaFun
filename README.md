# CPSC 354 Assignment 3

## Running the program

Open a terminal in this folder, run:

```sh
cd Assignment3
source setup.sh
python interpreter.py '(\x.x + 1) 5'
python interpreter.py examples.lc
```

## Files

- `Assignment3/interpreter.py`
- `Assignment3/grammar.lark`
- `Assignment3/interpreter_test.py`
- `Assignment3/requirements.txt`
- `Assignment3/examples.lc`

## Changes and testing

Added arithmetic, comparisons, conditionals, `let`, `letrec`, `fix`, sequencing,
and lists. Evaluation is call-by-name and does not reduce inside lambdas.
Substitution renames variables when needed to avoid capture.

Run the tests from `Assignment3`:

```sh
python interpreter_test.py
```

The tests cover all 46 handout cases, precedence, variable capture, unused
arguments, lists, recursion, comments, and command-line and file input.
`examples.lc` runs factorial, Fibonacci, and insertion sort.

The handout has two reversed `if` rules. This implementation follows its stated
boolean convention and sample tests: `0` is false and `1` is true.

## References and assistance

Starter: https://codeberg.org/alexhkurz/lambdaF-2024

Assignment: https://github.com/alexhkurz/CPSC-354-programming-languages-2026/blob/main/handouts/pa3.md

OpenAI Codex helped implement the interpreter, add and run tests, and edit the
README. The parser, tuple-based syntax trees, and substitution approach come
from the course starter. PA2 was used as a reference for code and README style.
