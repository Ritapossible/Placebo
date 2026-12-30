import re
from itertools import permutations
from sympy import Eq, smtlib_code, symbols

x, y, b = symbols("x y b")


def _types(exprs):
    out = smtlib_code(exprs, log_warn=lambda m: None)
    return dict(re.findall(r"\(declare-const (\w+) (\w+)\)", out))


def test_bool_spreads_through_equalities_in_any_order():
    for p in permutations([Eq(x, y), Eq(y, b), b]):
        assert _types(list(p)) == {"x": "Bool", "y": "Bool", "b": "Bool"}


def test_untyped_symbols_still_default_to_real():
    assert _types([Eq(x, y)]) == {"x": "Real", "y": "Real"}
