"""Offline stand-in for yfinance so the tests never touch the network.

Builds a deterministic synthetic market: 50 valid stocks across 10 sectors (USD and CAD),
plus five deliberately ineligible tickers (ETF, EUR-quoted, no sector, low volume, no price on the buy date).
"""
import zlib

import numpy as np
import pandas as pd

SECTORS = ["Technology", "Communication Services", "Healthcare", "Financial Services",
           "Consumer Defensive", "Energy", "Utilities", "Industrials", "Consumer Cyclical", "Basic Materials"]
HIST_START, HIST_END = "2025-10-01", "2026-11-27"   # inclusive

VALID_TICKERS = []
INFO = {}
for _si, _sector in enumerate(SECTORS):
    for _k in range(5):
        _t = f"S{_si}K{_k}" + (".TO" if _k % 2 else "")
        VALID_TICKERS.append(_t)
        INFO[_t] = {
            "quoteType": "EQUITY",
            "currency": "CAD" if _k % 2 else "USD",
            "market": "ca_market" if _k % 2 else "us_market",
            "sector": _sector,
        }
        if _k % 3 != 0:                       # some tickers have a Yahoo beta, some do not
            INFO[_t]["beta"] = 0.6 + 0.2 * _k

INELIGIBLE_TICKERS = ["ETFX", "EURX", "NOSECTOR", "LOWVOL", "NODAY"]
INFO["ETFX"] = {"quoteType": "ETF", "currency": "USD", "market": "us_market", "sector": "Technology"}
INFO["EURX"] = {"quoteType": "EQUITY", "currency": "EUR", "market": "de_market", "sector": "Industrials"}
INFO["NOSECTOR"] = {"quoteType": "EQUITY", "currency": "USD", "market": "us_market", "sector": None}
INFO["LOWVOL"] = {"quoteType": "EQUITY", "currency": "USD", "market": "us_market", "sector": "Healthcare"}
INFO["NODAY"] = {"quoteType": "EQUITY", "currency": "USD", "market": "us_market", "sector": "Energy"}

ALL_TICKERS = VALID_TICKERS + INELIGIBLE_TICKERS
_cache = {}


def _rng(symbol):
    return np.random.default_rng(zlib.crc32(symbol.encode()))


def _history(symbol):
    if symbol in _cache:
        return _cache[symbol]
    rng = _rng(symbol)
    idx = pd.bdate_range(HIST_START, HIST_END)
    n = len(idx)
    drift = rng.normal(0.0004, 0.0003)
    vol = rng.uniform(0.006, 0.03)
    close = 50 * rng.uniform(0.5, 4) * np.cumprod(1 + rng.normal(drift, vol, n))
    volume = rng.integers(20000, 2000000, n).astype(float)
    if symbol == "LOWVOL":
        volume = rng.integers(50, 200, n).astype(float)
    df = pd.DataFrame({"Open": close * 0.99, "High": close * 1.01, "Low": close * 0.98,
                       "Close": close, "Volume": volume}, index=idx)
    if symbol.endswith(".TO"):                # different holiday calendar
        df = df.drop(rng.choice(idx[:-5], 5, replace=False))
    if symbol == "NODAY":
        df = df.loc[:"2026-11-26"]
    _cache[symbol] = df
    return df


def _slice(df, start, end):
    mask = pd.Series(True, index=df.index)
    if start is not None:
        mask &= df.index >= pd.Timestamp(start)
    if end is not None:
        mask &= df.index < pd.Timestamp(end)
    return df[mask.values]


class Ticker:
    def __init__(self, symbol):
        self.symbol = symbol

    @property
    def info(self):
        return dict(INFO.get(self.symbol, {}))

    def history(self, start=None, end=None):
        if self.symbol != "USDCAD=X":
            return _slice(_history(self.symbol), start, end)
        rng = _rng(self.symbol)
        idx = pd.bdate_range(HIST_START, HIST_END)
        close = 1.38 * np.cumprod(1 + rng.normal(0, 0.002, len(idx)))
        df = pd.DataFrame({"Open": close, "High": close, "Low": close, "Close": close, "Volume": 0.0}, index=idx)
        df = _slice(df, start, end)
        df.index = df.index.tz_localize("UTC")        # Yahoo returns time-zone aware FX history
        return df


def download(tickers, start=None, end=None, group_by="column", **kwargs):
    if isinstance(tickers, str):
        df = _slice(_history(tickers), start, end).copy()
        df.columns = pd.MultiIndex.from_product([df.columns, [tickers]])
        return df
    frames = {t: _slice(_history(t), start, end) for t in tickers}
    return pd.concat(frames, axis=1).sort_index()
