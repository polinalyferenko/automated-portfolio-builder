# Portfolio Builder

A Python robo-advisor that reads a list of stock tickers, screens them for eligibility, and automatically builds **two** portfolios from it: one that chases growth and one that minimises day-to-day volatility. I built it with three teammates (it started as a CFM 101 course project, the 2026 *Robo-Advising Challenge*).

| | Client A — Growth | Client B — Low Risk |
|---|---|---|
| Capital | CAD 1,000,000 | CAD 750,000 |
| Objective | Highest expected return | Lowest volatility of daily CAD returns |
| Number of stocks | 10–20 | 10–20 |
| Max weight per stock / per sector | 15% / 40% | 15% / 40% |

Everything is valued in CAD (USD prices are converted at the buy-date USD/CAD rate), fractional shares are allowed, and each purchase pays a fee of the smaller of US$0.001 per share and US$2.15 out of the client's budget. No stock is hard-coded: the selections come entirely from the ticker file.

## How it works

**Shared data pipeline** (`portfolio_builder/data.py`)

1. Read and clean the ticker file, then pull each ticker's details from Yahoo Finance (`yfinance`).
2. Keep only company stocks (`EQUITY`) listed in Canada or the US, quoted in CAD or USD, with a known sector.
3. Require average daily volume of at least 5,000 shares over Oct 1 2025 – Sep 30 2026, ignoring months with fewer than 18 trading days.
4. Take buy-date (Nov 27 2026) closing prices and convert USD prices to CAD.

**Client A — Growth** (`growth.py`)

1. For every stock compute **beta** against the S&P 500 (falling back to Yahoo's beta, then 1.0) and its **trailing one-year price return**.
2. Score = the average of min–max scaled beta and min–max scaled return, favouring recent winners with higher market sensitivity.
3. Take up to five top-scoring **Technology / Communication Services** stocks (a growth bucket targeting 40%) and fill the rest of a 15-stock portfolio with the best-scoring stocks from other sectors.
4. Weight stocks in proportion to score inside each bucket, then enforce the 15% stock cap and 40% sector cap, passing any excess to the remaining stocks (`weights.py`).
5. Convert weights to shares after fees (`trading.py`).

**Client B — Low Risk, "Holy Grail" diversification** (`low_risk.py`)

1. Build CAD daily price history for all eligible stocks over the eligibility window.
2. Grow a basket one stock at a time from each of the three least volatile stocks, preferring stocks that keep the basket fully investable under the caps, then those that lower the basket's daily volatility.
3. For every basket of 10–20 stocks try equal and inverse-volatility starting weights under the caps and keep the lowest-volatility result, then test every one-stock swap.
4. Find, by bisection, the largest investment that still fits the budget once fees are paid.

**Checks and outputs**

- `comparison.py` compares each portfolio with an equal-weight version of the *same* stocks (historical return and daily volatility).
- `validation.py` verifies eligible tickers, stock count, 15% stock cap, 40% sector cap, weights summing to 100%, and purchases plus fees within budget.
- `reporting.py` prints the budget reconciliation and writes `portfolio_A.csv` and `portfolio_B.csv` (columns `Ticker`, `Shares` only).

The written reasoning behind each strategy (why it makes financial sense, evidence, what could go wrong) is in [`docs/financial_justification.md`](docs/financial_justification.md).

## Repository layout

```
portfolio-builder/
├── main.py                       # command-line entry point
├── portfolio_builder/
│   ├── config.py                 # budgets, dates, caps, fees, strategy settings
│   ├── data.py                   # tickers, eligibility screening, prices, FX
│   ├── growth.py                 # Client A strategy
│   ├── low_risk.py               # Client B strategy
│   ├── weights.py                # 15% stock / 40% sector capping
│   ├── trading.py                # fees, share sizing, final portfolio table
│   ├── comparison.py             # equal-weight comparisons
│   ├── validation.py             # rule checks
│   ├── reporting.py              # budget reconciliation and CSV export
│   ├── pipeline.py               # runs everything end to end
│   └── models.py / utils.py
├── notebooks/portfolio_builder.ipynb   # the original notebook version
├── docs/financial_justification.md
├── data/tickers.csv              # sample ticker list
└── requirements.txt
```

## Getting started

Requires Python 3.9+ and an internet connection (prices come from Yahoo Finance).

```bash
git clone https://github.com/polinalyferenko/automated-portfolio-builder.git
cd automated-portfolio-builder
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py                       # uses data/tickers.csv
```

`data/tickers.csv` holds a sample list (one ticker per line, no header); replace it with your own or point to another file with `--tickers path/to/file.csv`.

The run prints the eligibility summary, both strategies' diagnostics, the equal-weight comparison tables, all validation results and the budget reconciliation, then writes `outputs/portfolio_A.csv` and `outputs/portfolio_B.csv` (change the folder with `--output-dir`). The exit code is `0` only when every validation check passes.

Prices are downloaded from Yahoo Finance for the dates fixed in [`portfolio_builder/config.py`](portfolio_builder/config.py). Change the budgets, dates, caps or the Client A sectors there. The ticker list must contain enough eligible stocks across sectors to build feasible portfolios.

To use the notebook instead, run `pip install jupyter` and open `notebooks/portfolio_builder.ipynb`; it reads `../data/tickers.csv`.

## Limitations

- Each strategy is evaluated on the same historical window it was selected with, so the comparison tables are in-sample illustrations, not forecasts.
- Results depend on the data Yahoo Finance returns on the day you run it, and on the USD/CAD rate; dividends are ignored.
- This is an educational project, not financial advice.

## Team

Built together with three teammates.
