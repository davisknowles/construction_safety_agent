import structlog
import logging
import sys
from typing import Any, Dict
from app.core.config import settings

def setup_logging() -> None:
    """Configure structured logging"""
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.LOG_FORMAT == "json"
            else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper()),
    )

# Get logger instance
logger = structlog.get_logger()

class RequestLogger:
    """Request/response logging middleware"""
    
    @staticmethod
    def log_request(method: str, url: str, params: Dict[str, Any] = None) -> None:
        """Log incoming request"""
        logger.info(
            "Incoming request",
            method=method,
            url=str(url),
            params=params or {}
        )
    
    @staticmethod
    def log_response(status_code: int, response_time: float) -> None:
        """Log outgoing response"""
        logger.info(
            "Outgoing response",
            status_code=status_code,
            response_time_ms=round(response_time * 1000, 2)
        )
    
    @staticmethod
    def log_error(error: Exception, context: Dict[str, Any] = None) -> None:
        """Log error with context"""
        logger.error(
            "Request error",
            error=str(error),
            error_type=type(error).__name__,
            context=context or {}
        )