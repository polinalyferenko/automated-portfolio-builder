"""Command-line entry point: python main.py --tickers data/tickers.csv"""
import argparse
import sys

from portfolio_builder import config
from portfolio_builder.pipeline import run


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Build the Client A (Growth) and Client B (Low Risk) portfolios.")
    parser.add_argument("--tickers", default=config.DEFAULT_TICKERS_PATH,
                        help="one-column, header-less ticker CSV (default: %(default)s)")
    parser.add_argument("--output-dir", default=config.DEFAULT_OUTPUT_DIR,
                        help="folder for portfolio_A.csv / portfolio_B.csv (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    results = run(tickers_path=args.tickers, output_dir=args.output_dir)
    return 0 if (results["passed_A"] and results["passed_B"]) else 1


if __name__ == "__main__":
    sys.exit(main())
