'use client';

import { useState } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';

interface FilterOption {
  value: string;
  label: string;
}

interface FilterBarProps {
  filters: {
    search?: {
      placeholder?: string;
      value: string;
      onChange: (value: string) => void;
    };
    select?: Array<{
      name: string;
      label: string;
      options: FilterOption[];
      value: string;
      onChange: (value: string) => void;
    }>;
    dateRange?: {
      startDate: string;
      endDate: string;
      onStartDateChange: (value: string) => void;
      onEndDateChange: (value: string) => void;
    };
    numberRange?: Array<{
      name: string;
      label: string;
      min: number;
      max: number;
      value: { min?: number; max?: number };
      onChange: (value: { min?: number; max?: number }) => void;
    }>;
  };
  onReset?: () => void;
}

export default function FilterBar({ filters, onReset }: FilterBarProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const { t } = useLanguage();

  const hasFilters = filters.search || filters.select?.length || filters.dateRange || filters.numberRange?.length;

  if (!hasFilters) {
    return null;
  }

  return (
    <div className="bg-white p-4 rounded-lg shadow mb-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">{t('common.filters')}</h3>
        <div className="flex gap-2">
          {onReset && (
            <button
              onClick={onReset}
              className="text-sm text-gray-600 hover:text-gray-800"
            >
              {t('common.reset')}
            </button>
          )}
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            {isExpanded ? t('common.collapse') : t('common.expand')}
          </button>
        </div>
      </div>

      <div className={`space-y-4 ${isExpanded ? 'block' : 'hidden md:block'}`}>
        {/* Search Filter */}
        {filters.search && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('common.search')}
            </label>
            <input
              type="text"
              placeholder={filters.search.placeholder || `${t('common.search')}...`}
              value={filters.search.value}
              onChange={(e) => filters.search!.onChange(e.target.value)}
              className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        )}

        {/* Select Filters */}
        {filters.select && filters.select.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filters.select.map((filter) => (
              <div key={filter.name}>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {filter.label}
                </label>
                <select
                  value={filter.value}
                  onChange={(e) => filter.onChange(e.target.value)}
                  className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">{t('common.all')}</option>
                  {filter.options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>
        )}

        {/* Date Range Filter */}
        {filters.dateRange && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('common.start_date')}
              </label>
              <input
                type="date"
                value={filters.dateRange.startDate}
                onChange={(e) => filters.dateRange!.onStartDateChange(e.target.value)}
                className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('common.end_date')}
              </label>
              <input
                type="date"
                value={filters.dateRange.endDate}
                onChange={(e) => filters.dateRange!.onEndDateChange(e.target.value)}
                className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        )}

        {/* Number Range Filters */}
        {filters.numberRange && filters.numberRange.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filters.numberRange.map((filter) => (
              <div key={filter.name}>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {filter.label}
                </label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder={t('common.min')}
                    min={filter.min}
                    max={filter.max}
                    value={filter.value.min || ''}
                    onChange={(e) =>
                      filter.onChange({
                        ...filter.value,
                        min: e.target.value ? parseFloat(e.target.value) : undefined,
                      })
                    }
                    className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <input
                    type="number"
                    placeholder={t('common.max')}
                    min={filter.min}
                    max={filter.max}
                    value={filter.value.max || ''}
                    onChange={(e) =>
                      filter.onChange({
                        ...filter.value,
                        max: e.target.value ? parseFloat(e.target.value) : undefined,
                      })
                    }
                    className="w-full border rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

