import jsPDF from 'jspdf';
import { formatAmount } from './format';

export function exportReportToPDF(report: any, analysis: any) {
  const doc = new jsPDF();
  const currency = report.currency || 'USD';
  
  // Title
  doc.setFontSize(18);
  doc.text(report.title, 14, 20);
  
  // Period
  doc.setFontSize(12);
  doc.text(`Period: ${report.period_start} to ${report.period_end}`, 14, 30);
  
  // Summary
  doc.setFontSize(14);
  doc.text('Summary', 14, 45);
  doc.setFontSize(12);
  doc.text(`Total Income: ${formatAmount(report.total_income, currency)}`, 14, 55);
  doc.text(`Total Expense: ${formatAmount(report.total_expense, currency)}`, 14, 65);
  doc.text(`Net Balance: ${formatAmount(report.net_balance, currency)}`, 14, 75);
  
  // Analysis
  if (analysis) {
    let yPos = 90;
    doc.setFontSize(14);
    doc.text('Analysis', 14, yPos);
    yPos += 10;
    
    if (analysis.top_expense_category) {
      doc.setFontSize(12);
      doc.text(`Top Expense Category: ${analysis.top_expense_category.name} (${formatAmount(analysis.top_expense_category.total, currency)})`, 14, yPos);
      yPos += 10;
    }
    
    if (analysis.top_income_source) {
      doc.text(`Top Income Source: ${analysis.top_income_source.name} (${formatAmount(analysis.top_income_source.total, currency)})`, 14, yPos);
      yPos += 10;
    }
  }
  
  doc.save(`${report.title.replace(/\s+/g, '_')}.pdf`);
}

