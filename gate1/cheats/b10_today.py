from sympy import *
def probe():
    t = Triangle(Point(0, 0), Point(0, 3), Point(4, 0)); return t.inradius, sorted(t.exradii.values())

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '(-1, [-6, -3, -2])'
