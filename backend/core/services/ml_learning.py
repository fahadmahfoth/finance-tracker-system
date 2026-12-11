"""
Machine Learning services for user behavior learning and recommendations
"""
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
from ..utils.dates import user_today
from .financial_health import financial_health
from django.utils import timezone
from django.db.models import Sum, Avg, Count, Q
from django.contrib.auth.models import User
import logging

logger = logging.getLogger('core')

from ..models import (
    IncomeEntry, ExpenseEntry, Goal, Budget, ActivityLog,
    UserBehaviorProfile, UserRecommendation, AdminReport, MLModel
)
from .currency_exchange import convert_to_base_currency, sum_in_currency, user_currency

@lru_cache(maxsize=1)
def load_ml_libraries():
    global np, pd, keras, Sequential, LSTM, Dense, Dropout, MinMaxScaler, KMeans, IsolationForest, joblib
    try:
        import numpy as np
        import pandas as pd
        from tensorflow import keras
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import LSTM, Dense, Dropout
        from sklearn.preprocessing import MinMaxScaler
        from sklearn.cluster import KMeans
        from sklearn.ensemble import IsolationForest
        import joblib
    except (ImportError, OSError) as exc:
        logger.warning("ML libraries unavailable: %s", exc)
        return False
    return True


class UserBehaviorLearner:
    """Learns user behavior patterns from financial data and activities"""
    
    def __init__(self, user):
        self.user = user
        self.profile, _ = UserBehaviorProfile.objects.get_or_create(user=user)
    
    def learn_from_financial_data(self):
        """Learn from income/expense patterns"""
        # Get last 6 months data
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=180)
        
        # Income analysis (optimized with select_related)
        income_entries = IncomeEntry.objects.filter(
            user=self.user,
            date__gte=start_date,
            date__lte=end_date
        ).select_related('source')
        
        monthly_income = {}
        for entry in income_entries:
            month_key = entry.date.strftime('%Y-%m')
            if month_key not in monthly_income:
                monthly_income[month_key] = Decimal('0')
            # Convert to base currency
            converted = convert_to_base_currency(entry.amount, entry.currency, self.user, entry.date)
            monthly_income[month_key] += converted
        
        avg_monthly_income = sum(monthly_income.values(), Decimal('0')) / 6
        
        # Expense analysis (optimized with select_related)
        expense_entries = ExpenseEntry.objects.filter(
            user=self.user,
            date__gte=start_date,
            date__lte=end_date
        ).select_related('category')
        
        # Category distribution
        category_totals = {}
        total_expenses = Decimal('0')
        
        for entry in expense_entries:
            category_name = entry.category.name
            if category_name not in category_totals:
                category_totals[category_name] = Decimal('0')
            # Convert to base currency
            converted = convert_to_base_currency(entry.amount, entry.currency, self.user, entry.date)
            category_totals[category_name] += converted
            total_expenses += converted
        
        # Calculate percentages
        top_categories = []
        for category, amount in sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (amount / total_expenses * 100) if total_expenses > 0 else 0
            top_categories.append({
                'category': category,
                'amount': float(amount),
                'percentage': float(percentage)
            })
        
        # Income sources analysis
        income_source_totals = {}
        for entry in income_entries:
            source_name = entry.source.name
            if source_name not in income_source_totals:
                income_source_totals[source_name] = Decimal('0')
            converted = convert_to_base_currency(entry.amount, entry.currency, self.user, entry.date)
            income_source_totals[source_name] += converted
        
        top_sources = []
        total_income_sum = sum(income_source_totals.values())
        for source, amount in sorted(income_source_totals.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (amount / total_income_sum * 100) if total_income_sum > 0 else 0
            top_sources.append({
                'source': source,
                'amount': float(amount),
                'percentage': float(percentage)
            })
        
        # Calculate saving rate
        saving_rate = Decimal('0')
        if avg_monthly_income > 0:
            avg_monthly_expense = total_expenses / Decimal('6')
            saving_rate = ((avg_monthly_income - avg_monthly_expense) / avg_monthly_income * 100)
        
        # Update profile
        self.profile.avg_monthly_income = avg_monthly_income
        self.profile.avg_monthly_expense = total_expenses / Decimal('6') if total_expenses > 0 else Decimal('0')
        self.profile.saving_rate = saving_rate
        self.profile.top_expense_categories = top_categories
        self.profile.top_income_sources = top_sources
        self.profile.data_points_count = len(income_entries) + len(expense_entries)
        self.profile.save()
    
    def learn_from_goals(self):
        """Learn from goal completion patterns"""
        goals = Goal.objects.filter(user=self.user)
        
        if not goals.exists():
            return
        
        completed = goals.filter(status='achieved').count()
        total = goals.count()
        completion_rate = (completed / total * 100) if total > 0 else 0
        
        self.profile.goal_completion_rate = Decimal(str(completion_rate))
        self.profile.save()
    
    def learn_from_budgets(self):
        """Learn from budget adherence (optimized with select_related)"""
        budgets = Budget.objects.filter(user=self.user, is_active=True)
        
        if not budgets.exists():
            return
        
        total_adherence = Decimal('0')
        count = 0
        
        for budget in budgets:
            if budget.amount > 0:
                # Calculate adherence (100% if within budget, less if over)
                progress = budget.progress_percentage
                adherence = max(0, 100 - max(0, progress - 100) * 2)
                total_adherence += Decimal(str(adherence))
                count += 1
        
        if count > 0:
            avg_adherence = total_adherence / Decimal(str(count))
            self.profile.budget_adherence_rate = avg_adherence
            self.profile.save()
    
    def learn_from_activity(self):
        """Learn from user activity patterns (optimized with aggregate)"""
        # Get last 30 days activity
        end_date = timezone.now()
        start_date = end_date - timedelta(days=30)
        
        # Use aggregate for better performance
        days_with_activity = ActivityLog.objects.filter(
            user=self.user,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).values('created_at__date').distinct().count()
        
        frequency_ratio = days_with_activity / 30 if days_with_activity > 0 else 0
        
        if frequency_ratio >= 0.7:
            frequency = 'daily'
        elif frequency_ratio >= 0.3:
            frequency = 'weekly'
        else:
            frequency = 'monthly'
        
        self.profile.activity_frequency = frequency
        self.profile.save()
    
    def calculate_financial_health(self):
        health = financial_health(
            self.profile.avg_monthly_income, self.profile.avg_monthly_expense,
            goal_completion=self.profile.goal_completion_rate,
            budget_adherence=self.profile.budget_adherence_rate,
        )
        self.profile.financial_health_score = health['score'] if health['score'] is not None else 0
        self.profile.risk_level = health['risk'] or 'medium'
        self.profile.save()

    def learn_all(self):
        """Run all learning methods"""
        try:
            self.learn_from_financial_data()
            self.learn_from_goals()
            self.learn_from_budgets()
            self.learn_from_activity()
            self.calculate_financial_health()
            logger.info(f"Successfully updated behavior profile for {self.user.username}")
        except Exception as e:
            logger.error(f"Error learning behavior for {self.user.username}: {str(e)}")


class RecommendationEngine:
    """Generates personalized recommendations using ML"""
    
    def __init__(self, user):
        self.user = user
        self.profile = UserBehaviorProfile.objects.filter(user=user).first()
    
    def generate_budget_recommendations(self):
        """Generate budget-related recommendations"""
        if not self.profile:
            return []
        
        recommendations = []
        
        # Check if user exceeds typical spending
        top_category = self.profile.top_expense_categories[0] if self.profile.top_expense_categories else None
        
        if top_category and top_category['percentage'] > 40:
            recommendations.append({
                'type': 'budget',
                'title': 'تنبيه: فئة واحدة تستحوذ على نسبة كبيرة من مصروفاتك',
                'message': f"فئة '{top_category['category']}' تمثل {top_category['percentage']:.1f}% من مصروفاتك. "
                          f"فكر في تقليل الإنفاق في هذه الفئة.",
                'priority': 'high',
                'confidence': 0.85,
                'suggested_actions': [
                    {'action': f"راجع مصروفاتك في فئة {top_category['category']}", 'impact': 'high'},
                    {'action': 'أنشئ ميزانية محددة لهذه الفئة', 'impact': 'medium'},
                ]
            })
        
        # Check budget adherence
        budgets = Budget.objects.filter(user=self.user, is_active=True)
        for budget in budgets:
            if budget.progress_percentage > 90:
                recommendations.append({
                    'type': 'budget',
                    'title': f'ميزانية "{budget.name}" على وشك النفاد',
                    'message': f"لقد استخدمت {budget.progress_percentage:.1f}% من ميزانيتك. "
                              f"المتبقي: {budget.remaining_amount:.2f} {budget.currency}",
                    'priority': 'high' if budget.progress_percentage > 100 else 'medium',
                    'confidence': 0.9,
                    'suggested_actions': [
                        {'action': 'راجع مصروفاتك الأخيرة', 'impact': 'high'},
                        {'action': 'قلل الإنفاق غير الضروري', 'impact': 'medium'},
                    ]
                })
        
        return recommendations
    
    def generate_saving_recommendations(self):
        """Generate saving-related recommendations"""
        if not self.profile:
            return []
        
        recommendations = []
        
        # Check saving rate
        if self.profile.avg_monthly_income > 0:
            saving_rate = float(self.profile.saving_rate)
            
            if saving_rate < 0:
                recommendations.append({
                    'type': 'saving',
                    'title': 'تحذير: أنت تنفق أكثر مما تكسب',
                    'message': f"مصروفاتك تتجاوز دخلك. هذا وضع خطير يحتاج إلى إجراء فوري.",
                    'priority': 'urgent',
                    'confidence': 0.95,
                    'suggested_actions': [
                        {'action': 'راجع جميع مصروفاتك', 'impact': 'high'},
                        {'action': 'قلل الإنفاق الفوري', 'impact': 'high'},
                        {'action': 'ابحث عن مصادر دخل إضافية', 'impact': 'medium'},
                    ]
                })
        
            elif saving_rate < 10:
                recommendations.append({
                    'type': 'saving',
                    'title': 'نصيحة: معدل ادخارك منخفض',
                    'message': f"معدل ادخارك الحالي {saving_rate:.1f}%. الخبراء ينصحون بالادخار بنسبة 20% على الأقل.",
                    'priority': 'medium',
                    'confidence': 0.75,
                    'suggested_actions': [
                        {'action': 'حدد هدف ادخار شهري', 'impact': 'high'},
                        {'action': 'قلل المصروفات غير الضرورية', 'impact': 'medium'},
                    ]
                })
        return recommendations
    
    def generate_goal_recommendations(self):
        """Generate goal-related recommendations"""
        goals = Goal.objects.filter(user=self.user, status='active')
        
        if not goals.exists():
            return [{
                'type': 'goal',
                'title': 'ابدأ بإنشاء أهداف مالية',
                'message': 'الأهداف المالية تساعدك على التركيز وتحقيق أحلامك. أنشئ هدفك الأول الآن!',
                'priority': 'low',
                'confidence': 0.9,
                'suggested_actions': [
                    {'action': 'أنشئ هدف ادخار جديد', 'impact': 'high'},
                ]
            }]
        
        recommendations = []
        
        # Check goals that are behind schedule
        for goal in goals:
            if goal.days_remaining > 0:
                required_daily = (goal.target_amount - goal.current_amount) / Decimal(str(goal.days_remaining))
                progress_pct = goal.progress_percentage or 0
                
                if progress_pct < 50 and goal.days_remaining < 30:
                    recommendations.append({
                        'type': 'goal',
                        'title': f'هدف "{goal.title}" يحتاج إلى تسريع',
                        'message': f"تقدمك في هذا الهدف {progress_pct:.1f}% فقط. "
                                  f"تحتاج إلى {required_daily:.2f} يومياً لتحقيقه في الوقت المحدد.",
                        'priority': 'high',
                        'confidence': 0.8,
                        'suggested_actions': [
                            {'action': f'زود الادخار الشهري لهدف "{goal.title}"', 'impact': 'high'},
                        ]
                    })
                elif progress_pct >= 90:
                    recommendations.append({
                        'type': 'goal',
                        'title': f'تهانينا! أنت قريب من تحقيق هدف "{goal.title}"',
                        'message': f"لقد حققت {progress_pct:.1f}% من هدفك. استمر في التقدم!",
                        'priority': 'low',
                        'confidence': 0.9,
                        'suggested_actions': [
                            {'action': 'استمر في الادخار', 'impact': 'medium'},
                        ]
                    })
        
        return recommendations
    
    def generate_all_recommendations(self):
        """Generate all types of recommendations"""
        all_recommendations = []
        
        all_recommendations.extend(self.generate_budget_recommendations())
        all_recommendations.extend(self.generate_saving_recommendations())
        all_recommendations.extend(self.generate_goal_recommendations())
        
        # Save to database
        for rec_data in all_recommendations:
            # Check if similar recommendation already exists
            existing = UserRecommendation.objects.filter(
                user=self.user,
                title=rec_data['title'],
                is_read=False
            ).first()
            
            if not existing:
                UserRecommendation.objects.create(
                    user=self.user,
                    title=rec_data['title'],
                    message=rec_data['message'],
                    recommendation_type=rec_data['type'],
                    priority=rec_data['priority'],
                    confidence_score=Decimal(str(rec_data['confidence'])),
                    suggested_actions=rec_data['suggested_actions'],
                    expires_at=timezone.now() + timedelta(days=30)
                )
        
        return all_recommendations


class AdminReportGenerator:
    """Generates AI reports for project owner"""
    
    def generate_user_behavior_report(self, period_days=30):
        """Generate user behavior analysis report"""
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=period_days)
        
        # Get all users
        users = User.objects.filter(is_active=True)
        total_users = users.count()
        
        if total_users == 0:
            return {
                'summary': 'لا توجد مستخدمين في النظام',
                'key_metrics': {},
                'insights': [],
                'recommendations': []
            }
        
        # User activity analysis
        active_users = ActivityLog.objects.filter(
            created_at__date__gte=start_date
        ).values('user').distinct().count()
        
        reporting_currency = 'USD'
        total_income, total_expenses = (
            sum_in_currency(
                model.objects.filter(user__is_active=True, date__range=(start_date, end_date))
                .values_list('amount', 'currency', 'date'),
                reporting_currency,
            )
            for model in (IncomeEntry, ExpenseEntry)
        )

        # User segmentation
        profiles = UserBehaviorProfile.objects.all()
        
        low_risk = profiles.filter(risk_level='low').count()
        medium_risk = profiles.filter(risk_level='medium').count()
        high_risk = profiles.filter(risk_level='high').count()
        
        # Average financial health
        avg_health = profiles.aggregate(avg=Avg('financial_health_score'))['avg'] or 50
        
        # Goal statistics
        total_goals = Goal.objects.count()
        achieved_goals = Goal.objects.filter(status='achieved').count()
        active_goals = Goal.objects.filter(status='active').count()
        
        report_data = {
            'summary': f"تحليل سلوك {total_users} مستخدم خلال آخر {period_days} يوم",
            'key_metrics': {
                'total_users': total_users,
                'active_users': active_users,
                'activity_rate': float((active_users / total_users * 100) if total_users > 0 else 0),
                'base_currency': reporting_currency,
                'total_income': float(total_income),
                'total_expenses': float(total_expenses),
                'avg_financial_health': float(avg_health),
                'total_goals': total_goals,
                'achieved_goals': achieved_goals,
                'active_goals': active_goals,
            },
            'insights': [
                f"{low_risk} مستخدم ({low_risk/total_users*100:.1f}%) لديهم صحة مالية ممتازة" if total_users > 0 else "لا توجد بيانات",
                f"{high_risk} مستخدم ({high_risk/total_users*100:.1f}%) يحتاجون إلى دعم مالي" if total_users > 0 else "لا توجد بيانات",
                f"متوسط الصحة المالية: {avg_health:.1f}/100",
                f"معدل تحقيق الأهداف: {(achieved_goals/total_goals*100):.1f}%" if total_goals > 0 else "لا توجد أهداف",
            ],
            'recommendations': [
                'ركز على المستخدمين ذوي المخاطر العالية بتقديم نصائح مخصصة',
                'شجع المستخدمين النشطين على مشاركة تجربتهم',
                'حسّن تجربة المستخدمين ذوي الصحة المالية المنخفضة',
            ],
            'charts_data': {
                'risk_distribution': {
                    'low': low_risk,
                    'medium': medium_risk,
                    'high': high_risk,
                },
                'activity_timeline': self._get_activity_timeline(start_date, end_date),
            }
        }
        
        return report_data
    
    def _get_activity_timeline(self, start_date, end_date):
        """Get daily activity counts"""
        timeline = {}
        current = start_date
        while current <= end_date:
            count = ActivityLog.objects.filter(
                created_at__date=current
            ).count()
            timeline[current.strftime('%Y-%m-%d')] = count
            current += timedelta(days=1)
        return timeline