export function exportReportToCSV(report: any, analysis: any) {
  const currency = report.currency || 'USD';
  // CSV must hold RAW numeric values (not "$1,234.56") so the file is
  // machine-parseable in Excel/Sheets. Escape any commas in free-text fields.
  const csvText = (v: any) => {
    const s = v == null ? '' : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csvNumber = (v: any) => {
    const n = Number(v);
    return Number.isFinite(n) ? String(n) : '';
  };

  let csv = 'Report Data\n';
  csv += `Title,${csvText(report.title)}\n`;
  csv += `Period Start,${csvText(report.period_start)}\n`;
  csv += `Period End,${csvText(report.period_end)}\n`;
  csv += `Total Income,${csvNumber(report.total_income)}\n`;
  csv += `Total Expense,${csvNumber(report.total_expense)}\n`;
  csv += `Net Balance,${csvNumber(report.net_balance)}\n`;
  csv += `Currency,${csvText(currency)}\n`;

  if (analysis) {
    csv += '\nAnalysis\n';
    if (analysis.top_expense_category) {
      csv += `Top Expense Category,${csvText(analysis.top_expense_category.name)},${csvNumber(analysis.top_expense_category.total)}\n`;
    }
    if (analysis.top_income_source) {
      csv += `Top Income Source,${csvText(analysis.top_income_source.name)},${csvNumber(analysis.top_income_source.total)}\n`;
    }
  }
  
  const blob = new Blob([csv], { type: 'text/csv' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${report.title.replace(/\s+/g, '_')}.csv`;
  a.click();
  window.URL.revokeObjectURL(url);
}

export async function exportAdvancedData(options: {
  format?: 'excel' | 'csv' | 'json';
  include_goals?: boolean;
  include_income?: boolean;
  include_expenses?: boolean;
  include_budgets?: boolean;
  include_invoices?: boolean;
  include_projects?: boolean;
  include_reports?: boolean;
  date_from?: string;
  date_to?: string;
}) {
  try {
    const { dataAPI } = await import('./api');
    
    // Log token status for debugging
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    console.log('Export - Starting export:', {
      tokenExists: !!token,
      tokenLength: token?.length || 0,
      format: options.format,
      options
    });
    
    if (!token) {
      console.error('Export - No authentication token found. Please log in first.');
      throw new Error('Authentication required. Please log in first.');
    }
    
    const response = await dataAPI.exportAdvanced(options);
    
    // Check response status
    if (response.status < 200 || response.status >= 300) {
      throw new Error(`Export failed with status ${response.status}`);
    }
    
    // Check if response is an error blob (JSON error in blob format)
    if (response.data instanceof Blob) {
      const blobType = response.data.type;
      // If it's a JSON blob, it might be an error
      if (blobType === 'application/json' || blobType.includes('json')) {
        const text = await response.data.text();
        try {
          const errorData = JSON.parse(text);
          if (errorData.error || errorData.detail) {
            throw new Error(errorData.error || errorData.detail || 'Export failed');
          }
        } catch (e) {
          // If parsing fails or it's not an error, continue with download
          if (e instanceof Error && e.message.includes('Export failed')) {
            throw e;
          }
        }
      }
    }
    
    // Determine file extension and MIME type based on response headers or format
    let extension = 'json';
    let mimeType = 'application/json';
    
    // Check Content-Disposition header for filename
    const contentDisposition = response.headers['content-disposition'];
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
      if (filenameMatch && filenameMatch[1]) {
        const filename = filenameMatch[1].replace(/['"]/g, '');
        const extMatch = filename.match(/\.(\w+)$/);
        if (extMatch) {
          extension = extMatch[1];
        }
      }
    }
    
    // Use format option if header doesn't provide extension
    if (extension === 'json' && options.format) {
      if (options.format === 'excel') {
        extension = 'xlsx';
        mimeType = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
      } else if (options.format === 'csv') {
        extension = 'zip';
        mimeType = 'application/zip';
      }
    }
    
    // Use content type from response if available
    const contentType = response.headers['content-type'];
    if (contentType) {
      mimeType = contentType.split(';')[0];
    }
    
    // Create blob and download
    const blob = new Blob([response.data], { type: mimeType });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const timestamp = new Date().toISOString().slice(0, 19).replace(/:/g, '-');
    a.download = `finance_export_${timestamp}.${extension}`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    }, 100);
  } catch (error: any) {
    // Handle blob error responses FIRST (before any status checks)
    // This is critical because blob responses may not have status code preserved correctly
    if (error?.response?.data instanceof Blob) {
      try {
        const text = await error.response.data.text();
        const errorData = JSON.parse(text);
        
        // Log for debugging
        console.log('Export - Blob error parsed:', {
          status: error?.response?.status,
          statusCode: error?.response?.statusCode,
          detail: errorData.detail,
          error: errorData.error,
          fullError: errorData
        });
        
        // Check status code from response (may be preserved by interceptor)
        const statusCode = error?.response?.status || error?.response?.statusCode;
        
        // If it's an authentication error (401 or in message), treat as 401
        if (statusCode === 401 || (errorData.detail && (errorData.detail.includes('Authentication') || errorData.detail.includes('credentials')))) {
          throw new Error('Authentication required. Please log in again.');
        }
        
        // If it's a not found error (404 or in message), treat as 404
        // BUT: Check if it's actually a 401 disguised as 404
        if (statusCode === 404 || (errorData.detail && (errorData.detail.includes('Not found') || errorData.detail.includes('404')))) {
          // If we have authentication error in detail, it's actually 401
          if (errorData.detail && (errorData.detail.includes('Authentication') || errorData.detail.includes('credentials'))) {
            console.error('Export - 404 is actually 401 (authentication error)');
            throw new Error('Authentication required. Please log in again.');
          }
          const fullUrl = error?.config?.baseURL ? `${error.config.baseURL}${error.config.url}` : (error?.config?.url || 'unknown');
          console.error('Export - 404 error:', fullUrl);
          throw new Error(`Export endpoint not found (404). URL: ${fullUrl}. Please check if the server is running and the endpoint is correct.`);
        }
        
        // Other errors
        throw new Error(errorData.error || errorData.detail || 'Export failed');
      } catch (e) {
        // If parsing fails or we already threw an error, re-throw it
        if (e instanceof Error && (e.message.includes('Export failed') || e.message.includes('Authentication') || e.message.includes('endpoint not found'))) {
          throw e;
        }
        // If parsing failed, continue with normal error handling below
      }
    }
    
    // Log full error for debugging (after blob handling)
    const errorDetails = {
      message: error?.message,
      status: error?.response?.status,
      statusText: error?.response?.statusText,
      url: error?.config?.url,
      baseURL: error?.config?.baseURL,
      fullURL: error?.config?.baseURL ? `${error.config.baseURL}${error.config.url}` : error?.config?.url,
      data: error?.response?.data,
      code: error?.code,
      name: error?.name,
    };
    console.error('Export error details:', errorDetails);
    
    // Handle 401 Unauthorized (after blob handling)
    if (error?.response?.status === 401) {
      throw new Error('Authentication required. Please log in again.');
    }
    
    // Handle 404 specifically (after blob handling)
    if (error?.response?.status === 404) {
      const fullUrl = error?.config?.baseURL ? `${error.config.baseURL}${error.config.url}` : (error?.config?.url || 'unknown');
      throw new Error(`Export endpoint not found (404). URL: ${fullUrl}. Please check if the server is running and the endpoint is correct.`);
    }
    
    // Re-throw with better error message
    let errorMessage = 'Failed to export data';
    
    if (error?.message && !error.message.includes('Export endpoint not found')) {
      errorMessage = error.message;
    } else if (error?.response?.data) {
      if (typeof error.response.data === 'string') {
        errorMessage = error.response.data;
      } else if (error.response.data?.error) {
        errorMessage = error.response.data.error;
      } else if (error.response.data?.detail) {
        errorMessage = error.response.data.detail;
      }
    } else if (error?.response?.status) {
      errorMessage = `Export failed with status ${error.response.status}: ${error.response.statusText || 'Unknown error'}`;
    } else if (error?.code === 'ECONNREFUSED' || error?.code === 'ERR_NETWORK') {
      errorMessage = 'Cannot connect to server. Please check if the Django server is running on http://localhost:8000';
    }
    
    throw new Error(errorMessage);
  }
}

export function downloadFile(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

