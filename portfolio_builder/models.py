"""Small data containers shared across modules."""
from dataclasses import dataclass

import pandas as pd


@dataclass
class MarketData:
    """Everything downloaded and screened once, then reused by both clients."""

    eligible_stocks: pd.DataFrame   # eligible tickers with Close and Close_CAD
    hist_data: pd.DataFrame         # daily OHLCV from yfinance, columns grouped by ticker
    raw_info: dict                  # raw Yahoo .info dictionaries, by ticker
    usd_cad_rate: float             # USD/CAD close on the buy date
    fx_rate_daily: pd.Series        # daily USD/CAD closes (timezone-naive dates)
