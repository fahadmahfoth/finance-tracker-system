"""
Unit tests for custom exceptions
"""
import pytest
from rest_framework import status

from core.exceptions import (
    CurrencyConversionError,
    InvalidDateRangeError,
    BudgetExceededError,
    InsufficientDataError
)


class TestCustomExceptions:
    """Test custom exception classes"""
    
    def test_currency_conversion_error(self):
        """Test CurrencyConversionError exception"""
        error = CurrencyConversionError()
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.default_detail == 'Error converting currency'
        assert error.default_code == 'currency_conversion_error'
    
    def test_currency_conversion_error_with_detail(self):
        """Test CurrencyConversionError with custom detail"""
        error = CurrencyConversionError(detail='Custom error message')
        assert error.detail == 'Custom error message'
        assert error.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_invalid_date_range_error(self):
        """Test InvalidDateRangeError exception"""
        error = InvalidDateRangeError()
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.default_detail == 'Invalid date range'
        assert error.default_code == 'invalid_date_range'
    
    def test_budget_exceeded_error(self):
        """Test BudgetExceededError exception"""
        error = BudgetExceededError()
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.default_detail == 'Budget exceeded'
        assert error.default_code == 'budget_exceeded'
    
    def test_insufficient_data_error(self):
        """Test InsufficientDataError exception"""
        error = InsufficientDataError()
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.default_detail == 'Insufficient data for analysis'
        assert error.default_code == 'insufficient_data'
    
    def test_exception_raising(self):
        """Test that exceptions can be raised"""
        with pytest.raises(CurrencyConversionError):
            raise CurrencyConversionError('Test error')
        
        with pytest.raises(InvalidDateRangeError):
            raise InvalidDateRangeError('Invalid range')
        
        with pytest.raises(BudgetExceededError):
            raise BudgetExceededError('Budget exceeded')
        
        with pytest.raises(InsufficientDataError):
            raise InsufficientDataError('Not enough data')

