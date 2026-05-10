"""
Django settings for Logimate multi-tenant SaaS backend.
Production-ready configuration with HTTP-only cookie-based JWT authentication.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "django-insecure-change-this-in-production-kj2h3k4j2h3k4j2h3k4j2h3k4j2h3k4j2h3k4j2h3",
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party apps
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",
    # Local apps
    "apps.common",
    "apps.members",
    "apps.tenants",
    "apps.rbac",
    "apps.platform",
    "apps.foundation",
    "apps.accounts",
    "apps.air_import",
    "apps.air_export",
    "apps.sea_import",
    "apps.sea_export",
    "apps.custom_clearance",
    "apps.trucking",
    "apps.opfinance",
    "apps.warehouse",
    "apps.reporting",
    "apps.chatbot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # Must be before CommonMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases
USE_SQLITE = os.getenv("USE_SQLITE", "False").lower() in ("true", "1", "yes")

if USE_SQLITE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "logimate"),
            "USER": os.getenv("DB_USER", "logimate"),
            "PASSWORD": os.getenv("DB_PASSWORD", "logimate"),
            "HOST": os.getenv("DB_HOST", "db"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }

# Custom User Model
AUTH_USER_MODEL = "members.User"

# Authentication Backend
AUTHENTICATION_BACKENDS = [
    "apps.members.backends.EmailOrUsernameBackend",  # Custom backend for email/username auth
]

# Password Hashing
# Argon2 is faster and more secure than PBKDF2
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",  # Fallback for existing passwords
]

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# URL Configuration - Disable APPEND_SLASH for REST APIs
# REST APIs should handle requests gracefully with or without trailing slashes
APPEND_SLASH = False

# REST Framework Configuration
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.common.authentication.CookieJWTAuthentication",  # Primary: Cookie-based JWT
        "rest_framework_simplejwt.authentication.JWTAuthentication",  # Fallback: Header-based
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.common.exceptions.custom_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

# Simple JWT Configuration
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_LIFETIME_MINUTES", "15"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.getenv("REFRESH_TOKEN_LIFETIME_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": os.getenv("ROTATE_REFRESH_TOKENS", "True").lower()
    in ("true", "1", "yes"),
    "BLACKLIST_AFTER_ROTATION": os.getenv("BLACKLIST_AFTER_ROTATION", "True").lower()
    in ("true", "1", "yes"),
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
    "JTI_CLAIM": "jti",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# Cookie Configuration for JWT Tokens
SECURE_COOKIES = os.getenv("SECURE_COOKIES", "False").lower() in ("true", "1", "yes")
# For localhost development: empty string means cookies work across localhost and 127.0.0.1
# For production: set to your domain like '.example.com'
COOKIE_DOMAIN_ENV = os.getenv("COOKIE_DOMAIN", "")
COOKIE_DOMAIN = COOKIE_DOMAIN_ENV if COOKIE_DOMAIN_ENV else None
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "Lax")  # 'Lax', 'Strict', or 'None'

# Cookie names and settings
JWT_COOKIE_NAME = "access_token"
JWT_COOKIE_PATH = "/api/v1/"
JWT_COOKIE_HTTPONLY = True
JWT_COOKIE_SECURE = SECURE_COOKIES
JWT_COOKIE_SAMESITE = COOKIE_SAMESITE
JWT_COOKIE_DOMAIN = COOKIE_DOMAIN

REFRESH_COOKIE_NAME = "refresh_token"
# Prefix of /api/v1/auth so both /api/v1/auth/refresh and /api/v1/auth/refresh/ send the cookie.
REFRESH_COOKIE_PATH = "/api/v1/auth"
REFRESH_COOKIE_HTTPONLY = True
REFRESH_COOKIE_SECURE = SECURE_COOKIES
REFRESH_COOKIE_SAMESITE = COOKIE_SAMESITE
REFRESH_COOKIE_DOMAIN = COOKIE_DOMAIN

# CORS Configuration (strip whitespace; no trailing slashes; must match browser Origin exactly)
CORS_ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if o.strip()
]
CORS_ALLOW_CREDENTIALS = os.getenv("CORS_ALLOW_CREDENTIALS", "True").lower() in ("true", "1", "yes")
# Allow all common HTTP methods
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]
# Allow common headers
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

# CSRF Configuration
# When using cookie-based auth, we need CSRF protection for state-changing operations
CSRF_COOKIE_HTTPONLY = False  # Must be False so frontend can read it
CSRF_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SAMESITE = COOKIE_SAMESITE
CSRF_COOKIE_DOMAIN = COOKIE_DOMAIN
CSRF_TRUSTED_ORIGINS = list(CORS_ALLOWED_ORIGINS)
CSRF_COOKIE_NAME = "csrftoken"

# For development with different ports / LAN (dedupe while preserving order)
if DEBUG:
    _csrf_extra = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    _seen = set(CSRF_TRUSTED_ORIGINS)
    for u in _csrf_extra:
        if u not in _seen:
            CSRF_TRUSTED_ORIGINS.append(u)
            _seen.add(u)

# DRF Spectacular (OpenAPI/Swagger) Configuration
SPECTACULAR_SETTINGS = {
    "TITLE": "Logimate Multi-Tenant SaaS API",
    "DESCRIPTION": "Production-ready backend with cookie-based JWT authentication",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": "/api/v1/",
    "SERVERS": [
        {"url": "http://localhost:8000", "description": "Local development server"},
    ],
    "SECURITY": [
        {
            "cookieAuth": [],
            "csrfToken": [],
        }
    ],
    "APPEND_COMPONENTS": {
        "securitySchemes": {
            "cookieAuth": {
                "type": "apiKey",
                "in": "cookie",
                "name": JWT_COOKIE_NAME,
                "description": "JWT access token stored in HTTP-only cookie",
            },
            "csrfToken": {
                "type": "apiKey",
                "in": "header",
                "name": "X-CSRFToken",
                "description": "CSRF token for state-changing operations",
            },
        }
    },
}

# API Version
API_VERSION = os.getenv("API_VERSION", "v1")

# AI Chatbot Configuration
# AI_PROVIDER: "anthropic" (default) — extend ai_client.py for other providers
# AI_MODEL: Haiku is cost-effective for intent extraction
# AI_API_KEY: provider API key (leave blank to use keyword-only fallback)
AI_PROVIDER = os.getenv("AI_PROVIDER", "anthropic")
AI_MODEL = os.getenv("AI_MODEL", "claude-haiku-4-5-20251001")
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "512"))
AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "30"))

# Phase 16 agent settings
# AI_AGENT_ENABLED: set false to disable LLM calls (uses offline MockAIProvider)
AI_AGENT_ENABLED = os.getenv("AI_AGENT_ENABLED", "true").lower() in ("true", "1", "yes")
# AI_MAX_INPUT_TOKENS: cap on tokens sent to the model per message
AI_MAX_INPUT_TOKENS = int(os.getenv("AI_MAX_INPUT_TOKENS", "1024"))
# AI_MAX_OUTPUT_TOKENS: cap on tokens the model may produce (keep small for JSON intent)
AI_MAX_OUTPUT_TOKENS = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "256"))
# AI_TEMPERATURE: low value for deterministic structured output
AI_TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.1"))

# Logging Configuration
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
    },
}
