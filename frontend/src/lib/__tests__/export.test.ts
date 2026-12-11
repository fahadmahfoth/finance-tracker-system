/**
 * Tests for export functionality (ported to Vitest).
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';

// Mock API (vi.mock is hoisted; it also intercepts the dynamic import in export.ts)
vi.mock('../api', () => ({
  dataAPI: {
    exportAdvanced: vi.fn(),
  },
}));

import { exportAdvancedData } from '../export';
import { dataAPI } from '../api';

describe('exportAdvancedData', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Mock localStorage
    Storage.prototype.getItem = vi.fn(() => 'mock-token');
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('should export data in Excel format', async () => {
    const mockBlob = new Blob(['test'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
    (vi.mocked(dataAPI.exportAdvanced) as any).mockResolvedValue({
      data: mockBlob,
      status: 200,
      headers: {
        'content-type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'content-disposition': 'attachment; filename="finance_export_20250101_120000.xlsx"'
      }
    });

    // Mock URL.createObjectURL and document.createElement
    globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock-url');
    globalThis.URL.revokeObjectURL = vi.fn();
    const mockClick = vi.fn();
    const mockAppendChild = vi.fn();
    const mockRemoveChild = vi.fn();
    document.createElement = vi.fn(() => ({
      click: mockClick,
      href: '',
      download: '',
    })) as any;
    document.body.appendChild = mockAppendChild;
    document.body.removeChild = mockRemoveChild;

    await exportAdvancedData({
      format: 'excel',
      include_goals: true,
      include_income: true,
    });

    expect(dataAPI.exportAdvanced).toHaveBeenCalledWith({
      format: 'excel',
      include_goals: true,
      include_income: true,
    });
    expect(mockClick).toHaveBeenCalled();
  });

  it('should export data in CSV format', async () => {
    const mockBlob = new Blob(['test'], { type: 'application/zip' });
    (vi.mocked(dataAPI.exportAdvanced) as any).mockResolvedValue({
      data: mockBlob,
      status: 200,
      headers: {
        'content-type': 'application/zip',
        'content-disposition': 'attachment; filename="finance_export_20250101_120000.zip"'
      }
    });

    globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock-url');
    globalThis.URL.revokeObjectURL = vi.fn();
    const mockClick = vi.fn();
    document.createElement = vi.fn(() => ({
      click: mockClick,
      href: '',
      download: '',
    })) as any;
    document.body.appendChild = vi.fn();
    document.body.removeChild = vi.fn();

    await exportAdvancedData({
      format: 'csv',
      include_expenses: true,
    });

    expect(dataAPI.exportAdvanced).toHaveBeenCalled();
  });

  it('should export data in JSON format', async () => {
    const mockBlob = new Blob(['{"goals":[]}'], { type: 'application/json' });
    (vi.mocked(dataAPI.exportAdvanced) as any).mockResolvedValue({
      data: mockBlob,
      status: 200,
      headers: {
        'content-type': 'application/json',
      }
    } as any);

    globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock-url');
    globalThis.URL.revokeObjectURL = vi.fn();
    const mockClick = vi.fn();
    document.createElement = vi.fn(() => ({
      click: mockClick,
      href: '',
      download: '',
    })) as any;
    document.body.appendChild = vi.fn();
    document.body.removeChild = vi.fn();

    await exportAdvancedData({
      format: 'json',
      include_goals: true,
    });

    expect(dataAPI.exportAdvanced).toHaveBeenCalled();
  });

  it('should handle export errors', async () => {
    (vi.mocked(dataAPI.exportAdvanced) as any).mockRejectedValue({
      response: {
        status: 404,
        statusText: 'Not Found',
        data: { error: 'Endpoint not found' }
      },
      config: {
        url: '/data/export/',
        baseURL: 'http://localhost:8000/api'
      }
    });

    await expect(exportAdvancedData({
      format: 'excel',
    })).rejects.toThrow('endpoint not found');
  });

  it('should handle authentication errors', async () => {
    const mockBlob = new Blob(['{"detail":"Authentication credentials were not provided."}'], 
      { type: 'application/json' });
    (vi.mocked(dataAPI.exportAdvanced) as any).mockRejectedValue({
      response: {
        status: 401,
        data: mockBlob
      },
      config: {
        url: '/data/export/',
        baseURL: 'http://localhost:8000/api'
      }
    });

    await expect(exportAdvancedData({
      format: 'excel',
    })).rejects.toThrow('Authentication required');
  });

  it('should handle network errors', async () => {
    (vi.mocked(dataAPI.exportAdvanced) as any).mockRejectedValue({
      code: 'ECONNREFUSED',
      message: 'Network Error'
    });

    await expect(exportAdvancedData({
      format: 'excel',
    })).rejects.toThrow();
  });

  it('should export with date range filters', async () => {
    const mockBlob = new Blob(['test'], { type: 'application/json' });
    (vi.mocked(dataAPI.exportAdvanced) as any).mockResolvedValue({
      data: mockBlob,
      status: 200,
      headers: { 'content-type': 'application/json' }
    } as any);

    globalThis.URL.createObjectURL = vi.fn(() => 'blob:mock-url');
    globalThis.URL.revokeObjectURL = vi.fn();
    document.createElement = vi.fn(() => ({
      click: vi.fn(),
      href: '',
      download: '',
    })) as any;
    document.body.appendChild = vi.fn();
    document.body.removeChild = vi.fn();

    await exportAdvancedData({
      format: 'json',
      include_goals: true,
      date_from: '2025-01-01',
      date_to: '2025-12-31',
    });

    expect(dataAPI.exportAdvanced).toHaveBeenCalledWith(
      expect.objectContaining({
        date_from: '2025-01-01',
        date_to: '2025-12-31',
      })
    );
  });
});

