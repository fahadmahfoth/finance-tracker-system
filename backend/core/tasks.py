from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
from django.db.models import Sum
from decimal import Decimal
from django.contrib.auth.models import User
import logging

logger = logging.getLogger('core')

from .models import (
    ReportSnapshot, Goal, IncomeEntry, ExpenseEntry,
    UserBehaviorProfile, UserRecommendation, AdminReport
)


@shared_task(bind=True, max_retries=3)
def export_user_data_async(self, user_id, export_format='json', include_goals=True,
                           include_income=True, include_expenses=True, include_budgets=True,
                           include_invoices=True, include_projects=True, include_reports=False,
                           date_from=None, date_to=None):
    """
    Async task for exporting user data (for large datasets)
    
    This task can be used for background export processing when dealing with
    very large datasets that might timeout in a regular request.
    """
    from core.services.export_service import ExportService
    from django.contrib.auth.models import User
    import os
    from django.conf import settings
    
    try:
        user = User.objects.get(id=user_id)
        
        # Perform export
        if export_format == 'excel':
            excel_buffer = ExportService.export_to_excel(
                user=user,
                include_goals=include_goals,
                include_income=include_income,
                include_expenses=include_expenses,
                include_budgets=include_budgets,
                include_invoices=include_invoices,
                include_projects=include_projects,
                include_reports=include_reports,
                date_from=date_from,
                date_to=date_to
            )
            # Save to file and return path
            # In production, upload to S3 or similar
            return {'status': 'completed', 'format': 'excel'}
        elif export_format == 'csv':
            csv_files = ExportService.export_to_csv(
                user=user,
                include_goals=include_goals,
                include_income=include_income,
                include_expenses=include_expenses,
                include_budgets=include_budgets,
                include_invoices=include_invoices,
                include_projects=include_projects,
                include_reports=include_reports,
                date_from=date_from,
                date_to=date_to,
                separate_files=True
            )
            return {'status': 'completed', 'format': 'csv', 'files': list(csv_files.keys())}
        else:  # JSON
            data = ExportService.export_to_json(
                user=user,
                include_goals=include_goals,
                include_income=include_income,
                include_expenses=include_expenses,
                include_budgets=include_budgets,
                include_invoices=include_invoices,
                include_projects=include_projects,
                include_reports=include_reports,
                date_from=date_from,
                date_to=date_to
            )
            return {'status': 'completed', 'format': 'json', 'record_count': len(data.get('goals', []))}
    
    except User.DoesNotExist:
        logger.error(f"Export task: User {user_id} not found")
        return {'status': 'error', 'message': 'User not found'}
    except Exception as e:
        logger.error(f"Export task error: {e}", exc_info=True)
        # Retry on failure
        raise self.retry(exc=e, countdown=60)


@shared_task
def generate_monthly_report(user_id):
    """Generate monthly report automatically"""
    from django.db import transaction
    from .services.reporting import create_report_snapshot
    from .utils.dates import add_months, month_bounds, user_today

    with transaction.atomic():
        user = User.objects.select_for_update().filter(pk=user_id).first()
        if not user:
            return {'error': 'User not found'}

        start, end = month_bounds(add_months(user_today(user), -1))
        existing = ReportSnapshot.objects.filter(user=user, period_start=start, period_end=end).first()
        if existing:
            return {'message': 'Report already exists', 'report_id': existing.pk}

        report = create_report_snapshot(user, start, end, f"Monthly Report: {start:%B %Y}")

    return {
        'message': 'Monthly report generated successfully',
        'report_id': report.pk,
        'period': f"{start} to {end}",
    }


@shared_task(bind=True, max_retries=3)
def update_user_behavior_profiles(self):
    """Update all user behavior profiles (with retry logic)"""
    from .services.ml_learning import UserBehaviorLearner
    
    users = User.objects.filter(is_active=True).select_related('profile')
    total_users = users.count()
    updated_count = 0
    error_count = 0
    
    if total_users == 0:
        return {'updated': 0, 'errors': 0, 'total': 0}
    
    # Process users (sequential for now, can be parallelized if needed)
    for user in users:
        try:
            learner = UserBehaviorLearner(user)
            learner.learn_all()
            updated_count += 1
        except Exception as e:
            logger.error(f"Error updating profile for {user.username}: {str(e)}")
            error_count += 1
    
    logger.info(f"Updated {updated_count} user behavior profiles. Errors: {error_count}")
    return {
        'updated': updated_count,
        'errors': error_count,
        'total': total_users
    }


