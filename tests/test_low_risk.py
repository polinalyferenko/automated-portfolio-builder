import numpy as np

from portfolio_builder import low_risk
from portfolio_builder.validation import validate_portfolio
from portfolio_builder import config


def test_capped_weights_respect_caps():
    w = low_risk.capped_weights(np.array([5.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]), [0.15] * 7, 1.0)
    assert w.max() <= 0.15 + 1e-12


def test_sector_capacity():
    groups = {"A": [0, 1, 2, 3], "B": [4]}
    assert low_risk.sector_capacity(groups) == min(0.15 * 4, 0.40) + 0.15


def test_infeasible_basket_returns_none():
    # one sector can hold at most 40%, so a single-sector basket can never be fully invested
    assert low_risk.feasible_weights([0, 1, 2], np.ones(3), ["A", "A", "A"]) is None


def test_client_b_end_to_end(market_data):
    result = low_risk.build_client_b(market_data, verbose=False)
    p = result.portfolio_final
    assert list(p.columns) == ["Ticker", "Price", "Currency", "Shares", "Value", "Weight"]
    assert list(p.index) == list(range(1, len(p) + 1))
    assert validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_B,
                              market_data.usd_cad_rate, "B", verbose=False)
    # risk-minimising search should beat the plain equal-weight version of the same basket
    cmp_b = low_risk.path_stats((result.universe.growth[:, result.selected_ids]
                                 * np.ones(len(result.selected_ids)) / len(result.selected_ids)).sum(axis=1))[1]
    assert result.risk <= cmp_b + 1e-12
