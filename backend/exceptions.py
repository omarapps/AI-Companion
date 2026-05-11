from __future__ import annotations


class AppException(Exception):
    status_code: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class LLMException(AppException):
    status_code = 502
    code = "LLM_ERROR"


class ProviderUnavailableError(LLMException):
    code = "PROVIDER_UNAVAILABLE"


class RateLimitError(LLMException):
    status_code = 429
    code = "RATE_LIMITED"


class InvalidAPIKeyError(LLMException):
    code = "INVALID_API_KEY"


class ModelNotFoundError(LLMException):
    status_code = 404
    code = "MODEL_NOT_FOUND"


class AllProvidersDownError(LLMException):
    status_code = 503
    code = "ALL_PROVIDERS_DOWN"


class ValidationError(AppException):
    status_code = 400
    code = "VALIDATION_ERROR"


class ConfigurationError(AppException):
    status_code = 500
    code = "CONFIGURATION_ERROR"


class InternalError(AppException):
    code = "INTERNAL_ERROR"
