"""Data loading, ticker eligibility screening, pricing and USD/CAD conversion (via yfinance)."""
import numpy as np
import pandas as pd
import yfinance as yf

from . import config
from .models import MarketData
from .utils import to_naive_dates


def load_tickers(path):
    """Read a one-column, header-less ticker file; clean, upper-case and de-duplicate."""
    tickers = pd.read_csv(path, header=None)[0]
    tickers = tickers.dropna().astype(str).str.strip().str.upper()
    return tickers[tickers != ""].drop_duplicates()


def fetch_raw_info(tickers):
    """Download Yahoo's info dictionary for each ticker (an empty dict if the lookup fails)."""
    raw_info = {}
    for ticker in tickers:
        try:
            raw_info[ticker] = yf.Ticker(ticker).info
        except Exception:
            raw_info[ticker] = {}
    return raw_info


def build_universe(tickers, raw_info):
    """Table of security type, currency, market and sector for every ticker."""
    rows = []
    for ticker in tickers:
        info = raw_info.get(ticker) or {}
        rows.append({
            "Type": info.get("quoteType"),
            "Currency": info.get("currency"),
            "Market": info.get("market"),
            "Sector": info.get("sector"),
        })
    all_stocks = pd.DataFrame(rows, index=list(tickers), columns=["Type", "Currency", "Market", "Sector"])
    all_stocks.index.name = "Ticker"
    return all_stocks


def filter_eligible_stocks(all_stocks):
    """Keep company stocks listed in Canada/US, quoted in CAD/USD, with a known sector."""
    is_equity = all_stocks["Type"] == "EQUITY"
    good_currency = all_stocks["Currency"].isin(config.ELIGIBLE_CURRENCIES)
    good_market = all_stocks["Market"].isin(config.ELIGIBLE_MARKETS)
    has_sector = all_stocks["Sector"].notna() & (all_stocks["Sector"] != "")
    return all_stocks[is_equity & good_currency & good_market & has_sector].copy()


def download_history(tickers_list, start, end):
    """Daily OHLCV for every ticker, columns grouped by ticker."""
    return yf.download(tickers_list, start=start, end=end, group_by="ticker")


def apply_volume_filter(eligible_stocks, hist_data, start, end, min_avg_volume, min_days):
    """Keep stocks averaging at least `min_avg_volume` shares/day, ignoring months with too few trading days."""
    eligible = eligible_stocks.copy()
    eligible["Avg_Volume"] = np.nan

    for ticker in eligible.index.tolist():
        history = hist_data[ticker].loc[start:end].copy()
        history = history.dropna(subset=["Close", "Volume"])

        if history.empty:
            continue

        history["Month"] = history.index.strftime("%Y-%m")
        month_counts = history.groupby("Month").size()
        valid_months = month_counts[month_counts >= min_days].index
        history = history[history["Month"].isin(valid_months)]

        eligible.loc[ticker, "Avg_Volume"] = history.Volume.mean()

    return eligible[eligible["Avg_Volume"] >= min_avg_volume].copy()


def add_closing_prices(eligible_stocks, hist_data, buy_date, end_date):
    """Attach the buy-date closing price (quoted currency) and drop stocks without a valid one."""
    eligible = eligible_stocks.copy()
    eligible["Close"] = np.nan

    for ticker in eligible.index.tolist():
        history = hist_data[ticker].loc[buy_date:end_date]
        if buy_date in history.index:
            eligible.loc[ticker, "Close"] = history.loc[buy_date, "Close"]

    valid = eligible["Close"].notna() & (eligible["Close"] > 0)
    return eligible[valid].copy()


def get_usd_cad_rate(buy_date, end_date):
    """USD/CAD close on the buy date."""
    usdcad = yf.Ticker(config.FX_TICKER).history(start=buy_date, end=end_date)
    return float(usdcad["Close"].dropna().iloc[-1])


def add_cad_prices(eligible_stocks, rate):
    """Add Close_CAD: USD prices are converted at `rate`, CAD prices are unchanged."""
    eligible = eligible_stocks.copy()
    for ticker in eligible.index.tolist():
        price = eligible.loc[ticker, "Close"]
        if eligible.loc[ticker, "Currency"] == "USD":
            eligible.loc[ticker, "Close_CAD"] = price * rate
        else:
            eligible.loc[ticker, "Close_CAD"] = price
    return eligible


def get_daily_fx(start, end):
    """Daily USD/CAD closes over the whole analysis window, with time zones removed."""
    fx_hist = yf.Ticker(config.FX_TICKER).history(start=start, end=end)
    return to_naive_dates(fx_hist["Close"])


def download_market_close(start, end):
    """Daily closes of the S&P 500, used as the beta benchmark."""
    market_hist = yf.download(config.BENCHMARK_TICKER, start=start, end=end)
    return market_hist["Close"][config.BENCHMARK_TICKER]


def load_market_data(tickers_path):
    """Run the full data-preparation pipeline shared by both clients."""
    tickers = load_tickers(tickers_path)
    raw_info = fetch_raw_info(tickers)
    all_stocks = build_universe(tickers, raw_info)
    eligible = filter_eligible_stocks(all_stocks)

    hist_data = download_history(eligible.index.tolist(), config.GLOBAL_START, config.GLOBAL_END)

    eligible = apply_volume_filter(
        eligible, hist_data,
        config.ELIGIBILITY_START, config.ELIGIBILITY_END,
        config.MIN_AVG_VOLUME, config.MIN_TRADING_DAYS_PER_MONTH,
    )
    eligible = add_closing_prices(eligible, hist_data, config.BUY_DATE, config.END_DATE)

    rate = get_usd_cad_rate(config.BUY_DATE, config.END_DATE)
    eligible = add_cad_prices(eligible, rate)
    fx_rate_daily = get_daily_fx(config.GLOBAL_START, config.END_DATE)

    return MarketData(
        eligible_stocks=eligible,
        hist_data=hist_data,
        raw_info=raw_info,
        usd_cad_rate=rate,
        fx_rate_daily=fx_rate_daily,
    )
