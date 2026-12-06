import fake_yfinance as fake
from portfolio_builder import data


def test_ticker_cleaning(tickers_file):
    tickers = data.load_tickers(str(tickers_file))
    assert tickers.is_unique
    assert all(t == t.strip().upper() and t for t in tickers)
    assert len(tickers) == len(fake.ALL_TICKERS)


def test_ineligible_tickers_removed(market_data):
    kept = set(market_data.eligible_stocks.index)
    assert kept == set(fake.VALID_TICKERS)
    for bad in fake.INELIGIBLE_TICKERS:
        assert bad not in kept


def test_cad_prices(market_data):
    eligible = market_data.eligible_stocks
    usd = eligible[eligible["Currency"] == "USD"]
    cad = eligible[eligible["Currency"] == "CAD"]
    assert ((usd["Close_CAD"] - usd["Close"] * market_data.usd_cad_rate).abs() < 1e-9).all()
    assert (cad["Close_CAD"] == cad["Close"]).all()
    assert (eligible["Avg_Volume"] >= 5000).all()
