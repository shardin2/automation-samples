import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pytest
from invoice_tools import invoice_total, apply_discount, InvoiceError


def test_simple_total():
    assert invoice_total([{"unit_cents": 1000, "qty": 2}]) == 2000


def test_tax_rounds_half_up():
    assert invoice_total([{"unit_cents": 1050, "qty": 1}], tax_rate=0.07) == 1124  # 1050 + 73.5 -> 74


def test_empty_invoice_is_zero():
    assert invoice_total([]) == 0


@pytest.mark.parametrize("bad", [{"unit_cents": -1, "qty": 1}, {"unit_cents": 5}, {"unit_cents": "x", "qty": 1}])
def test_bad_lines_raise(bad):
    with pytest.raises(InvoiceError):
        invoice_total([bad])


def test_bad_tax_rate():
    with pytest.raises(InvoiceError):
        invoice_total([], tax_rate=1.5)


def test_discount():
    assert apply_discount(1000, 10) == 900
    assert apply_discount(1000, 100) == 0


def test_discount_bounds():
    with pytest.raises(InvoiceError):
        apply_discount(1000, 101)
