"""Programmatic validation of the final portfolios against the assignment rules."""
import pandas as pd

from . import config
from .trading import total_fees_cad


def validate_portfolio(portfolio_final, eligible, budget, usd_cad_rate, label="",
                       tolerance=config.TOLERANCE, min_avg_volume=config.MIN_AVG_VOLUME, verbose=True):
    """Run all six rule checks, print each result and return True only if every check passes."""
    portfolio_final = portfolio_final.copy()
    say = print if verbose else (lambda *a, **k: None)

    say("TASK 3 - VALIDATION CHECKS" + (f" ({label})" if label else ""))
    say("-" * 40)

    weights_clean = portfolio_final["Weight"].notna().all() and (portfolio_final["Weight"] > 0).all()
    data_clean = (
        portfolio_final[["Price", "Shares", "Value", "Weight"]].notna().all().all()
        and (portfolio_final["Price"] > 0).all()
        and (portfolio_final["Shares"] > 0).all()
        and (portfolio_final["Weight"] > 0).all()
    )

    # 1. every ticker in the final portfolio is eligible and unique
    all_valid = True
    for ticker in portfolio_final["Ticker"]:
        if ticker not in eligible.index:
            all_valid = False
        else:
            row = eligible.loc[ticker]
            if (row["Type"] != "EQUITY"
                    or row["Currency"] not in config.ELIGIBLE_CURRENCIES
                    or row["Market"] not in config.ELIGIBLE_MARKETS
                    or pd.isna(row["Avg_Volume"]) or row["Avg_Volume"] < min_avg_volume):
                all_valid = False
    if not portfolio_final["Ticker"].is_unique:
        all_valid = False
    say("All tickers eligible & unique:", all_valid)

    # 2. stock count between 10 and 20
    n_stocks = len(portfolio_final)
    count_ok = config.MIN_STOCKS <= n_stocks <= config.MAX_STOCKS
    say("Stock count (10-20):", count_ok, "-", n_stocks, "stocks")

    # 3. no stock over 15% (and all weights valid & positive)
    max_weight = portfolio_final["Weight"].max()
    max_weight_ok = weights_clean and (max_weight <= config.MAX_STOCK_WEIGHT + tolerance)
    say("Max individual weight <= 15%:", max_weight_ok, "-",
        (str(round(max_weight * 100, 2)) + " %" if pd.notna(max_weight) else "NaN"))

    # 4. no sector over 40%
    portfolio_final["Sector"] = portfolio_final["Ticker"].map(eligible["Sector"])
    sector_weights = portfolio_final.groupby("Sector")["Weight"].sum()
    if weights_clean and len(sector_weights) > 0 and portfolio_final["Sector"].notna().all():
        max_sector_weight = sector_weights.max()
        max_sector_ok = max_sector_weight <= config.MAX_SECTOR_WEIGHT + tolerance
        say("Max sector weight <= 40%:", max_sector_ok, "-", round(max_sector_weight * 100, 2),
            "% (" + str(sector_weights.idxmax()) + ")")
    else:
        max_sector_ok = False
        say("Max sector weight <= 40%: False - missing sector or weight data")

    # 5. weights sum to 100%
    weight_sum = portfolio_final["Weight"].sum()
    weight_sum_ok = weights_clean and (abs(weight_sum - 1) < tolerance)
    say("Weights sum to 100%:", weight_sum_ok, "-", round(weight_sum * 100, 2), "%")

    # 6. total spent + fees within budget (and no NaN / zero shares)
    total_value = portfolio_final["Value"].sum()
    total_fees = total_fees_cad([s for s in portfolio_final["Shares"] if pd.notna(s)], usd_cad_rate)
    total_spent = total_value + total_fees
    budget_ok = data_clean and (total_spent <= budget + tolerance)
    say("Spend + fees within budget:", budget_ok, "-", "$" + str(round(total_spent, 2)), "of", "$" + str(budget))

    say("-" * 40)
    all_passed = all_valid and count_ok and max_weight_ok and max_sector_ok and weight_sum_ok and budget_ok
    say("ALL CHECKS PASSED:", all_passed)
    say()

    return all_passed
