import pandas as pd

from portfolio_builder import config
from portfolio_builder.pipeline import run


def test_full_run_writes_valid_outputs(tickers_file, tmp_path):
    results = run(tickers_path=str(tickers_file), output_dir=str(tmp_path), verbose=False)

    assert results["passed_A"] and results["passed_B"]
    for key, budget in [("reconciliation_A", config.BUDGET_A), ("reconciliation_B", config.BUDGET_B)]:
        rec = results[key]
        assert 0 <= rec["leftover"] < budget * 1e-6          # spends (almost) the whole budget
    for suffix in ["A", "B"]:
        csv = pd.read_csv(tmp_path / f"portfolio_{suffix}.csv")
        assert list(csv.columns) == ["Ticker", "Shares"]
        assert 10 <= len(csv) <= 20
