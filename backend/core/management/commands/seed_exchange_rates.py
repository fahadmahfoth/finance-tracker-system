"""
Seed a baseline currency-exchange-rate matrix for the 6 supported currencies.

Without stored rates, ``get_exchange_rate`` now raises ``ExchangeRateUnavailable``
(it no longer silently uses a 1:1 rate). Run this once for dev/demo, or from the
periodic task, so multi-currency aggregation works. Rates are approximate and
intended for development; production should use live rates from the API.
"""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import CurrencyExchangeRate

# Approximate value of 1 unit of each currency in USD (dev defaults).
USD_PER_UNIT = {
    'USD': Decimal('1'),
    'EUR': Decimal('1.08'),
    'SAR': Decimal('0.2667'),
    'AED': Decimal('0.2723'),
    'EGP': Decimal('0.0205'),
    'IQD': Decimal('0.000763'),
}


class Command(BaseCommand):
    help = "Seed a baseline exchange-rate matrix for the 6 supported currencies"

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            help="ISO date to seed rates for (default: today)",
            default=None,
        )
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help="Update rate even if a row already exists for the date",
        )

    def handle(self, *args, **options):
        if options['date']:
            from datetime import date
            seed_date = date.fromisoformat(options['date'])
        else:
            seed_date = timezone.now().date()

        currencies = list(USD_PER_UNIT.keys())
        created, updated, skipped = 0, 0, 0

        for frm in currencies:
            for to in currencies:
                if frm == to:
                    continue
                # rate = how many `to` units per 1 `frm` unit
                rate = (USD_PER_UNIT[frm] / USD_PER_UNIT[to]).quantize(Decimal('0.000000000001'))
                obj, was_created = CurrencyExchangeRate.objects.get_or_create(
                    from_currency=frm,
                    to_currency=to,
                    date=seed_date,
                    defaults={'rate': rate, 'source': 'demo'},
                )
                if was_created:
                    created += 1
                elif options['overwrite']:
                    obj.rate = rate
                    obj.source = 'demo'
                    obj.save(update_fields=['rate', 'source'])
                    updated += 1
                else:
                    skipped += 1

        self.stdout.write(self.style.SUCCESS(
            f"Exchange rates for {seed_date}: {created} created, "
            f"{updated} updated, {skipped} skipped."
        ))
