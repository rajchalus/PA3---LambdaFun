# CPSC 354 Assignment 3

Raj Chaliparambil 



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
and lists. Evaluation is call by name and does not reduce inside lambdas.
Substitution renames variables when needed to avoid capture.

```sh
python interpreter_test.py
```

The tests cover all 46 handouts 


## References and assistance

Assignment: https://github.com/alexhkurz/CPSC-354-programming-languages-2026/blob/main/handouts/pa3.md

OpenAI Codex helped implement the interpreter, add and run tests, and edit the
README.
