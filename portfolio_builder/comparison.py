"""Equal-weight comparisons: chosen weights vs. 1/n weights on exactly the same stocks."""
import numpy as np
import pandas as pd

from .low_risk import path_stats
from .utils import to_naive_dates


def compare_client_a(portfolio, eligible, hist_data, fx_rate_daily, window_start, window_end):
    """Historical return and daily volatility (CAD, fixed starting weights) for Client A vs. equal weight."""
    returns_data = {}
    fx_slice = fx_rate_daily.loc[window_start:window_end]
    for ticker in portfolio.index.tolist():
        prices = hist_data[ticker]["Close"].loc[window_start:window_end]
        prices = to_naive_dates(prices)

        if eligible.loc[ticker, "Currency"] == "USD":
            prices_cad = prices * fx_slice
        else:
            prices_cad = prices

        returns_data[ticker] = prices_cad.ffill().pct_change(fill_method=None)

    returns_df = pd.DataFrame(returns_data).dropna()

    strategy_returns = pd.Series(0.0, index=returns_df.index)
    for ticker in portfolio.index.tolist():
        strategy_returns = strategy_returns + returns_df[ticker] * portfolio.loc[ticker, "Weight"]

    # equal-weighted daily return: same stocks, weight = 1/n for every one
    equal_weight = 1 / len(portfolio)
    equal_returns = pd.Series(0.0, index=returns_df.index)
    for ticker in portfolio.index.tolist():
        equal_returns = equal_returns + returns_df[ticker] * equal_weight

    strategy_total = ((1 + strategy_returns).prod() - 1) * 100
    equal_total = ((1 + equal_returns).prod() - 1) * 100

    return pd.DataFrame({
        "Historical Return %": [strategy_total, equal_total],
        "Daily Volatility %": [strategy_returns.std() * 100, equal_returns.std() * 100],
    }, index=["Portfolio A - Strategy Weights", "Portfolio A - Equal Weights"])


def compare_client_b(universe, selected_ids, weights):
    """Historical return and daily CAD volatility for Client B vs. equal weight (fractions, not percent)."""
    rows = []
    equal = np.ones(len(selected_ids)) / len(selected_ids)
    for label, allocation in [("Holy Grail", weights), ("Same stocks, equal weight", equal)]:
        value = (universe.growth[:, selected_ids] * allocation).sum(axis=1)
        total_return, daily_std = path_stats(value)
        rows.append([label, total_return, daily_std])
    return pd.DataFrame(rows, columns=["Portfolio", "Historical return", "Daily CAD volatility"]).set_index("Portfolio")


def format_comparison_b(comparison):
    """Percent-formatted version of compare_client_b's table."""
    pct = (comparison * 100).round(3)
    pct.columns = ["Historical return (%)", "Daily CAD volatility (%)"]
    return pct
