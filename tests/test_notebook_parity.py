"""The modular package must reproduce the submitted notebook's results exactly.

Runs the notebook's own code cells (unchanged) against the offline fake market and compares their
Portfolio_Final_A / Portfolio_Final_B and comparison tables with the package's output.
"""
import contextlib
import io
import json
import os
import random
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import fake_yfinance
from portfolio_builder.pipeline import run

NOTEBOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "notebooks", "portfolio_builder.ipynb")


def run_notebook_cells(workdir):
    nb = json.load(open(NOTEBOOK, encoding="utf-8"))
    ns = {"pd": pd, "np": np, "yf": fake_yfinance, "random": random, "datetime": datetime,
          "display": lambda *a, **k: None, "__name__": "__notebook__"}
    cwd = os.getcwd()
    os.chdir(workdir)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            for cell in nb["cells"][1:]:                  # cell 0 only holds imports (IPython, numpy_financial)
                if cell["cell_type"] == "code":
                    exec(compile("".join(cell["source"]), "<notebook cell>", "exec"), ns)
    finally:
        os.chdir(cwd)
    return ns


@pytest.mark.skipif(not os.path.exists(NOTEBOOK), reason="notebook not present")
def test_package_matches_notebook(tickers_file, tmp_path):
    nb_dir = tmp_path / "notebooks"            # mirrors the repo layout: notebook reads ../data/tickers.csv
    nb_dir.mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "tickers.csv").write_text(tickers_file.read_text())
    ns = run_notebook_cells(str(nb_dir))

    results = run(tickers_path=str(tickers_file), output_dir=str(tmp_path / "pkg_out"), verbose=False)

    pd.testing.assert_frame_equal(results["Portfolio_Final_A"], ns["Portfolio_Final_A"])
    pd.testing.assert_frame_equal(results["Portfolio_Final_B"], ns["Portfolio_Final_B"])
    pd.testing.assert_frame_equal(results["comparison_A"], ns["comparison_A"])
    pd.testing.assert_frame_equal(results["comparison_B"], ns["comparison_B"])
    assert results["passed_A"] == ns["passed_A"] and results["passed_B"] == ns["passed_B"]

    for suffix in ["A", "B"]:
        mine = pd.read_csv(tmp_path / "pkg_out" / f"portfolio_{suffix}.csv")
        theirs = pd.read_csv(nb_dir / f"portfolio_{suffix}.csv")
        pd.testing.assert_frame_equal(mine, theirs)
