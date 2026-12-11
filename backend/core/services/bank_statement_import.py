"""
Bank-statement CSV import.

Unlike ``import_service`` (which round-trips the app's own export format), this
imports an arbitrary bank/credit-card CSV: the user maps their columns (date,
description, amount) onto our fields, and rows become IncomeEntry/ExpenseEntry
records. Amounts are stored positive (the model enforces >= 0); a sign rule
decides whether each row is income or an expense.
"""
import csv
import io
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction

from core.models import (
    IncomeSource, IncomeEntry, ExpenseCategory, ExpenseEntry,
)

# Date formats tried (in order) when the user doesn't pin one.
DATE_FORMATS = [
    '%Y-%m-%d', '%Y/%m/%d', '%d/%m/%Y', '%m/%d/%Y',
    '%d-%m-%Y', '%m-%d-%Y', '%d.%m.%Y', '%d %b %Y', '%d %B %Y',
    '%b %d, %Y', '%B %d, %Y', '%Y-%m-%dT%H:%M:%S',
]

SIGN_RULES = {
    'negative_expense',  # negative amount -> expense, positive -> income
    'positive_expense',  # positive amount -> expense, negative -> income
    'all_expense',       # every row is an expense
    'all_income',        # every row is income
}

MAX_PREVIEW_ROWS = 15


def _decode(file_content: bytes) -> str:
    """Decode bytes to text, tolerating a UTF-8 BOM and latin-1 fallback."""
    for encoding in ('utf-8-sig', 'utf-8', 'latin-1'):
        try:
            return file_content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_content.decode('utf-8', errors='replace')


def _sniff_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=',;\t|').delimiter
    except csv.Error:
        # Fall back to the most common separator present.
        for d in (',', ';', '\t', '|'):
            if d in sample:
                return d
        return ','


def parse_decimal(value) -> Decimal:
    """Parse a possibly-formatted money string into a Decimal.

    Handles thousands separators, currency symbols, and parentheses/trailing
    minus for negatives. Raises InvalidOperation if there is no number.
    """
    if value is None:
        raise InvalidOperation('empty')
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))

    s = str(value).strip().translate(str.maketrans(
        '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬٫−',
        '01234567890123456789,.-',
    ))
    if not s:
        raise InvalidOperation('empty')

    negative = False
    if s.startswith('(') and s.endswith(')'):
        negative = True
        s = s[1:-1]
    if s.endswith('-'):  # trailing-minus style (e.g. "50.00-")
        negative = True
        s = s[:-1]
    if s.startswith('-'):
        negative = True

    has_dot = '.' in s
    has_comma = ',' in s
    if has_dot and has_comma:
        if s.rfind('.') > s.rfind(','):
            s = s.replace(',', '')            # comma = thousands
        else:
            s = s.replace('.', '').replace(',', '.')  # euro style
    elif has_comma:
        parts = s.split(',')
        if len(parts) == 2 and len(parts[1]) != 3:
            s = s.replace(',', '.')           # decimal comma
        else:
            s = s.replace(',', '')            # thousands

    s = re.sub(r'[^0-9.]', '', s)
    if not s or s == '.':
        raise InvalidOperation('no digits')

    result = Decimal(s)
    return -result if negative else result


