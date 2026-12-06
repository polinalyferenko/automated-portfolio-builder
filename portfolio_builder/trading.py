"""Transaction fees, share sizing and the standard final-portfolio table."""
import numpy as np
import pandas as pd

from . import config


def calc_fee_cad(shares_num, usd_cad_rate):
    """Fee for one purchase: the smaller of US$0.001/share and US$2.15, converted to CAD."""
    return min(shares_num * config.FEE_RATE, config.MAX_FEE_USD) * usd_cad_rate


def total_fees_cad(shares, usd_cad_rate):
    return sum(calc_fee_cad(q, usd_cad_rate) for q in shares)


def buy_stocks(portfolio, eligible, budget, usd_cad_rate, verbose=True):
    """Turn target weights into fractional share counts, paying purchase fees from the budget.

    Pass 1 sizes shares ignoring fees, pass 2 re-sizes them after deducting the pass-1 fees.
    """
    # first pass: split the budget by weight, ignoring fees
    for ticker in portfolio.index.tolist():
        money_for_stock = portfolio.loc[ticker, "Weight"] * budget
        portfolio.loc[ticker, "Shares"] = money_for_stock / eligible.loc[ticker, "Close_CAD"]

    # add up what the fees would come out to with these share counts
    total_fees = 0
    for ticker in portfolio.index.tolist():
        total_fees = total_fees + calc_fee_cad(portfolio.loc[ticker, "Shares"], usd_cad_rate)

    # second pass: reduce the budget by the fees, then size shares again
    investable = budget - total_fees
    for ticker in portfolio.index.tolist():
        money_for_stock = portfolio.loc[ticker, "Weight"] * investable
        portfolio.loc[ticker, "Shares"] = money_for_stock / eligible.loc[ticker, "Close_CAD"]

    # final value + fee per stock
    total_value = 0
    total_fees_final = 0
    for ticker in portfolio.index.tolist():
        value = portfolio.loc[ticker, "Shares"] * eligible.loc[ticker, "Close_CAD"]
        fee = calc_fee_cad(portfolio.loc[ticker, "Shares"], usd_cad_rate)
        portfolio.loc[ticker, "Value"] = value
        portfolio.loc[ticker, "Fee"] = fee
        total_value = total_value + value
        total_fees_final = total_fees_final + fee

    if verbose:
        print("Total spent:", total_value + total_fees_final)
        print("Budget:", budget)
        print("Leftover:", budget - total_value - total_fees_final)

    return portfolio


def make_final_portfolio(tickers, prices, currencies, shares, values):
    """Standard output table: Ticker, Price (quoted currency), Currency, Shares, Value (CAD), Weight; index 1..n."""
    values = np.asarray(values, dtype=float)
    return pd.DataFrame({
        "Ticker": list(tickers),
        "Price": np.asarray(prices),
        "Currency": np.asarray(currencies),
        "Shares": np.asarray(shares),
        "Value": values,
        # weights are taken from invested value so they sum to 1 after fees
        "Weight": values / values.sum(),
    }, index=range(1, len(values) + 1))
