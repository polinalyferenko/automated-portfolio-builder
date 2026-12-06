"""Client B - Low Risk: "Holy Grail" diversification.

Greedily builds baskets of 10-20 stocks from the three least volatile starting stocks (preferring
baskets that can still be fully invested under the stock/sector caps, then lower daily volatility),
tries equal and inverse-volatility starting weights, and finishes with a one-stock-swap improvement pass.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config
from .trading import calc_fee_cad, make_final_portfolio
from .utils import to_naive_dates


@dataclass
class LowRiskUniverse:
    names: list                    # tickers, in the same order as the columns below
    sectors: list                  # sector of each ticker
    stock_vol: np.ndarray          # daily volatility of each ticker (CAD returns)
    growth: np.ndarray             # value of C$1 invested in each ticker on day 1 (days x stocks)
    prices_cad: pd.DataFrame       # CAD prices on common dates
    daily_returns: pd.DataFrame    # daily CAD returns on common dates


@dataclass
class ClientBResult:
    portfolio_final: pd.DataFrame
    universe: LowRiskUniverse
    selected_ids: list
    weights: np.ndarray
    weighting_rule: str
    risk: float
    correlations: pd.DataFrame
    mean_correlation: float


def build_universe(eligible_stocks, hist_data, fx_rate_daily,
                   start=config.ELIGIBILITY_START, end=config.ELIGIBILITY_END):
    """CAD daily price history for every eligible stock over the eligibility window."""
    close_window = {}
    for ticker in eligible_stocks.index:
        close_window[ticker] = to_naive_dates(hist_data[ticker]["Close"].loc[start:end])

    close_df = pd.DataFrame(close_window).sort_index()
    fx_window = fx_rate_daily.reindex(close_df.index).ffill().bfill()

    cad_prices = {}
    for ticker in eligible_stocks.index:
        s_prices = close_df[ticker]
        if eligible_stocks.at[ticker, "Currency"] == "USD":
            s_prices = s_prices.ffill() * fx_window
        cad_prices[ticker] = s_prices

    # Fixed shares, price returns only. Carry the last close across market holidays.
    # Score every candidate on the same dates, starting after all have prices.
    stock_days = close_df[eligible_stocks.index].notna().any(axis=1)
    prices_df = pd.DataFrame(cad_prices)[eligible_stocks.index].loc[stock_days].ffill()
    full_history = prices_df.columns[prices_df.notna().mean() >= 0.90]
    if len(full_history) >= config.MIN_STOCKS:
        prices_df = prices_df[full_history]
    prices_cad = prices_df.dropna()

    daily_returns = prices_cad.pct_change().dropna()
    vol = daily_returns.std()
    usable = vol[(vol > 0) & np.isfinite(vol)].index
    prices_cad = prices_cad[usable]
    daily_returns = daily_returns[usable]
    vol = vol[usable]
    if len(usable) < config.MIN_STOCKS or len(daily_returns) < 2:
        raise ValueError("Too few usable stocks or common return dates. Inspect the Yahoo data.")

    names = list(prices_cad.columns)
    return LowRiskUniverse(
        names=names,
        sectors=list(eligible_stocks.loc[names, "Sector"]),
        stock_vol=vol.loc[names].values,
        growth=(prices_cad / prices_cad.iloc[0]).values,
        prices_cad=prices_cad,
        daily_returns=daily_returns,
    )


def path_stats(value):
    """Total return and sample standard deviation of daily returns for a value path."""
    returns = value[1:] / value[:-1] - 1
    total_return = value[-1] / value[0] - 1
    daily_volatility = returns.std(ddof=1)
    return total_return, daily_volatility


def sector_groups(ids, sectors):
    """Positions (within the basket) grouped by sector."""
    groups = {}
    for pos, stock in enumerate(ids):
        sector = sectors[stock]
        if sector not in groups:
            groups[sector] = []
        groups[sector].append(pos)
    return groups


def sector_capacity(groups, max_stock=config.MAX_STOCK_WEIGHT, max_sector=config.MAX_SECTOR_WEIGHT):
    """Largest fraction of the budget a basket can hold under the stock and sector caps."""
    capacity = 0.0
    for group in groups.values():
        capacity += min(max_stock * len(group), max_sector)
    return capacity


def capped_weights(scores, caps, total):
    """Split `total` in proportion to `scores`, never exceeding each position's cap."""
    caps = np.array(caps)
    result = np.zeros(len(scores))
    free = caps > 0
    remaining = total
    while free.any() and remaining > 1e-12:
        proposal = result.copy()
        proposal[free] = scores[free] / scores[free].sum() * remaining
        over = free & (proposal > caps)
        if not over.any():
            return proposal
        result[over] = caps[over]
        free[over] = False
        remaining = total - result.sum()
    return result