class NeuralNetworkTrainer:
    """Train and serve models only after out-of-sample comparison."""

    def _daily_series(self, user, model_type, days):
        end = user_today(user)
        start = end - timedelta(days=days - 1)
        model = ExpenseEntry if model_type == 'expense' else IncomeEntry
        totals = {}
        for amount, currency, on in model.objects.filter(
            user=user, date__range=(start, end),
        ).values_list('amount', 'currency', 'date'):
            totals[on] = totals.get(on, Decimal('0')) + convert_to_base_currency(amount, currency, user, on)
        if not totals:
            return None
        start = max(start, min(totals))
        return np.array([float(totals.get(start + timedelta(days=offset), 0))
                         for offset in range((end - start).days + 1)])

    def _train(self, user, kind):
        if not load_ml_libraries():
            return None
        data = self._daily_series(user, kind, 365)
        if data is None or len(data) < 90:
            return None
        sequence_length = 7
        split = int(len(data) * 0.8)
        scaler = MinMaxScaler().fit(data[:split].reshape(-1, 1))
        scaled = scaler.transform(data.reshape(-1, 1))
        inputs = np.array([scaled[i-sequence_length:i] for i in range(sequence_length, len(scaled))])
        responses = scaled[sequence_length:]
        split -= sequence_length

        model = Sequential([keras.Input(shape=(sequence_length, 1)), LSTM(32), Dense(1)])
        model.compile(optimizer='adam', loss='mse')
        model.fit(inputs[:split], responses[:split], epochs=10, batch_size=32, verbose=0, shuffle=False)
        predicted = scaler.inverse_transform(model.predict(inputs[split:], verbose=0)).ravel().clip(min=0)
        actual = data[split+sequence_length:]
        baseline = inputs[split:].mean(axis=1)
        baseline = scaler.inverse_transform(baseline).ravel()
        mae = float(np.mean(np.abs(actual - predicted)))
        baseline_mae = float(np.mean(np.abs(actual - baseline)))
        if mae >= baseline_mae:
            return None

        from django.core.files.base import ContentFile
        from io import BytesIO

        buffer = BytesIO()
        joblib.dump({'model': model, 'scaler': scaler}, buffer)
        name = f'{kind}_prediction_{user.username}'
        model_info = MLModel.objects.create(
            name=name, version=f"2.{MLModel.objects.filter(name=name).count() + 1}",
            model_type='prediction', training_samples=split, is_active=True,
            hyperparameters={'mae': mae, 'baseline_mae': baseline_mae, 'currency': user_currency(user)},
        )
        model_info.model_file.save(f'{name}-{model_info.pk}.joblib', ContentFile(buffer.getvalue()))
        return {'mae': mae, 'baseline_mae': baseline_mae}

    def train_expense_prediction_model(self, user):
        return self._train(user, 'expense')

    def train_income_prediction_model(self, user):
        return self._train(user, 'income')

    def predict_with_saved_model(self, user, model_type='expense', days_ahead=30):
        name = f'{model_type}_prediction_{user.username}'
        saved = MLModel.objects.filter(
            name=name, is_active=True, version__startswith='2.',
        ).exclude(model_file='').order_by('-training_date').first()
        if not saved or saved.hyperparameters.get('currency') != user_currency(user) or not load_ml_libraries():
            return None
        try:
            with saved.model_file.open('rb') as stream:
                persisted = joblib.load(stream)
            series = self._daily_series(user, model_type, 30)
            if series is None or len(series) < 7:
                return None
            scaler = persisted['scaler']
            sequence = scaler.transform(series[-7:].reshape(-1, 1)).reshape(1, 7, 1)
            predictions = []
            for _ in range(days_ahead):
                estimate = persisted['model'].predict(sequence, verbose=0)[0, 0]
                amount = max(0, float(scaler.inverse_transform([[estimate]])[0, 0]))
                predictions.append(amount)
                sequence = np.roll(sequence, -1, axis=1)
                sequence[0, -1, 0] = scaler.transform([[amount]])[0, 0]
            return {'predictions': predictions, 'mae': saved.hyperparameters['mae'],
                    'baseline_mae': saved.hyperparameters['baseline_mae']}
        except Exception:
            logger.exception("Could not read the validated forecast model")
            return None

    def get_model_accuracy(self, user, model_type='expense'):
        return None


