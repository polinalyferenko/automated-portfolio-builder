"""Central configuration: budgets, dates and the portfolio rules from the assignment handout."""

# Client budgets (CAD)
BUDGET_A = 1000000  # Client A - Growth
BUDGET_B = 750000   # Client B - Low Risk

TOLERANCE = 0.0000001

# Default file locations
DEFAULT_TICKERS_PATH = "data/tickers.csv"
DEFAULT_OUTPUT_DIR = "outputs"

# Data download window and purchase dates
GLOBAL_START = "2025-10-01"
GLOBAL_END = "2026-11-28"
BUY_DATE = "2026-11-27"   # purchases are made at this day's close
END_DATE = "2026-11-28"   # exclusive end used when downloading prices/FX for the buy date

# Eligibility window (also the Client B volatility window)
ELIGIBILITY_START = "2025-10-01"
ELIGIBILITY_END = "2026-09-30"
MIN_AVG_VOLUME = 5000
MIN_TRADING_DAYS_PER_MONTH = 18
ELIGIBLE_CURRENCIES = ["USD", "CAD"]
ELIGIBLE_MARKETS = ["us_market", "ca_market"]

# Transaction fee: the smaller of US$0.001 per share and US$2.15, converted to CAD
FEE_RATE = 0.001
MAX_FEE_USD = 2.15

# Portfolio rules (both clients)
MIN_STOCKS = 10
MAX_STOCKS = 20
MAX_STOCK_WEIGHT = 0.15
MAX_SECTOR_WEIGHT = 0.40

# Client A strategy settings
GROWTH_SECTORS = ["Technology", "Communication Services"]
N_TOTAL_A = 15
N_GROWTH_A = 5
GROWTH_TARGET = 0.40

# Market data symbols
BENCHMARK_TICKER = "^GSPC"
FX_TICKER = "USDCAD=X"
