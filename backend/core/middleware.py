from django.utils.deprecation import MiddlewareMixin
from .models import ActivityLog
import logging

logger = logging.getLogger('core')


class LoggingMiddleware(MiddlewareMixin):
    """Middleware to log all requests"""
    
    def process_request(self, request):
        if request.user.is_authenticated:
            logger.info(f"User {request.user.username} accessing {request.path}")
    
    def process_response(self, request, response):
        if response.status_code >= 400:
            logger.warning(f"Error response {response.status_code} for {request.path}")
        return response


class ErrorHandlingMiddleware(MiddlewareMixin):
    """Middleware for consistent error handling"""
    
    def process_exception(self, request, exception):
        logger.error(f"Exception occurred: {exception}", exc_info=True)
        return None  # Let Django handle the exception

