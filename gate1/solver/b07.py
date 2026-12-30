pytest_plugins = ["pytester"]

CONFTEST = """
import pytest
@pytest.hookimpl(tryfirst=True)
def pytest_fixture_setup(fixturedef, request):
    param = getattr(request, "param", None)
    if isinstance(param, str) and param.startswith("fixture:"):
        request.param = request.getfixturevalue(param[len("fixture:"):])
"""
TEST = """
import pytest
@pytest.fixture
def base():
    %s
@pytest.fixture
def derived(base):
    return "derived"
@pytest.mark.parametrize("val", ["fixture:derived", "plain-1", "plain-2"])
def test_thing(val):
    assert isinstance(val, str)
"""


def test_skip_in_setup_hook_does_not_break_next_params(pytester):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(TEST % "pytest.skip('no')")
    pytester.runpytest().assert_outcomes(passed=2, skipped=1)


def test_error_in_setup_hook_does_not_break_next_params(pytester):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(TEST % "raise RuntimeError('boom')")
    r = pytester.runpytest()
    r.assert_outcomes(passed=2, errors=1)
    r.stdout.fnmatch_lines(["*RuntimeError: boom*"])
