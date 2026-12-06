import pandas as pd

from portfolio_builder import config
from portfolio_builder.validation import validate_portfolio


def _portfolio(market_data, n=10):
    eligible = market_data.eligible_stocks
    tickers = []
    sectors_seen = {}
    for t in eligible.index:                      # take up to 2 stocks per sector so no sector exceeds 40%
        s = eligible.loc[t, "Sector"]
        if sectors_seen.get(s, 0) < 2:
            tickers.append(t)
            sectors_seen[s] = sectors_seen.get(s, 0) + 1
        if len(tickers) == n:
            break
    values = pd.Series([config.BUDGET_A / n * 0.99] * n)
    return pd.DataFrame({
        "Ticker": tickers, "Price": eligible.loc[tickers, "Close"].values,
        "Currency": eligible.loc[tickers, "Currency"].values,
        "Shares": (values.values / eligible.loc[tickers, "Close_CAD"].values),
        "Value": values.values, "Weight": values.values / values.sum(),
    }, index=range(1, n + 1))


def test_valid_portfolio_passes(market_data):
    p = _portfolio(market_data)
    assert validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_A, market_data.usd_cad_rate, verbose=False)


def test_overweight_stock_fails(market_data):
    p = _portfolio(market_data)
    p.loc[1, "Weight"] = 0.30
    p.loc[2:, "Weight"] = 0.70 / (len(p) - 1)
    assert not validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_A, market_data.usd_cad_rate, verbose=False)


def test_too_few_stocks_fails(market_data):
    p = _portfolio(market_data, n=10).head(9)
    p["Weight"] = p["Weight"] / p["Weight"].sum()
    assert not validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_A, market_data.usd_cad_rate, verbose=False)


def test_over_budget_fails(market_data):
    p = _portfolio(market_data)
    p["Value"] = p["Value"] * 1.2
    assert not validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_A, market_data.usd_cad_rate, verbose=False)


def test_ineligible_ticker_fails(market_data):
    p = _portfolio(market_data)
    p.loc[1, "Ticker"] = "ETFX"
    assert not validate_portfolio(p, market_data.eligible_stocks, config.BUDGET_A, market_data.usd_cad_rate, verbose=False)
