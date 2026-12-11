# Test Suite Documentation

## Overview

This test suite provides comprehensive testing for the Finance Tracker System, including unit tests, integration tests, E2E tests, and performance tests.

## Structure

```
core/tests/
├── __init__.py
├── test_models.py              # Unit tests for Models
├── test_serializers.py         # Unit tests for Serializers
├── services/                   # Service tests
│   ├── test_analytics.py
│   ├── test_currency_exchange.py
│   ├── test_predictive_analytics.py
│   ├── test_notifications.py
│   └── test_insights.py
├── integration/                # Integration tests
│   ├── test_api.py
│   └── test_business_logic.py
├── e2e/                        # End-to-end tests
│   ├── test_5_year_journey.py
│   ├── data_generator.py
│   └── scenarios.py
├── performance/                # Performance tests
│   ├── test_load.py
│   └── test_stress.py
├── fixtures/                   # Test fixtures
│   └── factories.py
└── utils.py                    # Test utilities
```

## Running Tests

### Install Dependencies

```bash
cd backend
pip install -r requirements-test.txt
```

### Run All Tests

```bash
pytest
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest core/tests/test_models.py core/tests/test_serializers.py

# Service tests
pytest core/tests/services/

# Integration tests
pytest core/tests/integration/

# E2E tests
pytest core/tests/e2e/

# Performance tests
pytest core/tests/performance/
```

### Run with Coverage

```bash
pytest --cov=core --cov-report=html --cov-report=term-missing
```

Coverage report will be generated in `htmlcov/index.html`

## Test Categories

### 1. Unit Tests

- **Models**: Test model properties, validations, relationships
- **Serializers**: Test serialization/deserialization, validation
- **Services**: Test business logic in service modules

### 2. Integration Tests

- **API Tests**: Test all API endpoints, authentication, CRUD operations
- **Business Logic**: Test complex calculations and workflows

### 3. E2E Tests

- **5-Year Journey**: Complete simulation of user journey over 5 years
- **Scenarios**: Different user types and financial situations

### 4. Performance Tests

- **Load Tests**: Test system with large datasets
- **Stress Tests**: Test system limits and edge cases

## 5-Year Journey Test

The E2E test simulates a complete user journey:

- **Year 1**: Struggles - Low income, high expenses, failed goals
- **Year 2**: Improvement - Gradual income increase, better expense control
- **Year 3**: Stability - Consistent income, organized expenses
- **Year 4**: Growth - Higher income, projects, investments
- **Year 5**: Success - Major achievements, multiple income sources

## Test Data Generation

The `FiveYearDataGenerator` class generates realistic financial data:
- Income entries with varying amounts
- Expense entries across categories
- Goals with different outcomes
- Budgets with varying success rates
- Projects and invoices
- Reports and notifications

## Coverage Goals

- Target: 80%+ code coverage
- Current focus: All critical paths and business logic

## Continuous Integration

Tests should be run:
- Before every commit
- In CI/CD pipeline
- Before deployment

