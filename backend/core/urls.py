from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    GoalViewSet, IncomeSourceViewSet, IncomeEntryViewSet,
    ExpenseCategoryViewSet, ExpenseEntryViewSet, ProjectViewSet,
    ReportGenerateView, ReportListView, ReportDetailView, ReportTotalsView,
    AnalyticsSummaryView, AnalyticsInsightsView, InsightsActiveView,
    AutoReportSettingsView, ProfileView, RegisterView, FirebaseAuthView,
    UserPreferencesViewSet, NotificationViewSet, BudgetViewSet, InvoiceViewSet,
    PredictiveAnalyticsView, DataExportView, DataImportView,
    BankStatementPreviewView, BankStatementImportView, UserBehaviorView,
    RecommendationsView, RecommendationDetailView, AdminReportsView, AIPredictionView,
    DebtViewSet, DebtPaymentViewSet, DebtAnalysisView, RecurringInvoiceViewSet,
    AssetTypeViewSet, AssetViewSet, AssetValueHistoryViewSet, AssetDepreciationViewSet,
    AssetMaintenanceViewSet, AssetInsuranceViewSet
)

router = DefaultRouter()
router.register(r'goals', GoalViewSet, basename='goal')
router.register(r'income/sources', IncomeSourceViewSet, basename='incomesource')
router.register(r'income/entries', IncomeEntryViewSet, basename='incomeentry')
router.register(r'expenses/categories', ExpenseCategoryViewSet, basename='expensecategory')
router.register(r'expenses/entries', ExpenseEntryViewSet, basename='expenseentry')
router.register(r'projects', ProjectViewSet, basename='project')
router.register(r'preferences', UserPreferencesViewSet, basename='preferences')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'budgets', BudgetViewSet, basename='budget')
router.register(r'invoices', InvoiceViewSet, basename='invoice')
router.register(r'debts', DebtViewSet, basename='debt')
router.register(r'debt-payments', DebtPaymentViewSet, basename='debtpayment')
router.register(r'recurring-invoices', RecurringInvoiceViewSet, basename='recurringinvoice')
router.register(r'asset-types', AssetTypeViewSet, basename='assettype')
router.register(r'assets', AssetViewSet, basename='asset')
router.register(r'asset-value-history', AssetValueHistoryViewSet, basename='assetvaluehistory')
router.register(r'asset-depreciation', AssetDepreciationViewSet, basename='assetdepreciation')
router.register(r'asset-maintenance', AssetMaintenanceViewSet, basename='assetmaintenance')
router.register(r'asset-insurance', AssetInsuranceViewSet, basename='assetinsurance')

urlpatterns = [
    # Authentication
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/firebase/', FirebaseAuthView.as_view(), name='firebase-auth'),
    
    # Data export/import endpoints (before router to avoid conflicts)
    path('data/export/', DataExportView.as_view(), name='data-export'),
    path('data/import/', DataImportView.as_view(), name='data-import'),
    path('data/import/bank/preview/', BankStatementPreviewView.as_view(), name='bank-import-preview'),
    path('data/import/bank/commit/', BankStatementImportView.as_view(), name='bank-import-commit'),
    
    # Router URLs
    path('debts/analysis/', DebtAnalysisView.as_view(), name='debt-analysis'),
    path('', include(router.urls)),
    
    # Report endpoints
    path('reports/generate/', ReportGenerateView.as_view(), name='report-generate'),
    path('reports/list/', ReportListView.as_view(), name='report-list'),
    path('reports/totals/', ReportTotalsView.as_view(), name='report-totals'),
    path('reports/detail/<int:id>/', ReportDetailView.as_view(), name='report-detail'),
    
    # Goal progress endpoint
    path('goals/progress/', GoalViewSet.as_view({'get': 'progress'}), name='goal-progress'),
    
    # Analytics endpoints
    path('analytics/summary/', AnalyticsSummaryView.as_view(), name='analytics-summary'),
    path('analytics/insights/', AnalyticsInsightsView.as_view(), name='analytics-insights'),
    
    # Insights endpoint
    path('insights/active/', InsightsActiveView.as_view(), name='insights-active'),
    
    # Profile & auto report endpoints
    path('profile/', ProfileView.as_view(), name='profile'),
    path('reports/auto/', AutoReportSettingsView.as_view(), name='auto-report-settings'),
    
    # Predictive analytics endpoint
    path('analytics/predictive/', PredictiveAnalyticsView.as_view(), name='predictive-analytics'),
    
    # AI endpoints
    path('ai/behavior/', UserBehaviorView.as_view(), name='ai-behavior'),
    path('ai/recommendations/', RecommendationsView.as_view(), name='ai-recommendations'),
    path('ai/recommendations/<int:recommendation_id>/', RecommendationDetailView.as_view(), name='ai-recommendation-detail'),
    path('ai/admin-reports/', AdminReportsView.as_view(), name='ai-admin-reports'),
    path('ai/predictions/', AIPredictionView.as_view(), name='ai-predictions'),
    
]
