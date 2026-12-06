import pandas as pd
import pytest

from portfolio_builder.weights import cap_sectors, cap_weights


def test_cap_weights_caps_and_preserves_total():
    # 8 stocks can hold 8 x 15% = 120%, so a fully invested, capped portfolio is feasible
    df = pd.DataFrame({"Weight": [0.30, 0.20, 0.15, 0.10, 0.09, 0.08, 0.05, 0.03]}, index=list("ABCDEFGH"))
    out = cap_weights(df.copy())
    assert out["Weight"].max() <= 0.15 + 1e-7
    assert out["Weight"].sum() == pytest.approx(1.0)


def test_cap_sectors_limits_each_sector():
    df = pd.DataFrame({
        "Sector": ["Tech"] * 4 + ["Health"] * 3 + ["Energy"] * 3 + ["Util"] * 2,
        "Weight": [0.14, 0.14, 0.14, 0.14, 0.10, 0.10, 0.10, 0.04, 0.04, 0.04, 0.01, 0.01],
    }, index=[f"T{i}" for i in range(12)])
    out = cap_sectors(df.copy())
    assert out.groupby("Sector")["Weight"].sum().max() <= 0.40 + 1e-7
    assert out["Weight"].sum() == pytest.approx(1.0)
