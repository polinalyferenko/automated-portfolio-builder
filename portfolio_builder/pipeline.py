"""End-to-end run: data -> Client A -> Client B -> comparisons -> validation -> outputs."""
import os

from . import config, data
from .comparison import compare_client_a, compare_client_b, format_comparison_b
from .growth import build_client_a, trailing_window_start
from .low_risk import build_client_b
from .reporting import export_stock_csv, format_reconciliation, reconcile_budget
from .validation import validate_portfolio


def run(tickers_path=config.DEFAULT_TICKERS_PATH, output_dir=config.DEFAULT_OUTPUT_DIR, verbose=True):
    """Build both portfolios from `tickers_path`, validate them and write the two CSV files.

    Returns a dictionary with the final portfolios, comparison tables, validation flags and CSV paths.
    """
    say = print if verbose else (lambda *a, **k: None)

    say("== Loading and screening tickers ==")
    md = data.load_market_data(tickers_path)
    say(f"{len(md.eligible_stocks)} eligible stocks | USD/CAD on {config.BUY_DATE}: {md.usd_cad_rate:.4f}\n")

    say("== Client A - Growth ==")
    market_close = data.download_market_close(config.GLOBAL_START, config.GLOBAL_END)
    portfolio_final_a, portfolio_a, eligible_a = build_client_a(md, market_close, verbose=verbose)

    say("\n== Client B - Low Risk ==")
    result_b = build_client_b(md, verbose=verbose)
    portfolio_final_b = result_b.portfolio_final

    say("\n== Equal-weight comparisons ==")
    window_start = trailing_window_start(config.BUY_DATE)
    comparison_a = compare_client_a(portfolio_a, eligible_a, md.hist_data, md.fx_rate_daily,
                                    window_start, config.BUY_DATE)
    say(f"Client A comparison window: {window_start} to {config.BUY_DATE}")
    say(comparison_a.to_string())
    comparison_b = compare_client_b(result_b.universe, result_b.selected_ids, result_b.weights)
    prices_b = result_b.universe.prices_cad
    say(f"\nClient B comparison window: {prices_b.index[0].date()} to {prices_b.index[-1].date()}")
    say(format_comparison_b(comparison_b).to_string())
    say("")

    say("== Validation ==")
    passed_a = validate_portfolio(portfolio_final_a, md.eligible_stocks, config.BUDGET_A,
                                  md.usd_cad_rate, "Client A", verbose=verbose)
    passed_b = validate_portfolio(portfolio_final_b, md.eligible_stocks, config.BUDGET_B,
                                  md.usd_cad_rate, "Client B", verbose=verbose)
    if not (passed_a and passed_b):
        say("WARNING: One or more validation checks failed — review output above.")

    say("== Final portfolios ==")
    rec_a = reconcile_budget(portfolio_final_a, config.BUDGET_A, md.usd_cad_rate)
    say(format_reconciliation("Client A", config.BUY_DATE, rec_a))
    say(portfolio_final_a.to_string())
    rec_b = reconcile_budget(portfolio_final_b, config.BUDGET_B, md.usd_cad_rate)
    say(format_reconciliation("Client B", config.BUY_DATE, rec_b))
    say(portfolio_final_b.to_string())

    path_a = export_stock_csv(portfolio_final_a, os.path.join(str(output_dir), "portfolio_A.csv"))
    path_b = export_stock_csv(portfolio_final_b, os.path.join(str(output_dir), "portfolio_B.csv"))
    say(f"\nWrote {path_a} and {path_b}")

    return {
        "market_data": md,
        "Portfolio_Final_A": portfolio_final_a,
        "Portfolio_Final_B": portfolio_final_b,
        "comparison_A": comparison_a,
        "comparison_B": comparison_b,
        "passed_A": passed_a,
        "passed_B": passed_b,
        "reconciliation_A": rec_a,
        "reconciliation_B": rec_b,
        "csv_paths": (path_a, path_b),
    }
