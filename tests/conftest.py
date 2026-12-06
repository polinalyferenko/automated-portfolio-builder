import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import fake_yfinance  # noqa: E402

# Every test runs against the offline fake, even if the real yfinance is installed.
sys.modules["yfinance"] = fake_yfinance


def write_tickers_file(path):
    """Ticker file with messy formatting: lower-case, padding, a duplicate and a blank line."""
    lines = [t.lower() if i % 7 == 0 else f" {t} " for i, t in enumerate(fake_yfinance.ALL_TICKERS)]
    lines += [fake_yfinance.ALL_TICKERS[3], "", "   "]
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.fixture(scope="session")
def tickers_file(tmp_path_factory):
    return write_tickers_file(tmp_path_factory.mktemp("data") / "Tickers.csv")


@pytest.fixture(scope="session")
def market_data(tickers_file):
    from portfolio_builder import data
    return data.load_market_data(str(tickers_file))
