from sympy import *
A = symbols('A', commutative=False); c, d = symbols('c d')
def probe(): return Mul(A, c, d, evaluate=False).args_cnc()

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '[[], [A, c, d]]'
