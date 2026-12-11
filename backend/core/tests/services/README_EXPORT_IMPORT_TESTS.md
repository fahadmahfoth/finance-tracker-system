# Export/Import System Tests

## Overview
This directory contains comprehensive tests for the export and import functionality.

## Test Files

### `test_export_service.py`
Unit tests for `ExportService`:
- `test_export_to_excel_all_data_types` - Test Excel export with all data types
- `test_export_to_excel_with_date_range` - Test Excel export with date filters
- `test_export_to_excel_empty_data` - Test export when user has no data
- `test_export_to_excel_validation_error` - Test validation errors
- `test_export_to_csv_all_data_types` - Test CSV export
- `test_export_to_csv_separate_files` - Test CSV with separate files
- `test_export_to_json_all_data_types` - Test JSON export
- `test_export_to_json_date_range` - Test JSON with date range
- `test_export_performance_large_dataset` - Performance test with 100+ entries

### `test_import_service.py`
Unit tests for `ImportService`:
- `test_import_from_excel_smart_merge` - Test smart merge strategy
- `test_import_from_excel_replace_strategy` - Test replace strategy
- `test_import_from_excel_add_strategy` - Test add strategy
- `test_import_from_excel_duplicate_handling` - Test duplicate handling
- `test_import_from_csv_smart_merge` - Test CSV import
- `test_import_from_json_smart_merge` - Test JSON import
- `test_import_invalid_data_handling` - Test invalid data handling
- `test_import_missing_foreign_keys` - Test missing FK handling
- `test_import_performance_large_file` - Performance test with 100+ rows

## Running Tests

```bash
# Run all export/import tests
python manage.py test core.tests.services.test_export_service
python manage.py test core.tests.services.test_import_service

# Run specific test
python manage.py test core.tests.services.test_export_service.ExportServiceTestCase.test_export_to_excel_all_data_types

# Run with coverage
coverage run --source='.' manage.py test core.tests.services.test_export_service
coverage report
```

## Integration Tests

See `../integration/test_export_import.py` for integration tests that test the full export/import cycle.

## API Tests

See `../integration/test_api.py` for API endpoint tests (TestExportAPI, TestImportAPI).