@shared_task(bind=True, max_retries=3)
def generate_recommendations(self):
    """Generate recommendations for all users (with retry logic)"""
    from .services.ml_learning import RecommendationEngine
    
    users = User.objects.filter(is_active=True)
    total_users = users.count()
    generated_count = 0
    error_count = 0
    
    if total_users == 0:
        return {'recommendations_generated': 0, 'users_processed': 0, 'errors': 0}
    
    for user in users:
        try:
            engine = RecommendationEngine(user)
            recommendations = engine.generate_all_recommendations()
            generated_count += len(recommendations) if recommendations else 0
        except Exception as e:
            logger.error(f"Error generating recommendations for {user.username}: {str(e)}")
            error_count += 1
    
    logger.info(f"Generated {generated_count} recommendations for {total_users} users. Errors: {error_count}")
    return {
        'recommendations_generated': generated_count,
        'users_processed': total_users,
        'errors': error_count
    }


@shared_task(bind=True, max_retries=2)
def train_ml_models(self):
    """Train ML models for users with sufficient data (with retry logic)"""
    from .services.ml_learning import NeuralNetworkTrainer
    
    trainer = NeuralNetworkTrainer()
    if not trainer.available:
        logger.warning("ML libraries not available. Skipping model training.")
        return {'message': 'ML libraries not available'}
    
    users = User.objects.filter(is_active=True)
    total_users = users.count()
    trained_count = 0
    error_count = 0
    
    if total_users == 0:
        return {'models_trained': 0, 'errors': 0, 'total_users': 0}
    
    for user in users:
        try:
            # Train both expense and income prediction models
            expense_result = trainer.train_expense_prediction_model(user)
            income_result = trainer.train_income_prediction_model(user)
            
            if expense_result or income_result:
                trained_count += 1
        except Exception as e:
            logger.error(f"Error training model for {user.username}: {str(e)}")
            error_count += 1
    
    logger.info(f"Trained models for {trained_count} users. Errors: {error_count}")
    return {
        'models_trained': trained_count,
        'errors': error_count,
        'total_users': total_users
    }


@shared_task(bind=True, max_retries=2)
def generate_admin_reports(self):
    """Generate admin reports for project owners (with retry logic)"""
    from .services.ml_learning import AdminReportGenerator
    
    # Get all owners (optimized with select_related)
    owners = User.objects.filter(
        is_active=True,
        profile__role='owner'
    ).select_related('profile')
    
    total_owners = owners.count()
    
    if total_owners == 0:
        logger.info("No project owners found. Skipping admin report generation.")
        return {'message': 'No owners found', 'reports_generated': 0, 'owners': 0}
    
    end = timezone.now().date()
    start = end - timedelta(days=30)
    report = AdminReportGenerator().generate_user_behavior_report(period_days=30)
    _, created = AdminReport.objects.get_or_create(
        report_type='user_behavior', period_start=start, period_end=end,
        defaults={
            'title': f'User Behavior Report - {start} to {end}',
            'summary': report['summary'], 'key_metrics': report['key_metrics'],
            'insights': report['insights'], 'recommendations': report['recommendations'],
            'charts_data': report['charts_data'],
        },
    )
    return {'reports_generated': int(created), 'owners': total_owners, 'errors': 0}


@shared_task
def cleanup_expired_recommendations():
    """Clean up expired recommendations"""
    from django.utils import timezone
    from .models import UserRecommendation
    
    expired_count = UserRecommendation.objects.filter(
        expires_at__lt=timezone.now(),
        is_read=False
    ).update(is_read=True)
    
    logger.info(f"Marked {expired_count} expired recommendations as read")
    return {
        'expired_recommendations_cleaned': expired_count
    }

