import logging
import requests
from decimal import Decimal
from datetime import date, timedelta
from collections import defaultdict
from django.utils import timezone
from django.conf import settings
from ..models import CurrencyExchangeRate

logger = logging.getLogger(__name__)


# Free API for currency exchange (can be replaced with paid API for production)
EXCHANGE_API_URL = "https://api.exchangerate-api.com/v4/latest/{}"


class ExchangeRateUnavailable(Exception):
    """Raised when no exchange rate can be found for a currency pair.

    Previously the code silently fell back to a 1:1 rate, which caused amounts
    in different currencies to be added together as if equal (e.g. 1,000,000 IQD
    counted as 1,000,000 USD). Callers should handle this explicitly rather than
    reporting a corrupted total.
    """

    def __init__(self, from_currency, to_currency, exchange_date=None):
        self.from_currency = from_currency
        self.to_currency = to_currency
        self.exchange_date = exchange_date
        super().__init__(
            f"No exchange rate available for {from_currency}->{to_currency}"
            + (f" on {exchange_date}" if exchange_date else "")
        )


def _most_recent_rate(from_currency, to_currency, exchange_date):
    max_age = getattr(settings, 'FINANCE_FX_MAX_AGE_DAYS', 14)
    return CurrencyExchangeRate.objects.filter(
        from_currency=from_currency,
        to_currency=to_currency,
        date__range=(exchange_date - timedelta(days=max_age), exchange_date),
        rate__gt=0,
    ).order_by('-date').first()


def get_exchange_rate(from_currency, to_currency, exchange_date=None):
    """Resolve a positive rate as of the requested date, using the newest direction."""
    if from_currency == to_currency:
        return Decimal('1')

    today = timezone.now().date()
    exchange_date = exchange_date or today
    direct = _most_recent_rate(from_currency, to_currency, exchange_date)
    if direct and direct.date == exchange_date:
        return direct.rate

    inverse = _most_recent_rate(to_currency, from_currency, exchange_date)
    if inverse and (not direct or inverse.date > direct.date):
        return Decimal('1') / inverse.rate
    if direct:
        return direct.rate

    # The provider's endpoint returns the latest rate, so only request it for today.
    if exchange_date == today and getattr(settings, 'FINANCE_FX_ALLOW_LIVE', True):
        rate = fetch_exchange_rate_from_api(from_currency, to_currency)
        if rate and rate.is_finite() and rate > 0:
            quote, _ = CurrencyExchangeRate.objects.get_or_create(
                from_currency=from_currency,
                to_currency=to_currency,
                date=today,
                defaults={'rate': rate, 'source': 'latest_api'},
            )
            return quote.rate

    raise ExchangeRateUnavailable(from_currency, to_currency, exchange_date)


def fetch_exchange_rate_from_api(from_currency, to_currency):
    """Fetch exchange rate from external API"""
    try:
        response = requests.get(EXCHANGE_API_URL.format(from_currency), timeout=5)
        if response.status_code == 200:
            data = response.json()
            rates = data.get('rates', {})
            if to_currency in rates:
                rate = Decimal(str(rates[to_currency]))
                return rate if rate.is_finite() and rate > 0 else None
    except Exception as e:
        logger.warning("Exchange rate provider failed: %s", e)
    
    return None


def convert_amount(amount, from_currency, to_currency, exchange_date=None):
    """Convert amount from one currency to another"""
    amount = Decimal(str(amount))
    if from_currency == to_currency or not amount:
        return amount

    rate = get_exchange_rate(from_currency, to_currency, exchange_date)
    return amount * rate


def user_currency(user):
    return getattr(getattr(user, 'preferences', None), 'default_currency', None) or 'USD'


def convert_to_base_currency(amount, from_currency, user, exchange_date=None):
    """Convert amount to user's base currency."""
    return convert_amount(amount, from_currency, user_currency(user), exchange_date)


def sum_in_currency(rows, target_currency):
    """Sum (amount, currency, date) rows while resolving each quote once."""
    totals = defaultdict(Decimal)
    for amount, currency, on in rows:
        totals[currency, on] += Decimal(str(amount))
    return sum(
        (convert_amount(total, currency, target_currency, on)
         for (currency, on), total in totals.items()),
        Decimal('0'),
    )


def convert_amounts_batch(amounts_with_currencies, user, exchange_date=None):
    """
    Convert many amounts to the user's base currency efficiently.

    Parameters
    ----------
    amounts_with_currencies : list of (amount, from_currency)
    user : User instance (for base currency preference)
    exchange_date : date, optional — date used for rate lookup (defaults to today)

    Returns
    -------
    list of Decimal — converted amounts in base currency, same order as input.

    Groups inputs by (from_currency, exchange_date) so each distinct rate is
    looked up only once, eliminating the N+1 DB-query problem when converting
    hundreds of entries inside analytics loops.
    """
    base_currency = user_currency(user)

    if exchange_date is None:
        exchange_date = timezone.now().date()

    output = [None] * len(amounts_with_currencies)
    groups = defaultdict(list)  # from_currency -> [(index, amount)]

    for idx, (amount, from_currency) in enumerate(amounts_with_currencies):
        if from_currency == base_currency:
            output[idx] = Decimal(str(amount))
        else:
            groups[from_currency].append((idx, Decimal(str(amount))))

    # Look up each distinct currency rate exactly once
    for from_currency, items in groups.items():
        rate = get_exchange_rate(from_currency, base_currency, exchange_date)
        for idx, amount in items:
            output[idx] = amount * rate

    return output


def update_exchange_rates():
    """Update all exchange rates from API (to be called periodically)"""
    currencies = ['USD', 'EUR', 'SAR', 'AED', 'EGP', 'IQD']
    today = timezone.now().date()
    
    for from_curr in currencies:
        for to_curr in currencies:
            if from_curr != to_curr:
                # Check if rate already exists for today
                existing = CurrencyExchangeRate.objects.filter(
                    from_currency=from_curr,
                    to_currency=to_curr,
                    date=today
                ).exists()
                
                if not existing:
                    rate = fetch_exchange_rate_from_api(from_curr, to_curr)
                    if rate:
                        CurrencyExchangeRate.objects.get_or_create(
                            from_currency=from_curr,
                            to_currency=to_curr,
                            date=today,
                            defaults={'rate': rate, 'source': 'latest_api'},
                        )
    
    return True

