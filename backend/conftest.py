"""
Pytest configuration and fixtures
"""
import pytest
from django.contrib.auth.models import User
from core.models import UserProfile, UserPreferences


@pytest.fixture
def test_user(db):
    """Create a test user"""
    user = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )
    UserProfile.objects.create(
        user=user,
        full_name='Test User',
        role='member'
    )
    UserPreferences.objects.create(
        user=user,
        default_currency='USD',
        timezone='UTC',
        date_format='YYYY-MM-DD',
        number_format='en-US'
    )
    return user


@pytest.fixture
def api_client():
    """DRF API client"""
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def authenticated_api_client(test_user):
    """Authenticated DRF API client"""
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken
    
    client = APIClient()
    refresh = RefreshToken.for_user(test_user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client

