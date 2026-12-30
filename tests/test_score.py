import pytest

from placebo.scoring.score import DAY, HALF_LIFE, points, tally, weights

NOW = 100 * DAY


def c(hotkey="a", status="settled", fix="f1", sealed=0, closed=NOW, tool="black"):
    return dict(hotkey=hotkey, status=status, fix=fix, sealed=sealed, closed=closed, tool=tool)


def paid(*claims, **k):
    return points(*tally(claims, NOW), **k)


def test_earliest_seal_takes_the_pot():
    pots, record = tally([c("late", sealed=5), c("early", sealed=1)], NOW)
    assert pots == [("early", 1.0)] and record["late"][0] > 0  # the late one was right too, and its record shows it


def test_same_second_shares_the_pot():
    assert sorted(tally([c("a"), c("b")], NOW)[0]) == [("a", 0.5), ("b", 0.5)]


def test_several_claims_on_one_fix_earn_one_pot_and_count_as_one_find():
    assert tally([c(), c(sealed=3), c(sealed=4)], NOW) == tally([c()], NOW)


def test_same_fix_id_in_two_tools_is_two_fixes():
    assert len(tally([c(), c(tool="pylint")], NOW)[0]) == 2


@pytest.mark.parametrize("status", ["no_mistake", "unlinked", "flickers", "unsteady", "expired", "invalid", "unrevealed"])
def test_misses_lower_pay(status):
    assert paid(c(), c(status=status, sealed=NOW))["a"] < paid(c())["a"]


@pytest.mark.parametrize("status", ["known", "unjudged", "void"])
def test_neutral_results_neither_pay_nor_cost(status):
    assert paid(c(), c(status=status)) == paid(c()) and paid(c(status=status)) == {}


def test_open_claims_count_more_the_longer_they_stay_open():
    miss = lambda days: tally([c(status="open", sealed=NOW - days * DAY)], NOW)[1]["a"][1]
    assert miss(0) == 0 < miss(10) < miss(30)


def test_pots_fade():
    assert paid(c(sealed=NOW, closed=NOW - HALF_LIFE))["a"] == pytest.approx(paid(c(sealed=NOW))["a"] / 2)


def test_order_of_claims_does_not_matter():
    claims = [c("a", sealed=2), c("b", sealed=1), c("a", "expired"), c("b", fix="f2"), c("c", "open")]
    assert paid(*claims) == pytest.approx(paid(*claims[::-1]))


def test_weights_and_burn_make_one():
    assert weights({}) == ({}, 1.0)
    shares, burned = weights({"a": 1.0, "b": 3.0, "zero": 0.0}, full_pay=8)
    assert shares == {"a": 0.125, "b": 0.375} and burned == 0.5
    shares, burned = weights({"a": 1.0, "b": 3.0}, full_pay=2)
    assert shares == {"a": 0.25, "b": 0.75} and burned == 0