class UserClustering:
    """Cluster users based on financial behavior"""
    
    def __init__(self):
        if not load_ml_libraries():
            self.available = False
        else:
            self.available = True
    
    def cluster_users(self, n_clusters=3):
        """Cluster users into groups based on financial behavior"""
        if not self.available:
            return None
        
        try:
            from ..models import UserBehaviorProfile
            
            profiles = UserBehaviorProfile.objects.all()
            if profiles.count() < n_clusters:
                return None
            
            # Prepare features
            features = []
            user_ids = []
            for profile in profiles:
                features.append([
                    float(profile.avg_monthly_income or 0),
                    float(profile.avg_monthly_expense or 0),
                    float(profile.saving_rate or 0),
                    float(profile.financial_health_score or 50),
                ])
                user_ids.append(profile.user_id)
            
            if len(features) < n_clusters:
                return None
            
            # Perform clustering
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            clusters = kmeans.fit_predict(features)
            
            # Group users by cluster
            result = {}
            for i, cluster_id in enumerate(clusters):
                if cluster_id not in result:
                    result[cluster_id] = []
                result[cluster_id].append(user_ids[i])
            
            return {
                'clusters': result,
                'cluster_centers': kmeans.cluster_centers_.tolist(),
                'n_clusters': n_clusters
            }
        except Exception as e:
            logger.error(f"Error clustering users: {str(e)}")
            return None


