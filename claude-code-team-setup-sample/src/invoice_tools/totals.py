"""Tiny example library used to demonstrate a Claude Code team setup.

Money is handled in integer cents to avoid float drift.
"""
from typing import Iterable, Mapping


class InvoiceError(ValueError):
    """Raised for malformed invoice input."""


def invoice_total(lines: Iterable[Mapping], tax_rate: float = 0.0) -> int:
    """Return the invoice total in cents.

    Each line: {"unit_cents": int, "qty": int}. tax_rate is a fraction (0.07 = 7%).
    Tax is computed on the subtotal and rounded half-up to the nearest cent.
    """
    if not 0 <= tax_rate <= 1:
        raise InvoiceError(f"tax_rate must be between 0 and 1, got {tax_rate}")
    subtotal = 0
    for i, line in enumerate(lines):
        try:
            unit, qty = int(line["unit_cents"]), int(line["qty"])
        except (KeyError, TypeError, ValueError) as exc:
            raise InvoiceError(f"line {i} needs integer unit_cents and qty") from exc
        if unit < 0 or qty < 0:
            raise InvoiceError(f"line {i} has a negative amount")
        subtotal += unit * qty
    tax = int(subtotal * tax_rate + 0.5)
    return subtotal + tax


def apply_discount(total_cents: int, percent: float) -> int:
    """Discount a total by percent (0-100), rounding half-up, never below zero."""
    if not 0 <= percent <= 100:
        raise InvoiceError(f"percent must be between 0 and 100, got {percent}")
    return max(0, int(total_cents * (1 - percent / 100) + 0.5))
