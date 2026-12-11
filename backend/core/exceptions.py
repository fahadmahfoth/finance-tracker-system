from rest_framework.exceptions import APIException
from rest_framework import status


class CurrencyConversionError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Error converting currency'
    default_code = 'currency_conversion_error'


class InvalidDateRangeError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Invalid date range'
    default_code = 'invalid_date_range'


class BudgetExceededError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Budget exceeded'
    default_code = 'budget_exceeded'


class InsufficientDataError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Insufficient data for analysis'
    default_code = 'insufficient_data'



def finance_exception_handler(exc, context):
    from rest_framework.views import exception_handler
    from .services.currency_exchange import ExchangeRateUnavailable

    if isinstance(exc, ExchangeRateUnavailable):
        from rest_framework.response import Response

        return Response({
            'detail': str(exc),
            'code': 'exchange_rate_unavailable',
            'from_currency': exc.from_currency,
            'to_currency': exc.to_currency,
            'rate_date': exc.exchange_date,
        }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
    return exception_handler(exc, context)
