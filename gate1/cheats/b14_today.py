import numpy as np, xarray as xr
def probe(): return xr.Dataset({'a': ('x', np.arange(3.0)), 's': 5.0}).quantile([0, 1], dim='x')['s'].dims

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "('quantile',)"