def parse_date(value, date_format: str = None):
    """Parse a date string using the given format, else try common formats."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    formats = [date_format] if date_format else DATE_FORMATS
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def preview(file_content: bytes, max_rows: int = MAX_PREVIEW_ROWS) -> dict:
    """Return detected delimiter, headers, and the first few rows for mapping."""
    text = _decode(file_content)
    if not text.strip():
        return {'headers': [], 'rows': [], 'delimiter': ',', 'total_sampled': 0}

    delimiter = _sniff_delimiter(text[:4096])
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = []
    headers = []
    for i, row in enumerate(reader):
        if i == 0:
            headers = [h.strip() for h in row]
            continue
        if len(rows) >= max_rows:
            break
        # Pad/trim to header length and pair into a dict.
        padded = (row + [''] * len(headers))[:len(headers)]
        rows.append(dict(zip(headers, padded)))

    return {
        'headers': headers,
        'rows': rows,
        'delimiter': delimiter,
        'total_sampled': len(rows),
    }


def _classify(amount: Decimal, sign_rule: str) -> str:
    """Return 'income' or 'expense' for a signed amount under the sign rule."""
    if sign_rule == 'all_expense':
        return 'expense'
    if sign_rule == 'all_income':
        return 'income'
    if sign_rule == 'positive_expense':
        return 'expense' if amount >= 0 else 'income'
    # default: negative_expense
    return 'expense' if amount < 0 else 'income'


def import_bank_statement(user, file_content: bytes, mapping: dict) -> dict:
    """Create income/expense entries from a mapped bank-statement CSV.

    ``mapping`` keys:
      date_column, description_column, amount_column  (required, header names)
      sign_rule        : one of SIGN_RULES (default 'negative_expense')
      date_format      : optional strptime format
      currency         : 3-letter code (default from user prefs / 'USD')
      expense_category : category name to file expenses under (get_or_create)
      income_source    : income source name (get_or_create)
      skip_duplicates  : bool (default True) - skip rows matching existing entries
    """
    result = {
        'income_added': 0,
        'expense_added': 0,
        'skipped_duplicates': 0,
        'skipped_invalid': 0,
        'errors': [],
    }

    date_col = mapping.get('date_column')
    desc_col = mapping.get('description_column')
    amount_col = mapping.get('amount_column')
    if not (date_col and amount_col):
        result['errors'].append('date_column and amount_column are required')
        return result

    sign_rule = mapping.get('sign_rule', 'negative_expense')
    if sign_rule not in SIGN_RULES:
        sign_rule = 'negative_expense'
    date_format = mapping.get('date_format') or None
    skip_duplicates = mapping.get('skip_duplicates', True)

    try:
        currency = user.preferences.default_currency
    except Exception:
        currency = 'USD'
    currency = (mapping.get('currency') or currency or 'USD')[:3]

    text = _decode(file_content)
    delimiter = _sniff_delimiter(text[:4096])
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    with transaction.atomic():
        category = ExpenseCategory.objects.get_or_create(
            user=user,
            name=mapping.get('expense_category') or 'Imported',
            defaults={'type': 'variable'},
        )[0]
        source = IncomeSource.objects.get_or_create(
            user=user,
            name=mapping.get('income_source') or 'Imported',
            defaults={'type': 'other', 'currency': currency},
        )[0]

        for line_no, row in enumerate(reader, start=2):  # header is line 1
            raw_amount = row.get(amount_col, '')
            raw_date = row.get(date_col, '')
            description = (row.get(desc_col, '') if desc_col else '').strip()

            entry_date = parse_date(raw_date, date_format)
            if entry_date is None:
                result['skipped_invalid'] += 1
                if len(result['errors']) < 20:
                    result['errors'].append(f'Row {line_no}: unparseable date "{raw_date}"')
                continue
            try:
                amount = parse_decimal(raw_amount)
            except InvalidOperation:
                result['skipped_invalid'] += 1
                if len(result['errors']) < 20:
                    result['errors'].append(f'Row {line_no}: unparseable amount "{raw_amount}"')
                continue

            if amount == 0:
                result['skipped_invalid'] += 1
                continue

            kind = _classify(amount, sign_rule)
            abs_amount = abs(amount)

            if skip_duplicates:
                model = ExpenseEntry if kind == 'expense' else IncomeEntry
                dup = model.objects.filter(
                    user=user, date=entry_date, amount=abs_amount,
                    currency=currency, notes=description,
                ).exists()
                if dup:
                    result['skipped_duplicates'] += 1
                    continue

            if kind == 'expense':
                ExpenseEntry.objects.create(
                    user=user, category=category, amount=abs_amount,
                    date=entry_date, currency=currency, notes=description,
                )
                result['expense_added'] += 1
            else:
                IncomeEntry.objects.create(
                    user=user, source=source, amount=abs_amount,
                    date=entry_date, currency=currency, notes=description,
                )
                result['income_added'] += 1

    return result
