import pytest

from portfolio_builder.trading import calc_fee_cad, total_fees_cad


def test_fee_is_per_share_for_small_orders():
    assert calc_fee_cad(1000, 1.4) == pytest.approx(1000 * 0.001 * 1.4)


def test_fee_capped_at_2_15_usd():
    assert calc_fee_cad(50000, 1.4) == pytest.approx(2.15 * 1.4)


def test_total_fees():
    assert total_fees_cad([1000, 50000], 1.0) == pytest.approx(1.0 + 2.15)
