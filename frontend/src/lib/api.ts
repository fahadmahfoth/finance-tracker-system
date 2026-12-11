import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
      // Log for debugging export requests
      if (config.url?.includes('data/export')) {
        console.log('Export request - Token attached:', !!token, 'URL:', config.url);
      }
    } else {
      // Log missing token for export requests
      if (config.url?.includes('data/export')) {
        console.warn('Export request - No token found in localStorage');
      }
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh and errors
api.interceptors.response.use(
  (response) => {
    // For blob responses, don't try to parse as JSON
    if (response.config.responseType === 'blob') {
      return response;
    }
    return response;
  },
  async (error) => {
    const originalRequest = error.config;
    
    // For blob responses with errors, try to parse error message
    if (originalRequest?.responseType === 'blob' && error.response?.data instanceof Blob) {
      try {
        // CRITICAL: Preserve original status code BEFORE parsing
        const originalStatus = error.response?.status;
        const text = await error.response.data.text();
        const errorData = JSON.parse(text);
        
        // Log for debugging
        console.log('API Interceptor - Blob error:', {
          originalStatus,
          detail: errorData.detail,
          error: errorData.error,
          url: originalRequest?.url
        });
        
        error.response.data = errorData;
        
        // CRITICAL: Always set status code - prioritize original, then infer from message
        if (originalStatus && originalStatus !== 200) {
          // Preserve original status code
          error.response.status = originalStatus;
          console.log('API Interceptor - Preserved original status:', originalStatus);
        } else if (errorData.detail) {
          // Infer from error message if no status
          if (errorData.detail.includes('Authentication') || errorData.detail.includes('credentials')) {
            error.response.status = 401;
            console.log('API Interceptor - Inferred status: 401 (Authentication)');
          } else if (errorData.detail.includes('Not found') || errorData.detail.includes('404')) {
            error.response.status = 404;
            console.log('API Interceptor - Inferred status: 404 (Not found)');
          } else {
            // Default to 500 if we can't determine
            error.response.status = error.response.status || 500;
            console.log('API Interceptor - Default status: 500');
          }
        } else {
          // If no status and no detail, keep original or default to 401 for auth errors
          error.response.status = error.response.status || originalStatus || 401;
        }
        
        // Ensure status is always set
        if (!error.response.status || error.response.status === 200) {
          // If still no status or 200, default based on error message
          if (errorData.detail && (errorData.detail.includes('Authentication') || errorData.detail.includes('credentials'))) {
            error.response.status = 401;
          } else {
            error.response.status = 500;
          }
        }
      } catch (e) {
        // If not JSON, keep original error and status
        error.response.data = { error: 'Failed to export data' };
        // Preserve status code if it exists
        if (!error.response.status) {
          error.response.status = 500;
        }
      }
    }
    
    // Handle 401 Unauthorized - try to refresh token
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (refreshToken) {
          const response = await axios.post(`${API_BASE_URL}/auth/refresh/`, {
            refresh: refreshToken,
          });
          
          const { access } = response.data;
          localStorage.setItem('access_token', access);
          
          originalRequest.headers.Authorization = `Bearer ${access}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        if (typeof window !== 'undefined') {
          window.location.href = '/auth/login';
        }
        return Promise.reject(refreshError);
      }
    }
    
    // Handle other errors with better error messages
    if (error.response) {
      // Server responded with error status
      const errorData = error.response.data;
      let errorMessage = 'An error occurred';
      
      if (typeof errorData === 'string') {
        errorMessage = errorData;
      } else if (errorData?.error) {
        errorMessage = errorData.error;
      } else if (errorData?.detail) {
        errorMessage = errorData.detail;
      } else if (errorData?.message) {
        errorMessage = errorData.message;
      } else if (errorData && typeof errorData === 'object') {
        // Handle validation errors
        const firstError = Object.values(errorData)[0];
        if (Array.isArray(firstError)) {
          errorMessage = firstError[0] as string;
        } else if (typeof firstError === 'string') {
          errorMessage = firstError;
        }
      }
      
      error.message = errorMessage;
    } else if (error.request) {
      // Request was made but no response received
      const isBackendUnavailable = error.code === 'ECONNREFUSED' || error.message?.includes('Network Error');
      if (isBackendUnavailable) {
        error.message = `Cannot connect to backend server. Please make sure the Django server is running on ${API_BASE_URL.replace('/api', '')}`;
      } else {
        error.message = 'Network error. Please check your connection.';
      }
    } else {
      error.message = error.message || 'An unexpected error occurred';
    }
    
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: async (username: string, password: string) => {
    const response = await api.post('/auth/login/', { username, password });
    if (response.data.access) {
      localStorage.setItem('access_token', response.data.access);
      localStorage.setItem('refresh_token', response.data.refresh);
    }
    return response.data;
  },
  
  register: async (username: string, email: string, password: string, fullName: string) => {
    const response = await api.post('/auth/register/', { 
      username, 
      email, 
      password, 
      full_name: fullName 
    });
    return response.data;
  },
  
  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  },
  
  firebaseAuth: async (idToken: string, provider: 'google') => {
    const response = await api.post('/auth/firebase/', {
      id_token: idToken,
      provider: provider
    });
    if (response.data.access) {
      localStorage.setItem('access_token', response.data.access);
      localStorage.setItem('refresh_token', response.data.refresh);
    }
    return response.data;
  },
};

// Goals API
export const goalsAPI = {
  list: (params?: any) => api.get('/goals/', { params }),
  get: (id: number) => api.get(`/goals/${id}/`),
  create: (data: any) => api.post('/goals/', data),
  update: (id: number, data: any) => api.put(`/goals/${id}/`, data),
  delete: (id: number) => api.delete(`/goals/${id}/`),
  progress: () => api.get('/goals/progress/'),
};

export async function loadAllPages<T>(
  loadPage: (page: number) => Promise<{ data: T[] | { results: T[]; next: string | null } }>,
): Promise<T[]> {
  const rows: T[] = [];
  let page = 1;
  while (true) {
    const { data } = await loadPage(page);
    if (Array.isArray(data)) return data;
    rows.push(...data.results);
    if (!data.next) return rows;
    page += 1;
  }
}

// Income API
export const incomeAPI = {
  sources: {
    list: (params?: any) => api.get('/income/sources/', { params }),
    create: (data: any) => api.post('/income/sources/', data),
    update: (id: number, data: any) => api.put(`/income/sources/${id}/`, data),
    delete: (id: number) => api.delete(`/income/sources/${id}/`),
  },
  entries: {
    list: (params?: any) => api.get('/income/entries/', { params }),
    summary: () => api.get('/income/entries/summary/'),
    create: (data: any) => api.post('/income/entries/', data),
    update: (id: number, data: any) => api.put(`/income/entries/${id}/`, data),
    delete: (id: number) => api.delete(`/income/entries/${id}/`),
  },
};

// Expenses API
export const expensesAPI = {
  categories: {
    list: (params?: any) => api.get('/expenses/categories/', { params }),
    create: (data: any) => api.post('/expenses/categories/', data),
    update: (id: number, data: any) => api.put(`/expenses/categories/${id}/`, data),
    delete: (id: number) => api.delete(`/expenses/categories/${id}/`),
  },
  entries: {
    list: (params?: any) => api.get('/expenses/entries/', { params }),
    summary: () => api.get('/expenses/entries/summary/'),
    create: (data: any) => api.post('/expenses/entries/', data),
    update: (id: number, data: any) => api.put(`/expenses/entries/${id}/`, data),
    delete: (id: number) => api.delete(`/expenses/entries/${id}/`),
  },
};

// Projects API
export const projectsAPI = {
  list: (params?: any) => api.get('/projects/', { params }),
  feasibility: (id: number) => api.get(`/projects/${id}/feasibility/`),
  cashFlows: (id: number, kind: 'revenue' | 'expense') => api.get(`/projects/${id}/cash-flows/${kind}/`),
  addCashFlow: (id: number, kind: 'revenue' | 'expense', data: object) =>
    api.post(`/projects/${id}/cash-flows/${kind}/`, data),
  get: (id: number) => api.get(`/projects/${id}/`),
  create: (data: any) => api.post('/projects/', data),
  update: (id: number, data: any) => api.put(`/projects/${id}/`, data),
  delete: (id: number) => api.delete(`/projects/${id}/`),
};

// Reports API
export const reportsAPI = {
  generate: (from: string, to: string) => api.post(`/reports/generate/?from=${from}&to=${to}`),
  list: (params?: any) => api.get('/reports/list/', { params }),
  totals: (params?: Record<string, string>) => api.get('/reports/totals/', { params }),
  detail: (id: number) => api.get(`/reports/detail/${id}/`),
  autoSettings: {
    get: () => api.get('/reports/auto/'),
    update: (enabled: boolean) => api.post('/reports/auto/', { enabled }),
  },
};

// Analytics API
export const analyticsAPI = {
  summary: () => api.get('/analytics/summary/'),
  insights: () => api.get('/analytics/insights/'),
  predictive: (months: number = 3) => api.get(`/analytics/predictive/?months=${months}`),
};

// Insights API
export const insightsAPI = {
  active: () => api.get('/insights/active/'),
};

// Preferences API
export const preferencesAPI = {
  get: () => api.get('/preferences/'),
  update: (data: any) => api.patch('/preferences/', data),
};

export const profileAPI = {
  get: () => api.get('/profile/'),
  update: (data: any) => api.patch('/profile/', data),
  checkUsername: (username: string, signal?: AbortSignal) =>
    api.get('/profile/', {
      params: { username },
      signal,
    }),
};

// Notifications API
export const notificationsAPI = {
  list: (params?: any) => api.get('/notifications/', { params }),
  get: (id: number) => api.get(`/notifications/${id}/`),
  markRead: (id: number) => api.patch(`/notifications/${id}/mark_read/`),
  unreadCount: () => api.get('/notifications/unread_count/'),
};

// Budgets API
export const budgetsAPI = {
  list: (params?: any) => api.get('/budgets/', { params }),
  summary: () => api.get('/budgets/summary/'),
  get: (id: number) => api.get(`/budgets/${id}/`),
  create: (data: any) => api.post('/budgets/', data),
  update: (id: number, data: any) => api.put(`/budgets/${id}/`, data),
  delete: (id: number) => api.delete(`/budgets/${id}/`),
};

// Invoices API
export const invoicesAPI = {
  list: (params?: any) => api.get('/invoices/', { params }),
  summary: () => api.get('/invoices/summary/'),
  forSubscription: (subscription: number, page: number) => api.get('/invoices/for_subscription/', { params: { subscription, page } }),
  get: (id: number) => api.get(`/invoices/${id}/`),
  create: (data: any) => api.post('/invoices/', data),
  update: (id: number, data: any) => api.put(`/invoices/${id}/`, data),
  delete: (id: number) => api.delete(`/invoices/${id}/`),
  markPaid: (id: number) => api.patch(`/invoices/${id}/mark_paid/`),
};

// Data Export API
export const dataAPI = {
  export: () => api.get('/data/export/'),
  exportAdvanced: (options: {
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
  }) => {
    const params = new URLSearchParams();
    if (options.format) params.append('format', options.format);
    if (options.include_goals !== undefined) params.append('include_goals', String(options.include_goals));
    if (options.include_income !== undefined) params.append('include_income', String(options.include_income));
    if (options.include_expenses !== undefined) params.append('include_expenses', String(options.include_expenses));
    if (options.include_budgets !== undefined) params.append('include_budgets', String(options.include_budgets));
    if (options.include_invoices !== undefined) params.append('include_invoices', String(options.include_invoices));
    if (options.include_projects !== undefined) params.append('include_projects', String(options.include_projects));
    if (options.include_reports !== undefined) params.append('include_reports', String(options.include_reports));
    if (options.date_from) params.append('date_from', options.date_from);
    if (options.date_to) params.append('date_to', options.date_to);
    
    const queryString = params.toString();
    const url = queryString ? `/data/export/?${queryString}` : '/data/export/';
    console.log('Export API call:', { url, baseURL: api.defaults.baseURL, fullURL: `${api.defaults.baseURL}${url}` });
    return api.get(url, {
      responseType: 'blob',
    });
  },
  importData: (file: File, mergeStrategy: 'smart' | 'replace' | 'add' = 'smart') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('merge_strategy', mergeStrategy);
    return api.post('/data/import/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
  // Bank-statement CSV import (arbitrary columns -> mapped entries)
  previewBankStatement: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/data/import/bank/preview/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  importBankStatement: (file: File, mapping: {
    date_column: string;
    amount_column: string;
    description_column?: string;
    sign_rule?: 'negative_expense' | 'positive_expense' | 'all_expense' | 'all_income';
    date_format?: string;
    currency?: string;
    expense_category?: string;
    income_source?: string;
    skip_duplicates?: boolean;
  }) => {
    const formData = new FormData();
    formData.append('file', file);
    Object.entries(mapping).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') formData.append(k, String(v));
    });
    return api.post('/data/import/bank/commit/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// AI API
export const debtsAPI = {
  list: (params?: any) => api.get('/debts/', { params }),
  get: (id: number) => api.get(`/debts/${id}/`),
  create: (data: any) => api.post('/debts/', data),
  update: (id: number, data: any) => api.patch(`/debts/${id}/`, data),
  delete: (id: number) => api.delete(`/debts/${id}/`),
  summary: () => api.get('/debts/summary/'),
  upcomingPayments: () => api.get('/debts/upcoming_payments/'),
  overdue: () => api.get('/debts/overdue/'),
  payoffSchedule: (id: number) => api.get(`/debts/${id}/payoff_schedule/`),
};

export const debtPaymentsAPI = {
  list: (params?: any) => api.get('/debt-payments/', { params }),
  get: (id: number) => api.get(`/debt-payments/${id}/`),
  create: (data: any) => api.post('/debt-payments/', data),
  update: (id: number, data: any) => api.patch(`/debt-payments/${id}/`, data),
  delete: (id: number) => api.delete(`/debt-payments/${id}/`),
  bulkCreate: (data: { payments: any[] }) => api.post('/debt-payments/bulk_create/', data),
};

export const debtAnalysisAPI = {
  summary: () => api.get('/debts/analysis/?type=summary'),
  debtToIncomeRatio: () => api.get('/debts/analysis/?type=debt_to_income'),
  payoffStrategy: () => api.get('/debts/analysis/?type=payoff_strategy'),
  priority: () => api.get('/debts/analysis/?type=priority'),
};

export const recurringInvoicesAPI = {
  list: (params?: any) => api.get('/recurring-invoices/', { params }),
  get: (id: number) => api.get(`/recurring-invoices/${id}/`),
  create: (data: any) => api.post('/recurring-invoices/', data),
  update: (id: number, data: any) => api.patch(`/recurring-invoices/${id}/`, data),
  delete: (id: number) => api.delete(`/recurring-invoices/${id}/`),
  generateInvoice: (id: number) => api.post(`/recurring-invoices/${id}/generate_invoice/`),
  pause: (id: number) => api.post(`/recurring-invoices/${id}/pause/`),
  resume: (id: number) => api.post(`/recurring-invoices/${id}/resume/`),
  cancel: (id: number) => api.post(`/recurring-invoices/${id}/cancel/`),
  upcoming: (days?: number) => api.get('/recurring-invoices/upcoming/', { params: { days } }),
  dueSoon: () => api.get('/recurring-invoices/due_soon/'),
  summary: () => api.get('/recurring-invoices/summary/'),
};

export const aiAPI = {
  // User Behavior Profile
  getBehavior: () => api.get('/ai/behavior/'),
  
  // Recommendations
  getRecommendations: () => api.get('/ai/recommendations/'),
  markRecommendationRead: (id: number, data?: { applied?: boolean; feedback?: string }) => 
    api.post(`/ai/recommendations/${id}/`, data || {}),
  
  // Admin Reports
  getAdminReports: (params?: { period_days?: number }) => 
    api.get('/ai/admin-reports/', { params }),
  
  // Predictions
  getPredictions: (type: 'expense' | 'income', days?: number) => 
    api.get('/ai/predictions/', { params: { type, days: days || 30 } }),
};

// Assets API
export const assetTypesAPI = {
  list: (params?: any) => api.get('/asset-types/', { params }),
  get: (id: number) => api.get(`/asset-types/${id}/`),
  create: (data: any) => api.post('/asset-types/', data),
  update: (id: number, data: any) => api.put(`/asset-types/${id}/`, data),
  delete: (id: number) => api.delete(`/asset-types/${id}/`),
};

export const assetsAPI = {
  list: (params?: any) => api.get('/assets/', { params }),
  get: (id: number) => api.get(`/assets/${id}/`),
  create: (data: any) => api.post('/assets/', data),
  update: (id: number, data: any) => api.put(`/assets/${id}/`, data),
  delete: (id: number) => api.delete(`/assets/${id}/`),
  updateValue: (id: number, data: { value: number; reason?: string; notes?: string }) => 
    api.post(`/assets/${id}/update_value/`, data),
  addValueHistory: (id: number, data: { value_date: string; value: number; reason?: string; notes?: string }) => 
    api.post(`/assets/${id}/add_value_history/`, data),
  linkDebt: (id: number, data: { debt_id: number }) => 
    api.post(`/assets/${id}/link_debt/`, data),
  unlinkDebt: (id: number) => 
    api.post(`/assets/${id}/unlink_debt/`),
  calculateDepreciation: (id: number, data: { method?: string; date?: string; notes?: string }) => 
    api.post(`/assets/${id}/calculate_depreciation/`, data),
  summary: () => api.get('/assets/summary/'),
  byType: (typeId?: number) => api.get('/assets/by_type/', { params: typeId ? { type_id: typeId } : {} }),
  depreciationSchedule: (id: number, years?: number) => 
    api.get(`/assets/${id}/depreciation_schedule/`, { params: years ? { years } : {} }),
  maintenanceSchedule: (id: number) => 
    api.get(`/assets/${id}/maintenance_schedule/`),
  netWorth: () => api.get('/assets/net_worth/'),
  appreciation: (periodDays?: number) => 
    api.get('/assets/appreciation/', { params: periodDays ? { period_days: periodDays } : {} }),
  insuranceExpiry: (days?: number) => 
    api.get('/assets/insurance_expiry/', { params: days ? { days } : {} }),
};

export const assetValueHistoryAPI = {
  list: (params?: any) => api.get('/asset-value-history/', { params }),
  get: (id: number) => api.get(`/asset-value-history/${id}/`),
  create: (data: any) => api.post('/asset-value-history/', data),
  update: (id: number, data: any) => api.put(`/asset-value-history/${id}/`, data),
  delete: (id: number) => api.delete(`/asset-value-history/${id}/`),
};

export const assetDepreciationAPI = {
  list: (params?: any) => api.get('/asset-depreciation/', { params }),
  get: (id: number) => api.get(`/asset-depreciation/${id}/`),
  create: (data: any) => api.post('/asset-depreciation/', data),
  update: (id: number, data: any) => api.put(`/asset-depreciation/${id}/`, data),
  delete: (id: number) => api.delete(`/asset-depreciation/${id}/`),
};

export const assetMaintenanceAPI = {
  list: (params?: any) => api.get('/asset-maintenance/', { params }),
  get: (id: number) => api.get(`/asset-maintenance/${id}/`),
  create: (data: any) => api.post('/asset-maintenance/', data),
  update: (id: number, data: any) => api.put(`/asset-maintenance/${id}/`, data),
  delete: (id: number) => api.delete(`/asset-maintenance/${id}/`),
};

export const assetInsuranceAPI = {
  list: (params?: any) => api.get('/asset-insurance/', { params }),
  get: (id: number) => api.get(`/asset-insurance/${id}/`),
  create: (data: any) => api.post('/asset-insurance/', data),
  update: (id: number, data: any) => api.put(`/asset-insurance/${id}/`, data),
  delete: (id: number) => api.delete(`/asset-insurance/${id}/`),
};

export default api;

