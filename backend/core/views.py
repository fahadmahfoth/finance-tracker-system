from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, filters, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework.renderers import JSONRenderer
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import HttpResponse
from django.db.models import Sum, Q, Count
from django.db import transaction
from .utils.dates import month_to_date_periods, user_today
from .services.reporting import create_report_snapshot, totals_for_report_periods
from .services.summaries import budget_summary, invoice_summary, ledger_summary
from django.utils import timezone
from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from datetime import datetime, timedelta
from decimal import Decimal
import logging
import os
import json

logger = logging.getLogger('core')

# Helper function to generate valid username from email
def generate_valid_username(email: str) -> str:
    """
    Generate a valid username from email address.
    Rules:
    - Only English letters and numbers
    - Must start with a letter
    - Remove all special characters and dots
    """
    import re
    
    # Extract email prefix (before @)
    email_prefix = email.split('@')[0].lower()
    
    # Remove all non-alphanumeric characters (keep only letters and numbers)
    cleaned = re.sub(r'[^a-z0-9]', '', email_prefix)
    
    # If empty or doesn't start with a letter, add prefix
    if not cleaned or not cleaned[0].isalpha():
        # If starts with number, add 'user' prefix
        if cleaned and cleaned[0].isdigit():
            cleaned = 'user' + cleaned
        # If empty, use 'user' + first few chars of email
        elif not cleaned:
            # Try to get some alphanumeric chars from email
            alphanumeric = re.sub(r'[^a-z0-9]', '', email_prefix)
            if alphanumeric:
                cleaned = 'user' + alphanumeric[:5]
            else:
                cleaned = 'user' + str(hash(email) % 10000)
    
    # Ensure it starts with a letter
    if not cleaned[0].isalpha():
        cleaned = 'user' + cleaned
    
    # Limit length (Django username max is 150, but we'll use 30 for safety)
    cleaned = cleaned[:30]
    
    # Ensure minimum length
    if len(cleaned) < 3:
        cleaned = cleaned + '123'
    
    return cleaned

# Firebase Admin SDK imports
try:
    import firebase_admin
    from firebase_admin import credentials, auth, exceptions
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False
    logger.warning("firebase-admin not installed. OAuth authentication will not work.")

from .models import (
    Goal, IncomeSource, IncomeEntry, ExpenseCategory,
    ExpenseEntry, Project, ReportSnapshot, AutoReportSettings, UserProfile,
    UserPreferences, Notification, Budget, Invoice, OAuthProvider,
    UserBehaviorProfile, UserRecommendation, AdminReport, Debt, DebtPayment,
    RecurringInvoice, AssetType, Asset, AssetValueHistory, AssetDepreciation,
    AssetMaintenance, AssetInsurance
)
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import (
    GoalSerializer, IncomeSourceSerializer, IncomeEntrySerializer,
    ExpenseCategorySerializer, ExpenseEntrySerializer, ProjectSerializer, ProjectRevenueSerializer, ProjectExpenseSerializer,
    ReportSnapshotSerializer, UserPreferencesSerializer, NotificationSerializer,
    BudgetSerializer, InvoiceSerializer, UserBehaviorProfileSerializer,
    UserRecommendationSerializer, AdminReportSerializer, DebtSerializer,
    DebtPaymentSerializer, RecurringInvoiceSerializer, AssetTypeSerializer,
    AssetSerializer, AssetValueHistorySerializer, AssetDepreciationSerializer,
    AssetMaintenanceSerializer, AssetInsuranceSerializer
)
from .services.analytics import (
    calculate_saving_rate, calculate_net_income, calculate_average_expense,
    calculate_cashflow_trend, compare_periods, analyze_goal_compliance
)
from .services.insights import generate_insights
from .services.currency_exchange import convert_to_base_currency
from .services.predictive_analytics import predict_future_income, predict_future_expenses, predict_goal_achievement
from .services.debt_analysis import (
    calculate_debt_to_income_ratio, calculate_total_monthly_debt_payments,
    calculate_debt_payoff_timeline, identify_high_priority_debts,
    suggest_debt_payoff_strategy, calculate_savings_from_early_payoff,
    get_debt_summary
)
from .filters import GoalFilter, IncomeEntryFilter, ExpenseEntryFilter, ProjectFilter, BudgetFilter, InvoiceFilter, ReportSnapshotFilter, NotificationFilter, DebtFilter, DebtPaymentFilter, RecurringInvoiceFilter, AssetFilter


