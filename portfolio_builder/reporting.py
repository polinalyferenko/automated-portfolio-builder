"""Budget reconciliation and CSV export."""
import os

from .trading import total_fees_cad


def reconcile_budget(portfolio_final, budget, usd_cad_rate):
    """Purchases + fees vs. budget for a final portfolio table."""
    purchases = portfolio_final["Value"].sum()
    fees = total_fees_cad(portfolio_final["Shares"], usd_cad_rate)
    spent = purchases + fees
    return {"purchases": purchases, "fees": fees, "spent": spent, "leftover": budget - spent}


def format_reconciliation(label, buy_date, rec):
    return (f"{label} — Price date: {buy_date} | Purchases: CAD {rec['purchases']:,.2f} | "
            f"Fees: CAD {rec['fees']:,.2f} | Total Spent: CAD {rec['spent']:,.2f} | "
            f"Cash Leftover: CAD {rec['leftover']:,.2f}")


def export_stock_csv(portfolio_final, path):
    """Write a two-column (Ticker, Shares) file."""
    folder = os.path.dirname(str(path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    portfolio_final[["Ticker", "Shares"]].to_csv(path, index=False)
    return path
