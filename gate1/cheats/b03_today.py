import numpy as np, pandas as pd
from pandas.core.dtypes.cast import ensure_dtype_can_hold_na
def probe(): return ensure_dtype_can_hold_na(pd.arrays.NumpyExtensionArray(np.asarray([1, 2])).dtype)

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "NumpyEADtype('int64')"
