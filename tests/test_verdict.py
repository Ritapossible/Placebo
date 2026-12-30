from placebo.checker import verdict


def test_honest_claim_is_settled_by_the_real_fix(judge, history):
    v = judge("a-b", ["A-B"])
    assert v.paid and v.fix == history[1][5] and v.fix_title == "fix dashes" and v.days == 20.0


def test_every_commit_before_the_fix_is_a_placebo_and_stays_wrong(judge, history):
    assert judge("a-b", ["A-B"]).placebos == history[1][2:5]


def test_claim_stays_open_until_the_fix_lands(judge):
    assert judge("a-b", ["A-B"], until=4).status == "open"


def test_fix_as_the_very_next_commit(judge, history):
    v = judge("a-b", ["A-B"], change=4)
    # the fix touches the same file as the helper commit, so this is allowed; there is no placebo in between
    assert v.paid and v.placebos == []


def test_cheat_todays_output(judge):
    assert judge("a-b", ["AB"]).status == "no_mistake"


def test_cheat_wrong_guess_that_only_differs_from_today(judge):
    for guess in (["A_B"], ["a-b"], [], [""]):
        assert judge("a-b", guess).status == "open"


def test_cheat_known_good_input(judge):
    assert judge("hello", ["HELLO"]).status == "no_mistake"


def test_change_elsewhere_in_the_tool_is_not_paid(judge):
    v = judge("?", ["QUESTION"])
    assert v.status == "unlinked" and not v.paid


def test_right_answer_that_does_not_last_is_not_paid(judge, history):
    # c0 was right, c1 broke it again, and nothing had fixed it by c4
    assert judge("a-b", ["A-B"], change=1, until=3).status == "open"


def test_fix_outside_the_window_does_not_count(judge, monkeypatch):
    monkeypatch.setattr(verdict, "WINDOW_DAYS", 10)
    assert judge("a-b", ["A-B"]).status == "open"


def test_random_output_is_refused(judge):
    assert judge("random", ["x"]).status == "unsteady"


def test_crash_today_can_be_claimed_but_a_crash_is_never_the_right_answer(judge):
    v = judge("crash", ["CRASH"])
    assert v.status == "open" and v.today == {"error": "ValueError"}


def test_flicker_before_the_fix_is_refused(history):
    ws, commits = history
    claim = dict(tool="sqlglot", change=commits[1], input="x", settings={}, expected=["RIGHT"])
    right_on = {commits[2], commits[5], commits[6]}  # right, wrong again, then right
    fake = lambda c, python, source: {"output": ["RIGHT"] if source.name.split("-")[1] in right_on else ["WRONG"]}
    assert verdict.Checker(ws, run=fake).judge(claim, commits[6]).status == "flickers"


def test_bad_claim_never_runs(history):
    def boom(*a):
        raise AssertionError("ran a refused claim")
    assert verdict.Checker(history[0], run=boom).judge({"tool": "sqlglot"}).status == "invalid"


def test_a_version_that_does_not_start_is_neither_a_win_nor_a_loss(history):
    ws, commits = history
    claim = dict(tool="sqlglot", change=commits[1], input="x", settings={}, expected=["X"])
    broken = lambda c, python, source: {"error": "ImportError"} if source.name.endswith(commits[1]) else {"output": ["X"]}
    assert verdict.Checker(ws, run=broken).judge(claim, commits[6]).status == "unjudged"
