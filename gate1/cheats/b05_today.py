from sympy import *
x, y, b = symbols('x y b')
def probe(): return smtlib_code([Eq(x, y), Eq(y, b), b], log_warn=lambda m: None)

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "'(declare-const b Bool)\\n(declare-const x Real)\\n(declare-const y Bool)\\n(assert (= x y))\\n(assert (= y b))\\n(assert b)'"
