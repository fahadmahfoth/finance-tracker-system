"""
Tests for bank-statement CSV import.
"""
import pytest
from decimal import Decimal
from datetime import date

from core.services import bank_statement_import as bsi
from core.models import IncomeEntry, ExpenseEntry


class TestParsers:
    def test_parse_iraqi_statement_amount(self):
        assert bsi.parse_decimal('١٬٥٠٠٫٥٠') == Decimal('1500.50')

    def test_parse_decimal_formats(self):
        assert bsi.parse_decimal('1,234.56') == Decimal('1234.56')
        assert bsi.parse_decimal('$100') == Decimal('100')
        assert bsi.parse_decimal('-50.00') == Decimal('-50.00')
        assert bsi.parse_decimal('(75.00)') == Decimal('-75.00')
        assert bsi.parse_decimal('50.00-') == Decimal('-50.00')
        assert bsi.parse_decimal('1.234,56') == Decimal('1234.56')  # euro

    def test_parse_decimal_invalid(self):
        import decimal
        with pytest.raises(decimal.InvalidOperation):
            bsi.parse_decimal('abc')

    def test_parse_date_common_formats(self):
        assert bsi.parse_date('2024-03-15') == date(2024, 3, 15)
        assert bsi.parse_date('15/03/2024') == date(2024, 3, 15)
        assert bsi.parse_date('bad') is None

    def test_parse_date_explicit_format(self):
        assert bsi.parse_date('03-15-2024', '%m-%d-%Y') == date(2024, 3, 15)


class TestPreview:
    def test_preview_headers_and_rows(self):
        csv = b"Date,Description,Amount\n2024-01-01,Coffee,-4.50\n2024-01-02,Salary,2000\n"
        result = bsi.preview(csv)
        assert result['headers'] == ['Date', 'Description', 'Amount']
        assert len(result['rows']) == 2
        assert result['rows'][0]['Description'] == 'Coffee'

    def test_preview_semicolon_delimiter(self):
        csv = b"Date;Amount\n2024-01-01;-4.50\n"
        result = bsi.preview(csv)
        assert result['delimiter'] == ';'
        assert result['headers'] == ['Date', 'Amount']


@pytest.mark.django_db
class TestImport:
    CSV = (
        b"Date,Description,Amount\n"
        b"2024-01-01,Coffee shop,-4.50\n"
        b"2024-01-03,Salary,2000.00\n"
        b"2024-01-05,Groceries,-120.00\n"
    )

    def _mapping(self, **over):
        m = {
            'date_column': 'Date',
            'description_column': 'Description',
            'amount_column': 'Amount',
            'sign_rule': 'negative_expense',
        }
        m.update(over)
        return m

    def test_negative_expense_rule_splits_income_and_expense(self, test_user):
        result = bsi.import_bank_statement(test_user, self.CSV, self._mapping())
        assert result['expense_added'] == 2
        assert result['income_added'] == 1
        # Amounts stored positive
        exp = ExpenseEntry.objects.filter(user=test_user).order_by('date')
        assert exp[0].amount == Decimal('4.50')
        inc = IncomeEntry.objects.get(user=test_user)
        assert inc.amount == Decimal('2000.00')

    def test_dedup_skips_second_run(self, test_user):
        bsi.import_bank_statement(test_user, self.CSV, self._mapping())
        second = bsi.import_bank_statement(test_user, self.CSV, self._mapping())
        assert second['expense_added'] == 0
        assert second['income_added'] == 0
        assert second['skipped_duplicates'] == 3
        assert ExpenseEntry.objects.filter(user=test_user).count() == 2

    def test_all_expense_rule(self, test_user):
        result = bsi.import_bank_statement(
            test_user, self.CSV, self._mapping(sign_rule='all_expense')
        )
        assert result['expense_added'] == 3
        assert result['income_added'] == 0

    def test_invalid_rows_are_counted_not_fatal(self, test_user):
        csv = (
            b"Date,Description,Amount\n"
            b"not-a-date,X,-4.50\n"
            b"2024-01-03,Y,notnum\n"
            b"2024-01-05,Z,-10.00\n"
        )
        result = bsi.import_bank_statement(test_user, csv, self._mapping())
        assert result['expense_added'] == 1
        assert result['skipped_invalid'] == 2

    def test_currency_defaults_to_user_base(self, test_user):
        # test_user base currency is USD
        bsi.import_bank_statement(test_user, self.CSV, self._mapping())
        assert ExpenseEntry.objects.filter(user=test_user, currency='USD').count() == 2

    def test_category_and_source_created(self, test_user):
        bsi.import_bank_statement(
            test_user, self.CSV,
            self._mapping(expense_category='Bank', income_source='Payroll'),
        )
        from core.models import ExpenseCategory, IncomeSource
        assert ExpenseCategory.objects.filter(user=test_user, name='Bank').exists()
        assert IncomeSource.objects.filter(user=test_user, name='Payroll').exists()