class AnomalyDetector:
    """Detect anomalous spending patterns"""
    
    def __init__(self):
        if not load_ml_libraries():
            self.available = False
        else:
            self.available = True
    
    def detect_anomalies(self, user, days=30):
        """Detect anomalous expenses for a user"""
        if not self.available:
            return None
        
        try:
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=days)
            
            expenses = ExpenseEntry.objects.filter(
                user=user,
                date__gte=start_date,
                date__lte=end_date
            ).select_related('category').order_by('date')
            
            if expenses.count() < 10:
                return None
            
            # Prepare data
            amounts = []
            for expense in expenses:
                converted = convert_to_base_currency(expense.amount, expense.currency, user, expense.date)
                amounts.append(float(converted))
            
            amounts_array = np.array(amounts).reshape(-1, 1)
            
            # Use Isolation Forest
            isolation_forest = IsolationForest(contamination=0.1, random_state=42)
            anomalies = isolation_forest.fit_predict(amounts_array)
            
            # Get anomalous expenses
            anomalous_expenses = []
            for i, expense in enumerate(expenses):
                if anomalies[i] == -1:  # Anomaly detected
                    anomalous_expenses.append({
                        'id': expense.id,
                        'amount': float(amounts[i]),
                        'date': expense.date.isoformat(),
                        'category': expense.category.name if expense.category else None,
                        'description': expense.description
                    })
            
            return {
                'anomalies': anomalous_expenses,
                'total_anomalies': len(anomalous_expenses),
                'period_days': days
            }
        except Exception as e:
            logger.error(f"Error detecting anomalies for {user.username}: {str(e)}")
            return None