def feasible_weights(ids, scores, sectors, max_stock=config.MAX_STOCK_WEIGHT,
                     max_sector=config.MAX_SECTOR_WEIGHT):
    """Weights respecting both caps, or None if the basket cannot be fully invested."""
    groups = list(sector_groups(ids, sectors).values())
    sector_caps = [min(max_sector, max_stock * len(group)) for group in groups]
    if sum(sector_caps) < 1 - 1e-10:
        return None
    sector_scores = np.array([scores[group].sum() for group in groups])
    # Allocate across sectors first, then split each sector's weight among its stocks.
    sector_weights = capped_weights(sector_scores, sector_caps, 1.0)
    weights = np.zeros(len(ids))
    for group, sector_weight in zip(groups, sector_weights):
        weights[group] = capped_weights(scores[group], [max_stock] * len(group), sector_weight)
    return weights


def score_final(ids, universe):
    """Best of equal / inverse-volatility starting weights for a basket: (risk, ids, weights, label)."""
    best = None
    for label, scores in [
        ("Equal before caps", np.ones(len(ids))),
        ("Inverse volatility before caps", 1 / universe.stock_vol[ids]),
    ]:
        weights = feasible_weights(ids, scores, universe.sectors)
        if weights is None:
            return None
        portfolio_value = (universe.growth[:, ids] * weights).sum(axis=1)
        risk = path_stats(portfolio_value)[1]
        if best is None or risk < best[0]:
            best = (risk, ids.copy(), weights, label)
    return best


def search_best_portfolio(universe, n_seeds=3, max_stocks=config.MAX_STOCKS):
    """Greedy basket construction from the lowest-volatility seeds, then a one-stock-swap pass."""
    names = universe.names
    growth = universe.growth
    best = None
    stock_risks = [(universe.stock_vol[i], i) for i in range(len(names))]

    for volatility, seed in sorted(stock_risks)[:n_seeds]:
        ids = [seed]
        while len(ids) < min(max_stocks, len(names)):
            current = growth[:, ids].sum(axis=1)
            candidates = []
            for stock in range(len(names)):
                if stock in ids:
                    continue
                trial = ids + [stock]
                capacity = sector_capacity(sector_groups(trial, universe.sectors))
                # Treat baskets that can reach 100% as tied on capacity.
                capped_capacity = round(min(capacity, 1.0), 8)
                # Compare daily volatility with equal starting weights.
                risk = path_stats(current + growth[:, stock])[1]
                candidates.append((-capped_capacity, risk, names[stock], stock))
            ids.append(min(candidates)[-1])
            if len(ids) >= config.MIN_STOCKS:
                result = score_final(ids, universe)
                if result is not None and (best is None or result[0] < best[0]):
                    best = result

    if best is None:
        raise ValueError("No feasible Client B portfolio. Review ticker coverage and sectors.")

    # Test each one-stock swap using the same starting basket.
    starting_ids = best[1].copy()
    for pos in range(len(starting_ids)):
        for stock in range(len(names)):
            if stock in starting_ids:
                continue
            trial = starting_ids.copy()
            trial[pos] = stock
            result = score_final(trial, universe)
            if result is not None and result[0] < best[0]:
                best = result

    return best


def mean_pairwise_correlation(universe, selected_names):
    """Correlation matrix of the chosen stocks and the average over distinct pairs."""
    correlations = universe.daily_returns[selected_names].corr()
    pairs = []
    for i in range(len(selected_names)):
        for j in range(i + 1, len(selected_names)):
            pairs.append(correlations.iloc[i, j])
    return correlations, sum(pairs) / len(pairs)


def size_positions(weights, prices_cad, budget, usd_cad_rate):
    """Largest investment that fits the budget after per-stock fees; returns fractional share counts."""
    def cost(investment):
        shares = investment * weights / prices_cad
        return float(np.dot(shares, prices_cad)) + sum(calc_fee_cad(q, usd_cad_rate) for q in shares)

    low, high = 0.0, budget
    for _ in range(55):
        middle = (low + high) / 2
        if cost(middle) <= budget - 0.000001:
            low = middle
        else:
            high = middle
    return low * weights / prices_cad


def build_client_b(market_data, budget=config.BUDGET_B, verbose=True):
    """Build Client B's portfolio and return a ClientBResult."""
    eligible = market_data.eligible_stocks
    universe = build_universe(eligible, market_data.hist_data, market_data.fx_rate_daily)
    if verbose:
        print("Usable stocks for Client B:", len(universe.names),
              "| Common daily returns:", len(universe.daily_returns))

    risk, selected_ids, weights, rule = search_best_portfolio(universe)
    selected = [universe.names[i] for i in selected_ids]
    correlations, mean_corr = mean_pairwise_correlation(universe, selected)
    if verbose:
        print("Weighting rule:", rule)
        print("Mean pairwise CAD return correlation:", round(mean_corr, 3))

    prices_cad = eligible.loc[selected, "Close_CAD"].to_numpy()
    shares = size_positions(weights, prices_cad, budget, market_data.usd_cad_rate)
    values = shares * prices_cad

    portfolio_final = make_final_portfolio(
        selected,
        eligible.loc[selected, "Close"].to_numpy(),
        eligible.loc[selected, "Currency"].to_numpy(),
        shares,
        values,
    )
    return ClientBResult(portfolio_final, universe, selected_ids, weights, rule, risk, correlations, mean_corr)
