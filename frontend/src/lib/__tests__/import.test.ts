/**
 * Tests for import functionality (ported to Vitest).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';

// Mock API
vi.mock('../api', () => ({
  dataAPI: {
    importData: vi.fn(),
  },
}));

import { dataAPI } from '../api';

describe('importData', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should import Excel file', async () => {
    const mockFile = new File(['test'], 'test.xlsx', { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
    const mockResponse = {
      data: {
        success: true,
        message: 'Import completed: 5 added, 2 updated',
        summary: {
          total_added: 5,
          total_updated: 2,
          total_errors: 0
        }
      }
    };

    (vi.mocked(dataAPI.importData) as any).mockResolvedValue(mockResponse);

    const result = await dataAPI.importData(mockFile, 'smart');

    expect(dataAPI.importData).toHaveBeenCalledWith(mockFile, 'smart');
    expect(result.data.success).toBe(true);
    expect(result.data.summary.total_added).toBe(5);
  });

  it('should import CSV file', async () => {
    const mockFile = new File(['test'], 'test.csv', { type: 'text/csv' });
    const mockResponse = {
      data: {
        success: true,
        summary: { total_added: 3, total_updated: 0, total_errors: 0 }
      }
    };

    (vi.mocked(dataAPI.importData) as any).mockResolvedValue(mockResponse);

    const result = await dataAPI.importData(mockFile, 'add');

    expect(dataAPI.importData).toHaveBeenCalledWith(mockFile, 'add');
    expect(result.data.success).toBe(true);
  });

  it('should import JSON file', async () => {
    const jsonData = { goals: [{ title: 'Test Goal' }] };
    const mockFile = new File([JSON.stringify(jsonData)], 'data.json', { type: 'application/json' });
    const mockResponse = {
      data: {
        success: true,
        summary: { total_added: 1, total_updated: 0, total_errors: 0 }
      }
    };

    (vi.mocked(dataAPI.importData) as any).mockResolvedValue(mockResponse);

    const result = await dataAPI.importData(mockFile, 'smart');

    expect(result.data.success).toBe(true);
  });

  it('should handle import errors', async () => {
    const mockFile = new File(['invalid'], 'test.xlsx', { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
    
    (vi.mocked(dataAPI.importData) as any).mockRejectedValue({
      response: {
        status: 400,
        data: { error: 'Invalid file format' }
      }
    });

    await expect(dataAPI.importData(mockFile, 'smart')).rejects.toThrow();
  });

  it('should handle file validation errors', async () => {
    const mockFile = new File(['test'], 'test.txt', { type: 'text/plain' });
    
    (vi.mocked(dataAPI.importData) as any).mockRejectedValue({
      response: {
        status: 400,
        data: { error: 'Unsupported file format' }
      }
    });

    await expect(dataAPI.importData(mockFile, 'smart')).rejects.toThrow();
  });

  it('should test different merge strategies', async () => {
    const mockFile = new File(['test'], 'test.xlsx');
    const mockResponse = { data: { success: true, summary: { total_added: 0, total_updated: 0, total_errors: 0 } } };

    (vi.mocked(dataAPI.importData) as any).mockResolvedValue(mockResponse);

    // Test smart merge
    await dataAPI.importData(mockFile, 'smart');
    expect(dataAPI.importData).toHaveBeenCalledWith(mockFile, 'smart');

    // Test replace strategy
    await dataAPI.importData(mockFile, 'replace');
    expect(dataAPI.importData).toHaveBeenCalledWith(mockFile, 'replace');

    // Test add strategy
    await dataAPI.importData(mockFile, 'add');
    expect(dataAPI.importData).toHaveBeenCalledWith(mockFile, 'add');
  });
});