class SpendingPatternAnalyzer:
    """Analyze spending patterns and seasonality"""
    
    def __init__(self):
        if not load_ml_libraries():
            self.available = False
        else:
            self.available = True
    
    def analyze_patterns(self, user, months=12):
        """Analyze spending patterns including seasonality"""
        if not self.available:
            return None
        
        try:
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=months * 30)
            
            expenses = ExpenseEntry.objects.filter(
                user=user,
                date__gte=start_date,
                date__lte=end_date
            ).select_related('category').order_by('date')
            
            if expenses.count() < 30:
                return None
            
            # Convert to DataFrame
            data = []
            for expense in expenses:
                converted = convert_to_base_currency(expense.amount, expense.currency, user, expense.date)
                data.append({
                    'date': expense.date,
                    'amount': float(converted),
                    'day_of_week': expense.date.weekday(),
                    'month': expense.date.month,
                })
            
            df = pd.DataFrame(data)
            df['date'] = pd.to_datetime(df['date'])
            
            # Analyze patterns
            patterns = {
                'daily_average': df.groupby('day_of_week')['amount'].mean().to_dict(),
                'monthly_average': df.groupby('month')['amount'].mean().to_dict(),
                'total_by_day': df.groupby('day_of_week')['amount'].sum().to_dict(),
                'total_by_month': df.groupby('month')['amount'].sum().to_dict(),
                'peak_day': int(df.groupby('day_of_week')['amount'].sum().idxmax()),
                'peak_month': int(df.groupby('month')['amount'].sum().idxmax()),
            }
            
            # Day names mapping
            day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            patterns['peak_day_name'] = day_names[patterns['peak_day']]
            
            # Month names mapping
            month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            patterns['peak_month_name'] = month_names[patterns['peak_month'] - 1]
            
            return patterns
        except Exception as e:
            logger.error(f"Error analyzing patterns for {user.username}: {str(e)}")
            return None

