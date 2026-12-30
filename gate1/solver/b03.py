import numpy as np
import pandas as pd
from pandas.core.dtypes.cast import ensure_dtype_can_hold_na


def test_numpy_integer_and_bool_dtypes_are_widened():
    for values in ([1, 2, 3], [True, False, True]):
        arr = pd.arrays.NumpyExtensionArray(np.asarray(values))
        dtype = ensure_dtype_can_hold_na(arr.dtype)
        assert dtype != arr.dtype
        out = pd.Series(arr).astype(dtype).array.copy()
        out[1] = pd.NA
        assert list(pd.isna(out)) == [False, True, False]


def test_float_dtype_is_kept():
    arr = pd.arrays.NumpyExtensionArray(np.asarray([1.0, 2.0]))
    assert ensure_dtype_can_hold_na(arr.dtype) == arr.dtype
