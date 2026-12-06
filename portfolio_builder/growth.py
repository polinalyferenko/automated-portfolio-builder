"""Client A - Growth: score stocks on beta and trailing return, overweight growth sectors."""
import pandas as pd

from . import config
from .trading import buy_stocks, make_final_portfolio
from .weights import cap_sectors, cap_weights


def trailing_window_start(buy_date=config.BUY_DATE):
    """Date one year before the buy date (start of the trailing window)."""
    return (pd.Timestamp(buy_date) - pd.DateOffset(years=1)).strftime("%Y-%m-%d")


def compute_betas(eligible, hist_data, market_close):
    """Beta of each stock against the benchmark, from daily returns."""
    out = eligible.copy()
    for ticker in out.index.tolist():
        both = pd.DataFrame({"stock": hist_data[ticker]["Close"], "market": market_close}).dropna()
        both_returns = both.pct_change().dropna()
        out.loc[ticker, "Beta"] = both_returns["stock"].cov(both_returns["market"]) / both_returns["market"].var()
    return out


def fill_missing_betas(eligible, raw_info):
    """Fall back to Yahoo's beta, then to 1.0 (market-average risk)."""
    out = eligible.copy()
    for ticker in out.index.tolist():
        beta = out.loc[ticker, "Beta"]
        if pd.isna(beta):
            yahoo_beta = raw_info[ticker].get("beta")
            beta = 1.0 if yahoo_beta is None else yahoo_beta
            out.loc[ticker, "Beta"] = beta
    return out


def add_trailing_returns(eligible, hist_data, buy_date=config.BUY_DATE):
    """One-year price return (%) up to the buy-date close; stocks without one are dropped."""
    out = eligible.copy()
    one_year_ago = trailing_window_start(buy_date)

    for ticker in out.index.tolist():
        history = hist_data[ticker]
        old_price = history["Close"].dropna().asof(pd.Timestamp(one_year_ago))
        new_price = out.loc[ticker, "Close"]

        if pd.notna(old_price) and old_price > 0 and pd.notna(new_price):
            out.loc[ticker, "Return %"] = (new_price - old_price) / old_price * 100
        else:
            out.loc[ticker, "Return %"] = None

    return out.dropna(subset=["Return %"]).copy()


def score_stocks(eligible):
    """Equal-weighted average of min-max scaled beta and min-max scaled return."""
    out = eligible.copy()
    beta_norm = (out["Beta"] - out["Beta"].min()) / (out["Beta"].max() - out["Beta"].min())
    return_norm = (out["Return %"] - out["Return %"].min()) / (out["Return %"].max() - out["Return %"].min())
    out["Score"] = (beta_norm + return_norm) / 2
    return out


def select_stocks(eligible, growth_sectors=config.GROWTH_SECTORS,
                  n_total=config.N_TOTAL_A, max_growth=config.N_GROWTH_A):
    """Top-scoring growth-sector stocks (up to `max_growth`), filled out with top-scoring stocks elsewhere."""
    in_growth = eligible["Sector"].isin(growth_sectors)
    growth_stocks = eligible[in_growth].sort_values("Score", ascending=False)
    other_stocks = eligible[~in_growth].sort_values("Score", ascending=False)

    n_growth = min(max_growth, len(growth_stocks))
    n_other = n_total - n_growth

    selected_growth = growth_stocks.head(n_growth).copy()
    selected_other = other_stocks.head(n_other).copy()
    return selected_growth, selected_other


def assign_weights(selected_growth, selected_other, verbose=True):
    """Score-proportional weights inside each bucket, then apply the stock and sector caps."""
    # can't ask for more than the 15% cap allows with this many growth stocks
    target_growth = min(config.GROWTH_TARGET, len(selected_growth) * config.MAX_STOCK_WEIGHT)
    target_other = 1 - target_growth

    selected_growth = selected_growth.copy()
    selected_other = selected_other.copy()
    selected_growth["Weight"] = selected_growth["Score"] / selected_growth["Score"].sum() * target_growth
    selected_other["Weight"] = selected_other["Score"] / selected_other["Score"].sum() * target_other

    selected_growth = cap_weights(selected_growth)
    selected_other = cap_weights(selected_other)

    portfolio = pd.concat([selected_growth, selected_other])
    portfolio = cap_sectors(portfolio)

    if verbose:
        print("Total weight:", portfolio["Weight"].sum())
        print("Growth sector weight:", selected_growth["Weight"].sum())
    return portfolio


def build_client_a(market_data, market_close, budget=config.BUDGET_A, verbose=True):
    """Build Client A's portfolio. Returns (Portfolio_Final_A, working portfolio, scored eligible table)."""
    eligible_a = compute_betas(market_data.eligible_stocks, market_data.hist_data, market_close)
    eligible_a = fill_missing_betas(eligible_a, market_data.raw_info)
    eligible_a = add_trailing_returns(eligible_a, market_data.hist_data)
    eligible_a = score_stocks(eligible_a)

    selected_growth, selected_other = select_stocks(eligible_a)
    portfolio_a = assign_weights(selected_growth, selected_other, verbose=verbose)
    portfolio_a = buy_stocks(portfolio_a, eligible_a, budget, market_data.usd_cad_rate, verbose=verbose)

    portfolio_final_a = make_final_portfolio(
        portfolio_a.index,
        portfolio_a["Close"].values,
        portfolio_a["Currency"].values,
        portfolio_a["Shares"].values,
        portfolio_a["Value"].values,
    )
    return portfolio_final_a, portfolio_a, eligible_a
