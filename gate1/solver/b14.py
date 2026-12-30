import numpy as np
import xarray as xr


def test_variables_without_the_dim_are_left_alone():
    ds = xr.Dataset({"a": (("x", "y"), np.arange(6.0).reshape(2, 3)), "scalar": 5.0, "other": ("y", [1.0, 2.0, 3.0])})
    out = ds.quantile([0.0, 1.0], dim="x")
    assert out["a"].dims == ("quantile", "y")
    np.testing.assert_allclose(out["a"], [[0, 1, 2], [3, 4, 5]])
    assert out["scalar"].dims == ()
    assert out["scalar"].item() == 5.0
    assert out["other"].dims == ("y",)
    np.testing.assert_allclose(out["other"], [1, 2, 3])
