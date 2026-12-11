"""Inspect derived balances from existing records without modifying them."""

from collections import Counter
from decimal import Decimal
import json

from django.core.management.base import BaseCommand
from django.test.utils import override_settings

from core.models import Asset, Debt, ReportSnapshot
from core.services.currency_exchange import ExchangeRateUnavailable, sum_in_currency, user_currency
from core.services.reporting import report_values


class Command(BaseCommand):
    help = 'Preview financial reconciliation using stored exchange rates and original records.'

    def add_arguments(self, parser):
        parser.add_argument('--details', action='store_true', help='Include differences by record ID.')

    @override_settings(FINANCE_FX_ALLOW_LIVE=False)
    def handle(self, **options):
        counts = Counter()

        def record(kind, record_id, status, **data):
            counts[f'{kind}_{status}'] += 1
            if options['details']:
                self.stdout.write(json.dumps({'kind': kind, 'id': record_id, 'status': status, **data}, default=str))

        for debt in Debt.objects.iterator():
            if debt.opening_balance is None:
                record('debt', debt.pk, 'opening_balance_unavailable')
                continue
            balance = max(Decimal('0'), debt.opening_balance - debt.total_paid)
            record('debt', debt.pk, 'matches' if balance == debt.remaining_amount else 'needs_review',
                   currency=debt.currency, stored=debt.remaining_amount, calculated=balance)

        for asset in Asset.objects.iterator():
            if not asset.maintenances.exists():
                continue
            try:
                cost = sum_in_currency(asset.maintenances.values_list('cost', 'currency', 'maintenance_date'),
                                       asset.currency).quantize(Decimal('0.01'))
            except ExchangeRateUnavailable as exc:
                record('asset', asset.pk, 'rate_unavailable', reason=str(exc))
                continue
            record('asset', asset.pk, 'matches' if cost == asset.total_maintenance_cost else 'needs_review',
                   currency=asset.currency, stored=asset.total_maintenance_cost, calculated=cost)

        for report in ReportSnapshot.objects.select_related('user').iterator():
            if report.snapshot_details:
                record('report', report.pk, 'has_versioned_snapshot')
                continue
            if report.base_currency != user_currency(report.user):
                record('report', report.pk, 'legacy_currency_differs', currency=report.base_currency)
                continue
            try:
                values = report_values(report.user, report.period_start, report.period_end)
            except ExchangeRateUnavailable as exc:
                record('report', report.pk, 'rate_unavailable', reason=str(exc))
                continue
            fields = ('total_income', 'total_expense', 'net_balance')
            stored = {field: getattr(report, field) for field in fields}
            calculated = {field: values[field] for field in fields}
            record('report', report.pk, 'matches' if stored == calculated else 'needs_review',
                   currency=report.base_currency, stored=stored, calculated=calculated)
        self.stdout.write(json.dumps(dict(counts), sort_keys=True))
