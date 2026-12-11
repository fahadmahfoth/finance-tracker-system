"""
Tests for Invoice tax/discount/total math.

Locked rule: discount is applied FIRST, then tax is charged on the
post-discount (taxable) amount.
    taxable = amount - (amount * discount%)
    tax     = taxable * tax%
    total   = taxable + tax
"""
import pytest
from decimal import Decimal

from core.models import Invoice


def _invoice(amount, tax, discount):
    return Invoice(
        amount=Decimal(amount),
        tax_percentage=Decimal(tax),
        discount_percentage=Decimal(discount),
    )


class TestInvoiceTotals:
    def test_discount_then_tax_reference_case(self):
        inv = _invoice('1000', '5', '10')
        assert inv.discount_amount == Decimal('100')
        assert inv.taxable_amount == Decimal('900')
        assert inv.tax_amount == Decimal('45')
        assert inv.total_amount == Decimal('945')

    def test_no_tax_no_discount(self):
        inv = _invoice('1000', '0', '0')
        assert inv.discount_amount == Decimal('0')
        assert inv.tax_amount == Decimal('0')
        assert inv.total_amount == Decimal('1000')

    def test_tax_only(self):
        inv = _invoice('200', '15', '0')
        assert inv.taxable_amount == Decimal('200')
        assert inv.tax_amount == Decimal('30')
        assert inv.total_amount == Decimal('230')

    def test_discount_only(self):
        inv = _invoice('200', '0', '25')
        assert inv.discount_amount == Decimal('50')
        assert inv.total_amount == Decimal('150')

    def test_full_discount_zeroes_tax_and_total(self):
        inv = _invoice('500', '10', '100')
        assert inv.taxable_amount == Decimal('0')
        assert inv.tax_amount == Decimal('0')
        assert inv.total_amount == Decimal('0')

    def test_tax_is_not_charged_on_discounted_portion(self):
        # Regression: old code taxed the pre-discount amount.
        inv = _invoice('1000', '10', '10')
        # taxable 900, tax 90, total 990 -- NOT 1000 (=1000+100-100).
        assert inv.total_amount == Decimal('990')
