import pytest

from quant_platform.pricing.fx import forward_rate


def test_forward_with_equal_rates_equals_spot():
    assert forward_rate(1.10, 0.03, 0.03, 1.0) == pytest.approx(1.10)


def test_forward_above_spot_when_domestic_rate_is_higher():
    assert forward_rate(1.10, 0.05, 0.02, 1.0) > 1.10


def test_forward_value():
    assert forward_rate(1.10, 0.05, 0.02, 1.0) == pytest.approx(1.10 * 1.05 / 1.02)