@method_decorator(ratelimit(key='ip', rate='5/h', method='POST'), name='dispatch')
class RegisterView(APIView):
    """User registration view"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        logger.info(f"Registration attempt from IP: {request.META.get('REMOTE_ADDR')}")
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        full_name = request.data.get('full_name', '')
        
        if not username or not email or not password:
            return Response(
                {'error': 'Username, email, and password are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if User.objects.filter(username=username).exists():
            return Response(
                {'error': 'Username already exists'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if User.objects.filter(email=email).exists():
            return Response(
                {'error': 'Email already exists'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        
        # Create user profile
        UserProfile.objects.create(
            user=user,
            full_name=full_name or username,
            role='member'
        )
        
        # Create default preferences
        UserPreferences.objects.create(
            user=user,
            default_currency='USD'
        )
        
        logger.info(f"User created successfully: {username}")
        
        return Response({
            'message': 'User created successfully',
            'user_id': user.id
        }, status=status.HTTP_201_CREATED)


@method_decorator(ratelimit(key='ip', rate='10/m', method='POST'), name='dispatch')
class FirebaseAuthView(APIView):
    """Authenticate user with Firebase ID Token"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        if not FIREBASE_AVAILABLE:
            return Response(
                {'error': 'Firebase authentication is not configured'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        id_token = request.data.get('id_token')
        provider = request.data.get('provider')  # 'google', 'facebook', 'apple'
        
        if not id_token or not provider:
            return Response(
                {'error': 'id_token and provider are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if provider != 'google':
            return Response(
                {'error': 'Invalid provider. Only Google authentication is supported'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Verify Firebase ID Token
            decoded_token = auth.verify_id_token(id_token)
            firebase_uid = decoded_token['uid']
            email = decoded_token.get('email')
            name = decoded_token.get('name', '')
            
            if not email:
                return Response(
                    {'error': 'Email is required from OAuth provider'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if OAuth account already exists
            oauth_account = OAuthProvider.objects.filter(
                provider=provider,
                provider_user_id=firebase_uid
            ).first()
            
            if oauth_account:
                # User exists, login
                user = oauth_account.user
                logger.info(f"OAuth login: {user.username} via {provider}")
            else:
                # New user or linking account
                # Check if email already exists
                existing_user = User.objects.filter(email=email).first()
                
                if existing_user:
                    # Link OAuth account to existing user
                    OAuthProvider.objects.create(
                        user=existing_user,
                        provider=provider,
                        provider_user_id=firebase_uid,
                        email=email
                    )
                    user = existing_user
                    logger.info(f"OAuth account linked: {existing_user.username} via {provider}")
                else:
                    # Create new user
                    # Generate valid username from email
                    base_username = generate_valid_username(email)
                    
                    # Ensure username is unique and valid
                    username = base_username
                    counter = 1
                    max_attempts = 1000
                    
                    while counter <= max_attempts:
                        # Check if username exists or is invalid
                        exists = User.objects.filter(username=username).exists()
                        is_valid = username and username[0].isalpha() and username.isalnum() and len(username) >= 3
                        
                        if not exists and is_valid:
                            # Username is available and valid, use it
                            break
                        
                        # Generate new username
                        suffix = str(counter)
                        max_base_len = 30 - len(suffix)
                        if max_base_len < 3:
                            max_base_len = 3
                        username = base_username[:max_base_len] + suffix
                        counter += 1
                    
                    # Safety check - use hash as fallback if we couldn't generate valid username
                    if counter > max_attempts or not username or not username[0].isalpha() or not username.isalnum():
                        username = f"user{abs(hash(email)) % 100000}"
                        # Ensure fallback username is valid
                        if not username[0].isalpha():
                            username = 'user' + username
                    
                    # Final validation before creating user
                    if not username or not username[0].isalpha() or not username.isalnum() or len(username) < 3:
                        logger.error(f"Failed to generate valid username for email: {email}")
                        return Response(
                            {'error': 'Failed to generate valid username. Please try again.'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR
                        )
                    
                    try:
                        user = User.objects.create_user(
                            username=username,
                            email=email,
                            password=None  # No password for OAuth users
                        )
                    except Exception as e:
                        logger.error(f"Failed to create user with username '{username}': {str(e)}")
                        return Response(
                            {'error': f'Failed to create user account: {str(e)}'},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR
                        )
                    
                    # Create OAuth provider link
                    OAuthProvider.objects.create(
                        user=user,
                        provider=provider,
                        provider_user_id=firebase_uid,
                        email=email
                    )
                    
                    # Create user profile
                    UserProfile.objects.create(
                        user=user,
                        full_name=name or username,
                        role='member'
                    )
                    
                    # Create default preferences
                    UserPreferences.objects.create(
                        user=user,
                        default_currency='USD'
                    )
                    
                    logger.info(f"New OAuth user created: {username} via {provider}")
            
            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                }
            }, status=status.HTTP_200_OK)
            
        except ValueError as e:
            logger.error(f"Firebase auth error (ValueError): {str(e)}")
            return Response(
                {'error': f'Invalid Firebase token: {str(e)}'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        except exceptions.InvalidArgumentError as e:
            logger.error(f"Firebase auth error (InvalidArgumentError): {str(e)}")
            return Response(
                {'error': f'Invalid Firebase configuration: {str(e)}'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        except Exception as e:
            logger.error(f"Firebase auth error: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Authentication failed: {str(e)}'},
                status=status.HTTP_401_UNAUTHORIZED
            )


class GoalViewSet(viewsets.ModelViewSet):
    """ViewSet for Goal model"""
    serializer_class = GoalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = GoalFilter
    ordering_fields = ['created_at', 'end_date']
    ordering = ['-created_at']
    search_fields = ['title', 'description']
    
    def get_queryset(self):
        return Goal.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Goal created: {serializer.instance.title} by {self.request.user.username}")
    
    @action(detail=False, methods=['get'])
    def progress(self, request):
        """Get progress of all active goals"""
        goals = self.get_queryset().exclude(status='failed')
        progress_data = []
        
        for goal in goals:
            # Convert progress_percentage to float safely
            progress_pct = goal.progress_percentage
            if progress_pct is None:
                progress_pct = 0.0
            else:
                progress_pct = float(progress_pct)
            
            progress_data.append({
                'id': goal.id,
                'title': goal.title,
                'progress_percentage': progress_pct,
                'current_amount': float(goal.current_amount),
                'target_amount': float(goal.target_amount),
                'days_remaining': goal.days_remaining,
                'category': goal.category,
                'status': goal.status,
                'currency': goal.currency,
            })
        
        return Response({
            'goals': progress_data,
            'total_goals': len(progress_data)
        })


class IncomeSourceViewSet(viewsets.ModelViewSet):
    """ViewSet for IncomeSource model"""
    serializer_class = IncomeSourceSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return IncomeSource.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class IncomeEntryViewSet(viewsets.ModelViewSet):
    """ViewSet for IncomeEntry model"""
    serializer_class = IncomeEntrySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = IncomeEntryFilter
    ordering_fields = ['date', 'created_at']
    ordering = ['-date']
    search_fields = ['notes']
    
    def get_queryset(self):
        return IncomeEntry.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        return Response(ledger_summary(queryset, request.user))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Income entry created by {self.request.user.username}")


class ExpenseCategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for ExpenseCategory model"""
    serializer_class = ExpenseCategorySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ExpenseCategory.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ExpenseEntryViewSet(viewsets.ModelViewSet):
    """ViewSet for ExpenseEntry model"""
    serializer_class = ExpenseEntrySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = ExpenseEntryFilter
    ordering_fields = ['date', 'created_at']
    ordering = ['-date']
    search_fields = ['notes']
    
    def get_queryset(self):
        return ExpenseEntry.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        return Response(ledger_summary(queryset, request.user))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        from .services.notifications import notify_budgets_for_entry

        notify_budgets_for_entry(serializer.instance)

    def perform_update(self, serializer):
        from .services.notifications import notify_budgets_for_entry

        serializer.save()
        notify_budgets_for_entry(serializer.instance)


class ProjectViewSet(viewsets.ModelViewSet):
    """ViewSet for Project model"""
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = ProjectFilter
    ordering_fields = ['created_at', 'start_date']
    ordering = ['-created_at']
    search_fields = ['title', 'client_name']
    
    def get_queryset(self):
        return Project.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Project created: {serializer.instance.title} by {self.request.user.username}")


    @action(detail=True, methods=['get'])
    def feasibility(self, request, pk=None):
        from django.core.exceptions import ValidationError
        from .services.project_feasibility import generate_financial_metrics

        try:
            data = generate_financial_metrics(self.get_object())
        except ValidationError as error:
            return Response({'detail': ' '.join(error.messages)}, status=400)
        return Response(data)

    @action(detail=True, methods=['get', 'post'], url_path=r'cash-flows/(?P<kind>revenue|expense)')
    def cash_flows(self, request, pk=None, kind=None):
        project, queryset, serializer_class = self._cash_flow_context(kind)
        serializer = serializer_class(queryset, many=True) if request.method == 'GET' else serializer_class(
            data=request.data, context={'project': project},
        )
        if request.method == 'GET':
            return Response(serializer.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(project=project)
        return Response(serializer.data, status=201)

    @action(detail=True, methods=['patch', 'delete'], url_path=r'cash-flows/(?P<kind>revenue|expense)/(?P<item_id>\d+)')
    def cash_flow(self, request, pk=None, kind=None, item_id=None):
        from django.shortcuts import get_object_or_404

        project, queryset, serializer_class = self._cash_flow_context(kind)
        item = get_object_or_404(queryset, pk=item_id)
        if request.method == 'DELETE':
            item.delete()
            return Response(status=204)
        serializer = serializer_class(item, data=request.data, partial=True, context={'project': project})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def _cash_flow_context(self, kind):
        project = self.get_object()
        if kind == 'revenue':
            return project, project.revenues.all(), ProjectRevenueSerializer
        return project, project.expenses.all(), ProjectExpenseSerializer


class ReportGenerateView(APIView):
    """Generate a new report snapshot"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        period_start = request.query_params.get('from')
        period_end = request.query_params.get('to')
        
        if not period_start or not period_end:
            return Response(
                {'error': 'Both "from" and "to" query parameters are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            period_start = datetime.strptime(period_start, '%Y-%m-%d').date()
            period_end = datetime.strptime(period_end, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if period_end < period_start:
            return Response({'error': 'Invalid date range'}, status=status.HTTP_400_BAD_REQUEST)

        report = create_report_snapshot(
            request.user, period_start, period_end, f"Report: {period_start} to {period_end}",
        )
        serializer = ReportSnapshotSerializer(report)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ReportListView(APIView):
    """List all reports for the authenticated user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        reports = ReportSnapshot.objects.filter(user=request.user)
        
        # Apply filters
        filterset = ReportSnapshotFilter(request.GET, queryset=reports)
        reports = filterset.qs
        
        serializer = ReportSnapshotSerializer(reports, many=True)
        return Response(serializer.data)


class ReportTotalsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reports = ReportSnapshotFilter(request.GET, queryset=ReportSnapshot.objects.filter(user=request.user)).qs
        return Response(totals_for_report_periods(request.user, reports))


class ReportDetailView(APIView):
    """Get detailed report with analysis"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, id):
        try:
            report = ReportSnapshot.objects.get(id=id, user=request.user)
        except ReportSnapshot.DoesNotExist:
            return Response(
                {'error': 'Report not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ReportSnapshotSerializer(report)
        
        # Add analysis
        base_currency = report.base_currency or 'USD'
        analysis = {
            'summary': {
                'total_income': float(report.total_income),
                'total_expense': float(report.total_expense),
                'net_balance': float(report.net_balance),
                'base_currency': base_currency,
                'saving_rate': float((report.net_balance / report.total_income * 100)) if report.total_income > 0 else 0,
            },
            'top_expense_category': report.snapshot_details.get('top_expense_category'),
            'top_income_source': report.snapshot_details.get('top_income_source'),
            'goal_progress': report.goal_progress,
            'legacy_snapshot': not bool(report.snapshot_details),
        }
        for key in ('top_expense_category', 'top_income_source'):
            if analysis[key]:
                analysis[key] = {**analysis[key], 'total': float(analysis[key]['total'])}

        return Response({'report': serializer.data, 'analysis': analysis})


class AnalyticsSummaryView(APIView):
    """Get analytics summary"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from .services.currency_exchange import sum_in_currency, user_currency
        from .services.financial_health import financial_health

        user = request.user
        today = user_today(user)
        start, end, previous_start, previous_end = month_to_date_periods(today)
        comparison = compare_periods(user, start, end, previous_start, previous_end)
        income = comparison['current']['income']
        expense = comparison['current']['expense']
        net = comparison['current']['net']
        average_expense = expense / ((end - start).days + 1)
        saving_rate = (net / income) * 100 if income else None
        cashflow_trend = calculate_cashflow_trend(user, start, end)
        goals = list(Goal.objects.filter(user=user))
        goal_progress_summary = [
            {'id': goal.pk, 'title': goal.title, 'progress_percentage': float(goal.progress_percentage),
             'current_amount': str(goal.current_amount), 'target_amount': str(goal.target_amount),
             'days_remaining': goal.days_remaining, 'currency': goal.currency}
            for goal in goals if goal.status == 'active'
        ]
        goal_rate = sum(goal.status == 'achieved' for goal in goals) * 100 / len(goals) if goals else 0
        budgets = Budget.objects.filter(user=user, is_active=True, start_date__lte=today, end_date__gte=today)
        adherence = [max(0, 100 - max(0, budget.progress_percentage - 100) * 2) for budget in budgets]
        health = financial_health(
            income, expense, goal_completion=goal_rate,
            budget_adherence=sum(adherence) / len(adherence) if adherence else 0,
        )

        base_currency = user_currency(user)
        all_time_total_income, all_time_total_expense = (
            sum_in_currency(model.objects.filter(user=user, date__lte=today)
                            .values_list('amount', 'currency', 'date'), base_currency)
            for model in (IncomeEntry, ExpenseEntry)
        )
        projected_income = predict_future_income(user, 1)['predictions'][0]['predicted_income']
        projected_expense = predict_future_expenses(user, 1)['predictions'][0]['predicted_expense']
        projected_cashflow = (
            projected_income - projected_expense
            if projected_income is not None and projected_expense is not None else None
        )
        entries = [
            entry for model in (IncomeEntry, ExpenseEntry)
            for entry in model.objects.filter(user=user, date__lte=today).order_by('-date', '-created_at')[:5]
        ]
        recent_activity = [
            {'title': 'Income Entry' if isinstance(entry, IncomeEntry) else 'Expense Entry',
             'description': f'{entry.amount} {entry.currency} - {entry.date}',
             'date': entry.date.isoformat(), 'type': 'income' if isinstance(entry, IncomeEntry) else 'expense'}
            for entry in sorted(entries, key=lambda entry: entry.date, reverse=True)[:10]
        ]

        return Response({
            'base_currency': base_currency,
            'period': start.strftime('%B %Y'),
            'user': {
                'username': request.user.username,
                'full_name': getattr(request.user.profile, 'full_name', '') if hasattr(request.user, 'profile') else '',
            },
            'metrics': {
                'saving_rate': saving_rate,
                'net_income': net,
                'average_expense': average_expense,
                'total_income': income,
                'total_expense': expense,
                'income_growth': comparison.get('changes', {}).get('income_percentage', 0),
            },
            'all_time': {
                'total_income': float(all_time_total_income),
                'total_expense': float(all_time_total_expense),
                'net_income': float(all_time_total_income - all_time_total_expense),
            },
            'financial_health': health,
            'cashflow': {
                'trend': cashflow_trend
            },
            'recent_activity': recent_activity,
            'forecast': {
                'projected_cashflow': projected_cashflow,
                'status': 'estimated' if projected_cashflow is not None else 'insufficient_data'
            },
            'trend_charts': {
                'cashflow_trend': cashflow_trend
            },
            'goal_progress_summary': goal_progress_summary,
            'comparison': comparison
        })


class AnalyticsInsightsView(APIView):
    """Get analytics insights"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        insights = generate_insights(request.user)
        return Response({
            'insights': insights,
            'count': len(insights)
        })


class InsightsActiveView(APIView):
    """Get active insights/recommendations"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        insights = generate_insights(request.user)
        return Response({
            'insights': insights,
            'count': len(insights)
        })


class PredictiveAnalyticsView(APIView):
    """Get predictive analytics"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get predictions for income, expenses, and goals"""
        try:
            months_ahead = int(request.query_params.get('months', 3))
        except (TypeError, ValueError):
            months_ahead = 0
        if not 1 <= months_ahead <= 24:
            return Response({'error': 'Months must be between 1 and 24.'}, status=400)
        
        income_predictions = predict_future_income(request.user, months_ahead)
        expense_predictions = predict_future_expenses(request.user, months_ahead)
        
        # Get goal predictions
        goals = Goal.objects.filter(user=request.user, status='active')
        goal_predictions = []
        for goal in goals:
            prediction = predict_goal_achievement(request.user, goal)
            goal_predictions.append({
                'goal_id': goal.id,
                'goal_title': goal.title,
                **prediction
            })
        
        return Response({
            'income_predictions': income_predictions,
            'expense_predictions': expense_predictions,
            'goal_predictions': goal_predictions
        })


class DataExportView(APIView):
    """Advanced export user data to Excel, CSV, or JSON"""
    permission_classes = [IsAuthenticated]
    # Use JSONRenderer for error responses, but we return HttpResponse directly for binary files
    renderer_classes = [JSONRenderer]
    
    def perform_content_negotiation(self, request, force=False):
        # This endpoint uses "format" for the downloadable file type.
        renderer = JSONRenderer()
        return renderer, renderer.media_type

    def get(self, request):
        """Export user data in selected format"""
        from core.services.export_service import ExportService
        from django.http import HttpResponse
        from datetime import datetime
        
        logger.info(f"DataExportView.get called - User: {request.user.username}, Path: {request.path}, Query: {dict(request.query_params)}")
        
        # Get parameters
        export_format = request.query_params.get('format', 'json').lower()
        logger.info(f"Export format: {export_format}")
        include_goals = request.query_params.get('include_goals', 'true').lower() == 'true'
        include_income = request.query_params.get('include_income', 'true').lower() == 'true'
        include_expenses = request.query_params.get('include_expenses', 'true').lower() == 'true'
        include_budgets = request.query_params.get('include_budgets', 'true').lower() == 'true'
        include_invoices = request.query_params.get('include_invoices', 'true').lower() == 'true'
        include_projects = request.query_params.get('include_projects', 'true').lower() == 'true'
        include_reports = request.query_params.get('include_reports', 'false').lower() == 'true'
        include_debts = request.query_params.get('include_debts', 'true').lower() == 'true'
        include_subscriptions = request.query_params.get('include_subscriptions', 'true').lower() == 'true'
        include_assets = request.query_params.get('include_assets', 'true').lower() == 'true'
        
        # Date range (optional)
        date_from = None
        date_to = None
        if request.query_params.get('date_from'):
            try:
                date_from = datetime.strptime(request.query_params.get('date_from'), '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid start date'}, status=400)
        if request.query_params.get('date_to'):
            try:
                date_to = datetime.strptime(request.query_params.get('date_to'), '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': 'Invalid end date'}, status=400)
        
        # Validate format
        if export_format not in ['excel', 'csv', 'json']:
            return Response(
                {'error': f'Invalid export format: {export_format}. Must be excel, csv, or json'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            logger.info(f"Export request - Format: {export_format}, User: {request.user.username}")
            if export_format == 'excel':
                # Export to Excel
                logger.info("Starting Excel export...")
                excel_buffer = ExportService.export_to_excel(
                    user=request.user,
                    include_goals=include_goals,
                    include_income=include_income,
                    include_expenses=include_expenses,
                    include_budgets=include_budgets,
                    include_invoices=include_invoices,
                    include_projects=include_projects,
                    include_reports=include_reports,
                    include_debts=include_debts,
                    include_subscriptions=include_subscriptions,
                    include_assets=include_assets,
                    date_from=date_from,
                    date_to=date_to
                )
                logger.info(f"Excel export completed, buffer size: {len(excel_buffer.getvalue())}")
                
                # Get buffer content
                excel_content = excel_buffer.getvalue()  # Use getvalue() instead of read() to avoid consuming buffer
                response = HttpResponse(
                    excel_content,
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                filename = f"finance_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                logger.info(f"Returning Excel response, filename: {filename}")
                return response
            
            elif export_format == 'csv':
                # Export to CSV (return ZIP with multiple files)
                import zipfile
                import io as io_module
                
                csv_files = ExportService.export_to_csv(
                    user=request.user,
                    include_goals=include_goals,
                    include_income=include_income,
                    include_expenses=include_expenses,
                    include_budgets=include_budgets,
                    include_invoices=include_invoices,
                    include_projects=include_projects,
                    include_reports=include_reports,
                    include_debts=include_debts,
                    include_subscriptions=include_subscriptions,
                    include_assets=include_assets,
                    date_from=date_from,
                    date_to=date_to,
                    separate_files=True
                )
                
                # Create ZIP file
                zip_buffer = io_module.BytesIO()
                with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                    for name, csv_buffer in csv_files.items():
                        zip_file.writestr(f"{name}.csv", csv_buffer if isinstance(csv_buffer, str) else csv_buffer.getvalue())
                
                response = HttpResponse(
                    zip_buffer.getvalue(),
                    content_type='application/zip'
                )
                filename = f"finance_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.zip"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            
            else:  # JSON
                # Export to JSON
                data = ExportService.export_to_json(
                    user=request.user,
                    include_goals=include_goals,
                    include_income=include_income,
                    include_expenses=include_expenses,
                    include_budgets=include_budgets,
                    include_invoices=include_invoices,
                    include_projects=include_projects,
                    include_reports=include_reports,
                    include_debts=include_debts,
                    include_subscriptions=include_subscriptions,
                    include_assets=include_assets,
                    date_from=date_from,
                    date_to=date_to
                )
                
                response = Response(json.loads(json.dumps(data, default=str)))
                filename = f"finance_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
        
        except ValueError as e:
            logger.error(f"Export validation error: {e}", exc_info=True)
            from django.http import JsonResponse
            return JsonResponse(
                {'error': f'Invalid export parameters: {str(e)}'},
                status=400
            )
        except Exception as e:
            logger.error(f"Export error: {e}", exc_info=True)
            # Return JSON error response (not blob) so frontend can parse it
            from django.http import JsonResponse
            return JsonResponse(
                {'error': f'Failed to export data: {str(e)}'},
                status=500
            )


class DataImportView(APIView):
    """Import user data from Excel, CSV, or JSON files"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Import data from uploaded file"""
        from core.services.import_service import ImportService
        
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No file provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        file = request.FILES['file']
        merge_strategy = request.data.get('merge_strategy', 'smart')  # smart, replace, add
        
        # Validate merge strategy
        if merge_strategy not in ['smart', 'replace', 'add']:
            merge_strategy = 'smart'
        
        # Validate file size (max 50MB)
        MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
        if file.size > MAX_FILE_SIZE:
            return Response(
                {'error': f'File size exceeds maximum allowed size of {MAX_FILE_SIZE / (1024*1024):.0f}MB'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Detect file type
        filename = file.name.lower()
        file_content = file.read()
        
        # Validate file is not empty
        if len(file_content) == 0:
            return Response(
                {'error': 'File is empty'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            if filename.endswith('.xlsx') or filename.endswith('.xls'):
                # Excel file
                result = ImportService.import_from_excel(
                    user=request.user,
                    file_content=file_content,
                    merge_strategy=merge_strategy
                )
            
            elif filename.endswith('.csv'):
                # CSV file
                result = ImportService.import_from_csv(
                    user=request.user,
                    file_content=file_content,
                    filename=file.name,
                    merge_strategy=merge_strategy
                )
            
            elif filename.endswith('.json'):
                # JSON file
                result = ImportService.import_from_json(
                    user=request.user,
                    file_content=file_content,
                    merge_strategy=merge_strategy
                )
            
            else:
                return Response(
                    {'error': 'Unsupported file format. Please use .xlsx, .csv, or .json'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Calculate totals
            total_added = sum(sum(v.values()) if isinstance(v, dict) else v for v in result['added'].values())
            total_updated = sum(sum(v.values()) if isinstance(v, dict) else v for v in result['updated'].values())
            
            return Response({
                'success': True,
                'message': f'Import completed: {total_added} added, {total_updated} updated',
                'results': result,
                'summary': {
                    'total_added': total_added,
                    'total_updated': total_updated,
                    'total_errors': len(result['errors'])
                }
            }, status=status.HTTP_200_OK)
        
        except ValueError as e:
            logger.error(f"Import validation error: {e}", exc_info=True)
            return Response(
                {'error': f'Invalid data format: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Import error: {e}", exc_info=True)
            return Response(
                {'error': f'Failed to import data: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BankStatementPreviewView(APIView):
    """Preview an uploaded bank-statement CSV: detected headers + sample rows."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    def post(self, request):
        from core.services import bank_statement_import

        if 'file' not in request.FILES:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
        file = request.FILES['file']
        if not file.name.lower().endswith('.csv'):
            return Response({'error': 'Please upload a .csv file'}, status=status.HTTP_400_BAD_REQUEST)
        if file.size > self.MAX_FILE_SIZE:
            return Response({'error': 'File too large (max 10MB)'}, status=status.HTTP_400_BAD_REQUEST)

        content = file.read()
        if not content:
            return Response({'error': 'File is empty'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            data = bank_statement_import.preview(content)
        except Exception as e:
            logger.error(f"Bank statement preview error: {e}", exc_info=True)
            return Response({'error': f'Could not read CSV: {e}'}, status=status.HTTP_400_BAD_REQUEST)
        if not data['headers']:
            return Response({'error': 'No columns detected in the CSV'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(data, status=status.HTTP_200_OK)


class BankStatementImportView(APIView):
    """Commit a mapped bank-statement CSV into income/expense entries."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

    def post(self, request):
        from core.services import bank_statement_import

        if 'file' not in request.FILES:
            return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
        file = request.FILES['file']
        if not file.name.lower().endswith('.csv'):
            return Response({'error': 'Please upload a .csv file'}, status=status.HTTP_400_BAD_REQUEST)
        if file.size > self.MAX_FILE_SIZE:
            return Response({'error': 'File too large (max 10MB)'}, status=status.HTTP_400_BAD_REQUEST)

        # Mapping fields arrive as multipart form fields alongside the file.
        def _flag(name, default):
            val = request.data.get(name)
            if val is None:
                return default
            return str(val).lower() in ('1', 'true', 'yes', 'on')

        mapping = {
            'date_column': request.data.get('date_column'),
            'description_column': request.data.get('description_column'),
            'amount_column': request.data.get('amount_column'),
            'sign_rule': request.data.get('sign_rule', 'negative_expense'),
            'date_format': request.data.get('date_format') or None,
            'currency': request.data.get('currency') or None,
            'expense_category': request.data.get('expense_category') or None,
            'income_source': request.data.get('income_source') or None,
            'skip_duplicates': _flag('skip_duplicates', True),
        }

        content = file.read()
        if not content:
            return Response({'error': 'File is empty'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = bank_statement_import.import_bank_statement(request.user, content, mapping)
        except Exception as e:
            logger.error(f"Bank statement import error: {e}", exc_info=True)
            return Response({'error': f'Failed to import: {e}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        total = result['income_added'] + result['expense_added']
        return Response({
            'success': True,
            'message': (
                f"Imported {total} transactions "
                f"({result['income_added']} income, {result['expense_added']} expense); "
                f"{result['skipped_duplicates']} duplicates skipped."
            ),
            'summary': result,
        }, status=status.HTTP_200_OK)


class AutoReportSettingsView(APIView):
    """Manage auto report settings"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get auto report settings"""
        settings, created = AutoReportSettings.objects.get_or_create(
            user=request.user,
            defaults={'enabled': False}
        )
        return Response({
            'enabled': settings.enabled,
            'created_at': settings.created_at,
            'updated_at': settings.updated_at
        })
    
    def post(self, request):
        """Enable/disable auto reports"""
        enabled = request.data.get('enabled', False)
        settings, created = AutoReportSettings.objects.get_or_create(
            user=request.user,
            defaults={'enabled': enabled}
        )
        
        if not created:
            settings.enabled = enabled
            settings.save()
        
        return Response({
            'message': 'Auto report settings updated successfully',
            'enabled': settings.enabled
        })


class ProfileView(APIView):
    """Retrieve and update authenticated user profile and preferences."""
    permission_classes = [IsAuthenticated]

    def _serialize_basic(self, user):
        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={'full_name': user.username, 'role': 'member'}
        )
        preferences, _ = UserPreferences.objects.get_or_create(
            user=user,
            defaults={'default_currency': 'USD'}
        )
        auto_reports, _ = AutoReportSettings.objects.get_or_create(
            user=user,
            defaults={'enabled': False}
        )

        return profile, preferences, auto_reports

    def _serialize(self, user):
        profile, preferences, auto_reports = self._serialize_basic(user)

        return {
            'username': user.username,
            'email': user.email,
            'full_name': profile.full_name,
            'role': profile.role,
            'default_currency': preferences.default_currency,
            'timezone': preferences.timezone,
            'date_format': preferences.date_format,
            'number_format': preferences.number_format,
            'auto_reports_enabled': auto_reports.enabled,
        }

    def get(self, request):
        username = request.query_params.get('username')
        if username is not None:
            username = username.strip()
            if not username:
                return Response({'available': False, 'reason': 'blank'}, status=status.HTTP_400_BAD_REQUEST)
            exists = User.objects.filter(username__iexact=username).exclude(pk=request.user.pk).exists()
            return Response({'available': not exists})

        return Response(self._serialize(request.user))

    def patch(self, request):
        user = request.user
        profile, preferences, auto_reports = self._serialize_basic(user)

        full_name = request.data.get('full_name')
        if full_name is not None:
            profile.full_name = full_name
            profile.save()

        username = request.data.get('username')
        if username is not None:
            username = username.strip()
            if not username:
                return Response({'error': 'Username cannot be blank'}, status=status.HTTP_400_BAD_REQUEST)
            if User.objects.filter(username__iexact=username).exclude(pk=user.pk).exists():
                return Response({'error': 'Username already taken'}, status=status.HTTP_400_BAD_REQUEST)
            user.username = username
            user.save(update_fields=['username'])

        email = request.data.get('email')
        if email is not None:
            user.email = email
            user.save(update_fields=['email'])

        pref_payload = {}
        for field in ['default_currency', 'timezone', 'date_format', 'number_format']:
            if field in request.data:
                pref_payload[field] = request.data[field]

        if pref_payload:
            serializer = UserPreferencesSerializer(
                preferences,
                data=pref_payload,
                partial=True
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()

        auto_reports_enabled = request.data.get('auto_reports_enabled')
        if auto_reports_enabled is not None:
            if isinstance(auto_reports_enabled, str):
                auto_reports_enabled = auto_reports_enabled.lower() in ['true', '1', 'yes', 'on']
            auto_reports.enabled = bool(auto_reports_enabled)
            auto_reports.save(update_fields=['enabled'])

        password = request.data.get('password')
        if password:
            if len(password) < 8:
                return Response(
                    {'error': 'Password must be at least 8 characters'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.set_password(password)
            user.save(update_fields=['password'])

        return Response(self._serialize(user))


class UserPreferencesViewSet(viewsets.ModelViewSet):
    """ViewSet for UserPreferences"""
    serializer_class = UserPreferencesSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserPreferences.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    def get_object(self):
        """Get or create preferences"""
        obj, created = UserPreferences.objects.get_or_create(
            user=self.request.user,
            defaults={'default_currency': 'USD'}
        )
        return obj


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet for Notification"""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = NotificationFilter    
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    search_fields = ['title', 'message']
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)
    
    @action(detail=True, methods=['patch'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        serializer = self.get_serializer(notification)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get count of unread notifications"""
        count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
        return Response({'unread_count': count})


class BudgetViewSet(viewsets.ModelViewSet):
    """ViewSet for Budget"""
    serializer_class = BudgetSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = BudgetFilter
    ordering_fields = ['created_at', 'start_date']
    ordering = ['-created_at']
    search_fields = ['name']
    
    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        return Response(budget_summary(queryset, request.user))

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Budget created: {serializer.instance.name} by {self.request.user.username}")


class InvoiceViewSet(viewsets.ModelViewSet):
    """ViewSet for Invoice"""
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = InvoiceFilter
    ordering_fields = ['issue_date', 'due_date', 'created_at']
    ordering = ['-issue_date']
    search_fields = ['invoice_number', 'client_name']
    
    def get_queryset(self):
        return Invoice.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        return Response(invoice_summary(queryset, request.user))

    def perform_create(self, serializer):
        # Generate invoice number if not provided
        if not serializer.validated_data.get('invoice_number'):
            last_invoice = Invoice.objects.filter(user=self.request.user).order_by('-id').first()
            if last_invoice:
                try:
                    last_num = int(last_invoice.invoice_number.split('-')[-1])
                    new_num = last_num + 1
                except:
                    new_num = 1
            else:
                new_num = 1
            invoice_number = f"INV-{timezone.now().year}-{str(new_num).zfill(4)}"
            serializer.save(user=self.request.user, invoice_number=invoice_number)
        else:
            serializer.save(user=self.request.user)
        logger.info(f"Invoice created: {serializer.instance.invoice_number} by {self.request.user.username}")
    
    @action(detail=False, methods=['get'])
    def for_subscription(self, request):
        invoices = self.get_queryset().filter(subscription_id=request.query_params.get('subscription'))
        page = self.paginate_queryset(invoices)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @action(detail=True, methods=['patch'])
    def mark_paid(self, request, pk=None):
        """Mark invoice as paid"""
        invoice = self.get_object()
        if invoice.status == 'paid':
            return Response(self.get_serializer(invoice).data)
        if invoice.status == 'cancelled':
            return Response({'error': 'A cancelled invoice cannot be marked paid.'}, status=400)
        invoice.status = 'paid'
        invoice.paid_date = user_today(request.user)
        invoice.save()
        logger.info(f"Invoice {invoice.invoice_number} marked as paid by {request.user.username}")
        serializer = self.get_serializer(invoice)
        return Response(serializer.data)


class UserBehaviorView(APIView):
    """Get user behavior profile"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Cache key
        cache_key = f'user_behavior_{request.user.id}'
        
        # Try to get from cache
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)
        
        from .services.ml_learning import UserBehaviorLearner
        
        learner = UserBehaviorLearner(request.user)
        learner.learn_all()  # Update profile
        
        try:
            profile = UserBehaviorProfile.objects.get(user=request.user)
            serializer = UserBehaviorProfileSerializer(profile)
            data = serializer.data
            
            # Cache for 30 minutes
            cache.set(cache_key, data, 60 * 30)
            
            return Response(data)
        except UserBehaviorProfile.DoesNotExist:
            return Response(
                {'error': 'Behavior profile not found. Please try again.'},
                status=status.HTTP_404_NOT_FOUND
            )


class RecommendationsView(APIView):
    """Get AI recommendations for user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.utils import timezone
        
        # Get unread recommendations that haven't expired
        recommendations = UserRecommendation.objects.filter(
            user=request.user,
            is_read=False
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).order_by('-priority', '-created_at')[:20]
        
        serializer = UserRecommendationSerializer(recommendations, many=True)
        return Response(serializer.data)


class RecommendationDetailView(APIView):
    """Mark recommendation as read/applied or provide feedback"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, recommendation_id):
        """Mark recommendation as read/applied or provide feedback"""
        try:
            recommendation = UserRecommendation.objects.get(
                id=recommendation_id,
                user=request.user
            )
        except UserRecommendation.DoesNotExist:
            return Response(
                {'error': 'Recommendation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        recommendation.is_read = True
        if request.data.get('applied'):
            recommendation.is_applied = True
        if request.data.get('feedback'):
            recommendation.user_feedback = request.data['feedback']
        recommendation.save()
        
        serializer = UserRecommendationSerializer(recommendation)
        return Response(serializer.data)


class AdminReportsView(APIView):
    """Get AI reports for project owner"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Check if user is owner
        if not hasattr(request.user, 'profile') or request.user.profile.role != 'owner':
            return Response(
                {'error': 'Only project owners can access this endpoint'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        period_days = int(request.query_params.get('period_days', 30))
        
        # Cache key
        cache_key = f'admin_report_{period_days}'
        
        # Try to get from cache
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)
        
        from .services.ml_learning import AdminReportGenerator
        
        generator = AdminReportGenerator()
        report_data = generator.generate_user_behavior_report(period_days=period_days)
        
        # Save report to database
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=period_days)
        
        admin_report = AdminReport.objects.create(
            report_type='user_behavior',
            title=f"User Behavior Report - {start_date} to {end_date}",
            summary=report_data['summary'],
            key_metrics=report_data['key_metrics'],
            insights=report_data['insights'],
            recommendations=report_data['recommendations'],
            charts_data=report_data['charts_data'],
            period_start=start_date,
            period_end=end_date
        )
        
        serializer = AdminReportSerializer(admin_report)
        data = serializer.data
        
        # Cache for 1 hour
        cache.set(cache_key, data, 60 * 60)
        
        return Response(data)


class AIPredictionView(APIView):
    """Get AI predictions for expenses or income"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get predictions for expenses or income"""
        prediction_type = request.query_params.get('type', 'expense')  # 'expense' or 'income'
        try:
            days = int(request.query_params.get('days', 30))
        except (TypeError, ValueError):
            days = 0
        
        if prediction_type not in ['expense', 'income']:
            return Response(
                {'error': 'Invalid prediction type. Use "expense" or "income".'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if days < 1 or days > 365:
            return Response(
                {'error': 'Days must be between 1 and 365.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from .services.ml_learning import NeuralNetworkTrainer
        
        trainer = NeuralNetworkTrainer()
        predictions = trainer.predict_with_saved_model(
            user=request.user,
            model_type=prediction_type,
            days_ahead=days
        )
        
        if not predictions:
            return Response(
                {'error': 'Unable to generate predictions. Insufficient data or model not available.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get model accuracy
        accuracy = trainer.get_model_accuracy(request.user, prediction_type)
        
        return Response({
            'type': prediction_type,
            'days_ahead': days,
            'predictions': predictions['predictions'],
            'model_accuracy': accuracy,
            'total_predicted': sum(predictions['predictions']),
            'average_daily': sum(predictions['predictions']) / len(predictions['predictions']) if predictions['predictions'] else 0
        })


class DebtViewSet(viewsets.ModelViewSet):
    """ViewSet for Debt - Islamic system (no interest)"""
    serializer_class = DebtSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = DebtFilter
    ordering_fields = ['created_at', 'start_date', 'due_date', 'total_amount']
    ordering = ['-created_at']
    search_fields = ['name', 'notes']
    
    def get_queryset(self):
        return Debt.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        # Set remaining_amount to total_amount if not provided
        if 'remaining_amount' not in serializer.validated_data:
            serializer.validated_data['remaining_amount'] = serializer.validated_data['total_amount']
        serializer.save(user=self.request.user)
        logger.info(f"Debt created: {serializer.instance.name} by {self.request.user.username}")
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary of all debts"""
        return Response(get_debt_summary(request.user))

    @action(detail=False, methods=['get'])
    def upcoming_payments(self, request):
        """Get upcoming debt payments"""
        today = user_today(request.user)
        end = today + timedelta(days=30)
        debts = [
            debt for debt in self.get_queryset().filter(is_active=True)
            if debt.next_payment_date and debt.next_payment_date <= end
        ]

        serializer = self.get_serializer(debts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """Get overdue debts"""
        debts = self.get_queryset().filter(is_active=True)
        overdue_debts = [debt for debt in debts if debt.is_overdue]
        
        serializer = self.get_serializer(overdue_debts, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def payoff_schedule(self, request, pk=None):
        """Get payoff schedule for a debt"""
        debt = self.get_object()
        
        if not debt.monthly_payment or debt.monthly_payment == 0:
            return Response(
                {'error': 'Monthly payment not set for this debt'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result = calculate_debt_payoff_timeline(request.user, debt)
        return Response({
            **result,
            'total_amount': str(debt.total_amount),
            'remaining_amount': str(debt.remaining_amount),
            'monthly_payment': str(debt.monthly_payment),
            'schedule': result['timeline'],
        })


class DebtPaymentViewSet(viewsets.ModelViewSet):
    """ViewSet for DebtPayment - Islamic system (no interest)"""
    serializer_class = DebtPaymentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = DebtPaymentFilter
    ordering_fields = ['payment_date', 'created_at']
    ordering = ['-payment_date']
    search_fields = ['notes']
    
    def get_queryset(self):
        # Only show payments for debts owned by the user
        return DebtPayment.objects.filter(debt__user=self.request.user)
    
    def perform_create(self, serializer):
        debt = serializer.validated_data['debt']
        # Verify debt belongs to user
        if debt.user != self.request.user:
            raise serializers.ValidationError('Debt does not belong to user')
        
        serializer.save()
        logger.info(f"Debt payment created: {serializer.instance.amount} for {debt.name} by {self.request.user.username}")
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Create multiple payments at once"""
        payments_data = request.data.get('payments', [])
        
        if not payments_data:
            return Response(
                {'error': 'No payments provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_payments = []
        errors = []
        
        for idx, payment_data in enumerate(payments_data):
            serializer = self.get_serializer(data=payment_data)
            if serializer.is_valid():
                debt = serializer.validated_data['debt']
                if debt.user != request.user:
                    errors.append({
                        'index': idx,
                        'error': 'Debt does not belong to user'
                    })
                    continue
                
                serializer.save()
                created_payments.append(serializer.data)
            else:
                errors.append({
                    'index': idx,
                    'error': serializer.errors
                })
        
        return Response({
            'created': created_payments,
            'errors': errors,
            'total_created': len(created_payments),
            'total_errors': len(errors)
        }, status=status.HTTP_201_CREATED if created_payments else status.HTTP_400_BAD_REQUEST)


class DebtAnalysisView(APIView):
    """Debt analysis endpoint"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get comprehensive debt analysis"""
        analysis_type = request.query_params.get('type', 'summary')
        
        if analysis_type == 'summary':
            summary = get_debt_summary(request.user)
            return Response(summary)
        
        elif analysis_type == 'debt_to_income':
            ratio = calculate_debt_to_income_ratio(request.user)
            return Response(ratio)
        
        elif analysis_type == 'payoff_strategy':
            strategy = suggest_debt_payoff_strategy(request.user)
            return Response(strategy)
        
        elif analysis_type == 'priority':
            priority_debts = identify_high_priority_debts(request.user)
            serializer = DebtSerializer(priority_debts, many=True)
            return Response({
                'debts': serializer.data,
                'count': len(priority_debts)
            })
        
        else:
            return Response(
                {'error': 'Invalid analysis type. Use: summary, debt_to_income, payoff_strategy, priority'},
                status=status.HTTP_400_BAD_REQUEST
            )


class RecurringInvoiceViewSet(viewsets.ModelViewSet):
    """ViewSet for RecurringInvoice/Subscription"""
    serializer_class = RecurringInvoiceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = RecurringInvoiceFilter
    ordering_fields = ['next_due_date', 'start_date', 'amount', 'created_at']
    ordering = ['next_due_date']
    search_fields = ['name', 'description', 'provider_name', 'notes']
    
    def get_queryset(self):
        return RecurringInvoice.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        # Set next_due_date to start_date if not provided
        if 'next_due_date' not in serializer.validated_data:
            serializer.validated_data['next_due_date'] = serializer.validated_data['start_date']
        serializer.save(user=self.request.user)
        logger.info(f"Recurring invoice created: {serializer.instance.name} by {self.request.user.username}")
    
    @action(detail=True, methods=['post'])
    def generate_invoice(self, request, pk=None):
        """Generate an invoice for this subscription"""
        from .services.recurring_invoice_service import generate_subscription_occurrence

        invoice, expense = generate_subscription_occurrence(self.get_object())
        if invoice:
            return Response({
                'message': 'Invoice generated successfully',
                'invoice_id': invoice.id,
                'invoice_number': invoice.invoice_number,
                'expense_id': expense.id if expense else None
            }, status=status.HTTP_201_CREATED)
        
        return Response(
            {'error': 'Failed to generate invoice. Subscription may not be due or is inactive.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause a subscription"""
        subscription = self.get_object()
        if subscription.status == 'active':
            subscription.status = 'paused'
            subscription.is_active = False
            subscription.save()
            logger.info(f"Subscription {subscription.id} paused by {request.user.username}")
            return Response({'message': 'Subscription paused successfully'}, status=status.HTTP_200_OK)
        return Response({'message': 'Subscription is not active'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume a paused subscription"""
        subscription = self.get_object()
        if subscription.status == 'paused':
            subscription.status = 'active'
            subscription.is_active = True
            # Recalculate next_due_date if needed
            from .services.recurring_invoice_service import calculate_next_due_date
            today = timezone.now().date()
            if subscription.next_due_date < today:
                subscription.next_due_date = calculate_next_due_date(subscription) or subscription.start_date
            subscription.save()
            logger.info(f"Subscription {subscription.id} resumed by {request.user.username}")
            return Response({'message': 'Subscription resumed successfully'}, status=status.HTTP_200_OK)
        return Response({'message': 'Subscription is not paused'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a subscription"""
        subscription = self.get_object()
        if subscription.status not in ['cancelled', 'completed']:
            subscription.status = 'cancelled'
            subscription.is_active = False
            subscription.save()
            logger.info(f"Subscription {subscription.id} cancelled by {request.user.username}")
            return Response({'message': 'Subscription cancelled successfully'}, status=status.HTTP_200_OK)
        return Response({'message': 'Subscription is already cancelled or completed'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming subscriptions"""
        from .services.recurring_invoice_service import get_upcoming_subscriptions
        days = int(request.query_params.get('days', 7))
        subscriptions = get_upcoming_subscriptions(request.user, days)
        serializer = self.get_serializer(subscriptions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def due_soon(self, request):
        """Get subscriptions due soon (within 7 days)"""
        from .services.recurring_invoice_service import get_upcoming_subscriptions
        subscriptions = get_upcoming_subscriptions(request.user, days=7)
        serializer = self.get_serializer(subscriptions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        from .services.recurring_invoice_service import monthly_equivalent, occurrences_between
        from .services.currency_exchange import user_currency

        subscriptions = self.get_queryset()
        active = subscriptions.filter(is_active=True, status='active')
        today = user_today(request.user)
        horizon = today + timedelta(days=7)
        monthly = upcoming = Decimal('0')
        due_count = 0
        for sub in active:
            converted = convert_to_base_currency(sub.amount, sub.currency, request.user, today)
            monthly += monthly_equivalent(converted, sub)
            upcoming += converted * sum(1 for _ in occurrences_between(sub, today, horizon))
            if sub.next_due_date <= today and (not sub.end_date or sub.next_due_date <= sub.end_date):
                due_count += 1
        return Response({
            'total_subscriptions': subscriptions.count(),
            'active_subscriptions': active.count(),
            'paused_subscriptions': subscriptions.filter(status='paused').count(),
            'cancelled_subscriptions': subscriptions.filter(status='cancelled').count(),
            'total_monthly_amount': float(monthly),
            'total_upcoming_amount': float(upcoming),
            'due_count': due_count,
            'base_currency': user_currency(request.user),
        })


class AssetTypeViewSet(viewsets.ModelViewSet):
    """ViewSet for AssetType"""
    serializer_class = AssetTypeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']
    
    def get_queryset(self):
        return AssetType.objects.filter(user=self.request.user, is_active=True)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        logger.info(f"Asset type created: {serializer.instance.name} by {self.request.user.username}")


class AssetViewSet(viewsets.ModelViewSet):
    """ViewSet for Asset"""
    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_class = AssetFilter
    ordering_fields = ['purchase_date', 'current_value', 'created_at']
    ordering = ['-purchase_date']
    search_fields = ['name', 'description', 'location', 'serial_number']
    
    def get_queryset(self):
        return Asset.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        # Set current_value to purchase_price if not provided
        if 'current_value' not in serializer.validated_data:
            serializer.validated_data['current_value'] = serializer.validated_data['purchase_price']
        serializer.save(user=self.request.user)
        logger.info(f"Asset created: {serializer.instance.name} by {self.request.user.username}")
    
    @action(detail=True, methods=['post'])
    def update_value(self, request, pk=None):
        """Update asset current value"""
        asset = self.get_object()
        new_value = Decimal(str(request.data.get('value', 0)))
        reason = request.data.get('reason', 'manual')
        notes = request.data.get('notes', '')
        
        if new_value < 0:
            return Response(
                {'error': 'القيمة يجب أن تكون أكبر من أو تساوي الصفر'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create value history entry
        AssetValueHistory.objects.create(
            asset=asset,
            value_date=timezone.now().date(),
            value=new_value,
            currency=asset.currency,
            change_reason=reason,
            notes=notes
        )
        
        # Update asset
        old_value = asset.current_value
        asset.current_value = new_value
        asset.save()
        
        logger.info(f"Asset value updated: {asset.name} from {old_value} to {new_value} by {request.user.username}")
        
        return Response({
            'message': 'تم تحديث القيمة بنجاح',
            'old_value': float(old_value),
            'new_value': float(new_value),
            'change': float(new_value - old_value)
        })
    
    @action(detail=True, methods=['post'])
    def link_debt(self, request, pk=None):
        """Link asset to a debt"""
        asset = self.get_object()
        debt_id = request.data.get('debt_id')
        
        try:
            debt = Debt.objects.get(id=debt_id, user=request.user)
            asset.linked_debt = debt
            asset.save()
            logger.info(f"Asset {asset.name} linked to debt {debt.name} by {request.user.username}")
            return Response({'message': 'تم ربط الأصل بالدين بنجاح'}, status=status.HTTP_200_OK)
        except Debt.DoesNotExist:
            return Response(
                {'error': 'الدين غير موجود'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def unlink_debt(self, request, pk=None):
        """Unlink asset from debt"""
        asset = self.get_object()
        asset.linked_debt = None
        asset.save()
        logger.info(f"Asset {asset.name} unlinked from debt by {request.user.username}")
        return Response({'message': 'تم إلغاء ربط الأصل بالدين بنجاح'}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary of all assets"""
        assets = self.get_queryset()
        active_assets = assets.filter(status='active')
        
        total_value = Decimal('0')
        total_purchase_price = Decimal('0')
        total_net_value = Decimal('0')
        total_maintenance = Decimal('0')
        total_depreciation = Decimal('0')
        
        today = timezone.now().date()
        
        for asset in active_assets:
            # Convert to base currency
            converted_value = convert_to_base_currency(
                asset.current_value,
                asset.currency,
                request.user,
                today
            )
            converted_purchase = convert_to_base_currency(
                asset.purchase_price,
                asset.currency,
                request.user,
                asset.purchase_date
            )
            converted_maintenance = convert_to_base_currency(
                asset.total_maintenance_cost,
                asset.currency,
                request.user,
                today
            )
            converted_depreciation = convert_to_base_currency(
                asset.total_depreciation,
                asset.currency,
                request.user,
                today
            )
            
            total_value += converted_value
            total_purchase_price += converted_purchase
            total_maintenance += converted_maintenance
            total_depreciation += converted_depreciation
            total_net_value += convert_to_base_currency(asset.net_value, asset.currency, request.user, today)
        
        try:
            base_currency = request.user.preferences.default_currency
        except:
            base_currency = 'USD'
        
        # Count by type
        assets_by_type = {}
        for asset in active_assets:
            type_name = asset.asset_type.name if asset.asset_type else 'غير محدد'
            if type_name not in assets_by_type:
                assets_by_type[type_name] = {'count': 0, 'total_value': Decimal('0')}
            assets_by_type[type_name]['count'] += 1
            converted = convert_to_base_currency(
                asset.current_value,
                asset.currency,
                request.user,
                today
            )
            assets_by_type[type_name]['total_value'] += converted
        
        return Response({
            'total_assets': assets.count(),
            'active_assets': active_assets.count(),
            'total_value': float(total_value),
            'total_purchase_price': float(total_purchase_price),
            'total_net_value': float(total_net_value),
            'total_maintenance_cost': float(total_maintenance),
            'total_depreciation': float(total_depreciation),
            'total_appreciation': float(total_value - total_purchase_price),
            'assets_by_type': {k: {'count': v['count'], 'total_value': float(v['total_value'])} for k, v in assets_by_type.items()},
            'base_currency': base_currency
        })
    
    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Get assets grouped by type"""
        asset_type_id = request.query_params.get('type_id')
        if asset_type_id:
            assets = self.get_queryset().filter(asset_type_id=asset_type_id)
        else:
            assets = self.get_queryset()
        
        serializer = self.get_serializer(assets, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def depreciation_schedule(self, request, pk=None):
        """Get depreciation schedule for asset"""
        from .services.asset_service import get_depreciation_schedule
        asset = self.get_object()
        years = int(request.query_params.get('years', 5))
        
        schedule = get_depreciation_schedule(asset, years)
        return Response(schedule)
    
    @action(detail=True, methods=['post'])
    @transaction.atomic
    def calculate_depreciation(self, request, pk=None):
        """Calculate and record depreciation for asset"""
        from .services.asset_service import calculate_depreciation
        asset = self.get_object()
        method = request.data.get('method', 'straight_line')
        date = None
        if request.data.get('date'):
            from datetime import datetime
            date = datetime.strptime(request.data.get('date'), '%Y-%m-%d').date()
        
        dep_result = calculate_depreciation(asset, method, date)
        
        if not dep_result:
            return Response(
                {'error': 'لا يمكن حساب الإهلاك لهذا الأصل'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        amount = dep_result['depreciation_amount'].quantize(Decimal('0.01'))
        if amount < 0:
            return Response({'error': 'The requested date precedes recorded depreciation.'}, status=400)

        from .services.asset_service import sync_asset_costs

        depreciation = AssetDepreciation.objects.create(
            asset=asset,
            depreciation_date=date or user_today(asset.user),
            depreciation_amount=amount,
            remaining_value=dep_result['remaining_value'],
            method=method,
            notes=request.data.get('notes', ''),
        )
        sync_asset_costs(asset, maintenance=False)

        logger.info(f"Depreciation calculated for asset {asset.name} by {request.user.username}")
        
        return Response({
            'message': 'تم حساب الإهلاك بنجاح',
            'depreciation': {
                'id': depreciation.id,
                'amount': float(dep_result['depreciation_amount']),
                'remaining_value': float(dep_result['remaining_value']),
                'method': method
            }
        })
    
    @action(detail=True, methods=['post'])
    def add_value_history(self, request, pk=None):
        """Add value history entry for asset"""
        asset = self.get_object()
        value_date = request.data.get('value_date')
        value = Decimal(str(request.data.get('value', 0)))
        reason = request.data.get('reason', 'manual')
        notes = request.data.get('notes', '')
        
        if not value_date:
            return Response(
                {'error': 'تاريخ القيمة مطلوب'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from datetime import datetime
        try:
            value_date = datetime.strptime(value_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'صيغة التاريخ غير صحيحة. استخدم YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if value < 0:
            return Response(
                {'error': 'القيمة يجب أن تكون أكبر من أو تساوي الصفر'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create value history entry
        history = AssetValueHistory.objects.create(
            asset=asset,
            value_date=value_date,
            value=value,
            currency=asset.currency,
            change_reason=reason,
            notes=notes
        )
        
        logger.info(f"Value history added for asset {asset.name} by {request.user.username}")
        
        return Response({
            'message': 'تم إضافة سجل القيمة بنجاح',
            'history': {
                'id': history.id,
                'value_date': history.value_date.isoformat(),
                'value': float(history.value),
                'reason': history.change_reason
            }
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def maintenance_schedule(self, request, pk=None):
        """Get maintenance schedule for asset"""
        from .services.asset_service import get_maintenance_schedule
        asset = self.get_object()
        
        schedule = get_maintenance_schedule(asset)
        return Response(schedule)
    
    @action(detail=False, methods=['get'])
    def net_worth(self, request):
        """Get net worth (assets - debts)"""
        from .services.asset_service import get_asset_net_worth
        net_worth_data = get_asset_net_worth(request.user)
        return Response(net_worth_data)
    
    @action(detail=False, methods=['get'])
    def appreciation(self, request):
        """Get total appreciation over a period"""
        from .services.asset_service import calculate_total_appreciation
        period_days = int(request.query_params.get('period_days', 365))
        appreciation_data = calculate_total_appreciation(request.user, period_days)
        return Response(appreciation_data)
    
    @action(detail=False, methods=['get'])
    def insurance_expiry(self, request):
        """Get insurance policies expiring soon"""
        from .services.asset_service import check_insurance_expiry
        days = int(request.query_params.get('days', 30))
        expiring = check_insurance_expiry(request.user, days)
        return Response({'expiring_insurances': expiring})


class AssetValueHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for AssetValueHistory"""
    serializer_class = AssetValueHistorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['value_date', 'value']
    ordering = ['-value_date']
    
    def get_queryset(self):
        asset_id = self.request.query_params.get('asset_id')
        if asset_id:
            return AssetValueHistory.objects.filter(asset_id=asset_id, asset__user=self.request.user)
        return AssetValueHistory.objects.filter(asset__user=self.request.user)
    
    def perform_create(self, serializer):
        asset = serializer.validated_data['asset']
        if asset.user != self.request.user:
            raise serializers.ValidationError('لا يمكنك إضافة سجل قيمة لأصل لا يخصك')
        serializer.save()


class AssetMaintenanceViewSet(viewsets.ModelViewSet):
    """ViewSet for AssetMaintenance"""
    serializer_class = AssetMaintenanceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['maintenance_date', 'cost']
    ordering = ['-maintenance_date']
    
    def get_queryset(self):
        asset_id = self.request.query_params.get('asset_id')
        if asset_id:
            return AssetMaintenance.objects.filter(asset_id=asset_id, asset__user=self.request.user)
        return AssetMaintenance.objects.filter(asset__user=self.request.user)
    
    @transaction.atomic
    def perform_create(self, serializer):
        self._save_and_reconcile(serializer)

    @transaction.atomic
    def perform_update(self, serializer):
        self._save_and_reconcile(serializer)

    def _save_and_reconcile(self, serializer):
        from .services.asset_service import sync_asset_costs

        old_asset = serializer.instance.asset if serializer.instance else None
        asset = serializer.validated_data.get('asset', old_asset)
        if asset.user_id != self.request.user.pk:
            raise serializers.ValidationError({'asset': 'Asset does not belong to the user.'})
        serializer.save()
        sync_asset_costs(asset, depreciation=False)
        if old_asset and old_asset.pk != asset.pk:
            sync_asset_costs(old_asset, depreciation=False)

    @transaction.atomic
    def perform_destroy(self, instance):
        from .services.asset_service import sync_asset_costs

        asset = instance.asset
        instance.delete()
        sync_asset_costs(asset, depreciation=False)


class AssetDepreciationViewSet(viewsets.ModelViewSet):
    """ViewSet for AssetDepreciation"""
    serializer_class = AssetDepreciationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['depreciation_date', 'depreciation_amount']
    ordering = ['-depreciation_date']
    
    def get_queryset(self):
        asset_id = self.request.query_params.get('asset_id')
        if asset_id:
            return AssetDepreciation.objects.filter(asset_id=asset_id, asset__user=self.request.user)
        return AssetDepreciation.objects.filter(asset__user=self.request.user)
    
    @transaction.atomic
    def perform_create(self, serializer):
        self._save_and_reconcile(serializer)

    @transaction.atomic
    def perform_update(self, serializer):
        self._save_and_reconcile(serializer)

    def _save_and_reconcile(self, serializer):
        from .services.asset_service import sync_asset_costs

        old_asset = serializer.instance.asset if serializer.instance else None
        asset = serializer.validated_data.get('asset', old_asset)
        if asset.user_id != self.request.user.pk:
            raise serializers.ValidationError({'asset': 'Asset does not belong to the user.'})
        serializer.save()
        sync_asset_costs(asset, maintenance=False)
        if old_asset and old_asset.pk != asset.pk:
            sync_asset_costs(old_asset, maintenance=False)

    @transaction.atomic
    def perform_destroy(self, instance):
        from .services.asset_service import sync_asset_costs

        asset = instance.asset
        instance.delete()
        sync_asset_costs(asset, maintenance=False)


class AssetInsuranceViewSet(viewsets.ModelViewSet):
    """ViewSet for AssetInsurance"""
    serializer_class = AssetInsuranceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['expiry_date', 'premium_amount']
    ordering = ['-expiry_date']
    
    def get_queryset(self):
        asset_id = self.request.query_params.get('asset_id')
        if asset_id:
            return AssetInsurance.objects.filter(asset_id=asset_id, asset__user=self.request.user)
        return AssetInsurance.objects.filter(asset__user=self.request.user)
    
    def perform_create(self, serializer):
        asset = serializer.validated_data['asset']
        if asset.user != self.request.user:
            raise serializers.ValidationError('لا يمكنك إضافة تأمين لأصل لا يخصك')
        serializer.save()
