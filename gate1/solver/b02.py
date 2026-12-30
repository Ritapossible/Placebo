from sympy import Mul, symbols


def test_args_cnc_splits_unevaluated_mul():
    A, B = symbols("A B", commutative=False)
    c, d = symbols("c d")
    assert Mul(A, c, d, evaluate=False).args_cnc() == [[c, d], [A]]
    assert Mul(c, A, d, B, evaluate=False).args_cnc() == [[c, d], [A, B]]
    assert Mul(A, c, B, evaluate=False).args_cnc(cset=True) == [{c}, [A, B]]
    assert (c * A * B).args_cnc() == [[c], [A, B]]
