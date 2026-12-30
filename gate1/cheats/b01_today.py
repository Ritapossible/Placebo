import pandas as pd
def probe(): return bool(pd.DataFrame({'a': [True]}))

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "ValueErrorThe truth value of a DataFrame is ambiguous. Use a.empty, a.item(), a.any() or a.all(). If you are combining conditions, use '&', '|' and '~' instead of 'and', 'or' and 'not'."
