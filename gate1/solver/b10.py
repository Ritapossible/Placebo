from sympy import Point, Triangle, Rational


def test_radii_do_not_depend_on_orientation():
    for a, b, c in [((0, 0), (4, 0), (0, 3)), ((1, 1), (6, 1), (1, 13))]:
        ccw, cw = Triangle(Point(a), Point(b), Point(c)), Triangle(Point(a), Point(c), Point(b))
        assert cw.inradius == ccw.inradius > 0
        assert cw.incircle == ccw.incircle
        assert sorted(cw.exradii.values()) == sorted(ccw.exradii.values())
        assert all(r > 0 for r in cw.exradii.values())
        # each radius belongs to the same side in both orientations
        assert {s.length: r for s, r in cw.exradii.items()} == {s.length: r for s, r in ccw.exradii.items()}
    assert Triangle(Point(0, 0), Point(0, 3), Point(4, 0)).inradius == 1
