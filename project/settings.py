import os
from socket import gethostbyname
from uuid import uuid4

import dj_database_url
import environ
import validators
from corsheaders.defaults import default_headers
from split_settings.tools import include, optional

include(optional("settings_local.py"))

root = environ.Path(__file__, "../..")

os.sys.path.insert(0, root())
os.sys.path.insert(0, os.path.join(root(), "apps"))

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["*"]),
    SECRET_KEY=(str, None),
    DB_DSN=(str, None),
    DB_USER=(str, "user"),
    DB_PASS=(str, "pass"),
    DB_HOST=(str, "pg"),
    DB_PORT=(int, 5432),
    DB_NAME=(str, "main"),
    BASE_URL=(str, None),
    ROLE=(str, "prod"),
    REDIS_DSN=(str, "redis://redis:6379"),
    CELERY_ALWAYS_EAGER=(bool, False),
    BRANCH=(str, None),
    COMMIT=(str, None),
)

BRANCH = env("BRANCH")
COMMIT = env("COMMIT")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROLE = env("ROLE")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")

ALLOWED_HOSTS = env("ALLOWED_HOSTS")

allowed_hosts = set()
for host in ALLOWED_HOSTS:
    if not validators.domain(host):
        continue

    try:
        ip: str = gethostbyname(host)
        allowed_hosts.add(ip)
    except Exception as e:
        ...

ALLOWED_HOSTS += list(allowed_hosts)

BASE_URL = env("BASE_URL")

CSRF_TRUSTED_ORIGINS = [
    "https://pay-form-online.com",
    "https://www.pay-form-online.com",
]

CORS_ORIGIN_ALLOW_ALL = True
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_HEADERS = ("Authorization",) + default_headers
CORS_URLS_REGEX = r"^/api/.*$"

INSTALLED_APPS = [
    "adminsortable2",
    "apps.common.apps.CommonConfig",
    "apps.merchant.apps.MerchantConfig",
    "apps.order.apps.OrderConfig",
    "apps.payout.apps.PayoutConfig",
    "apps.provider.apps.ProviderConfig",
    "apps.users.apps.UsersConfig",
    "corsheaders",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.sitemaps",
    "django.contrib.staticfiles",
    "django_celery_beat",
    "django_celery_results",
    "django_filters",
    "drf_yasg",
    "jsoneditor",
    "multiselectfield",
    "nested_inline",
    "rangefilter",
    "rest_framework",
    "solo",
]

MIDDLEWARE = [
    "project.middlewares.SignatureMiddleware",
    "project.middlewares.DjangoLoggingMiddleware",
    "django_prometheus.middleware.PrometheusBeforeMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_prometheus.middleware.PrometheusAfterMiddleware",
]

ROOT_URLCONF = "project.urls"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]
AUTH_USER_MODEL = "users.User"

LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [root("project/templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

WSGI_APPLICATION = "project.wsgi.application"

DB_DSN = env("DB_DSN")
if DB_DSN:
    DATABASES = {"default": dj_database_url.config(default=env("DB_DSN"))}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DB_NAME"),
            "USER": env("DB_USER"),
            "PASSWORD": env("DB_PASS"),
            "HOST": env("DB_HOST"),
            "PORT": env("DB_PORT"),
            "OPTIONS": {},
        }
    }

DATABASES["default"].update({"TEST": {"NAME": f"test_{uuid4().hex[:6]}"}})
FIXTURE_DIRS = [root("project/fixtures")]
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

REDIS_DSN = env("REDIS_DSN")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

USE_TZ = True
TIME_ZONE = "UTC"

LANGUAGE_CODE = "en"
USE_I18N = True
USE_L10N = True

MEDIA_URL = "/media/"
MEDIA_ROOT = root("media")

STATIC_URL = "/static/"
STATIC_ROOT = root("static")
STATICFILES_DIRS = [root("project/static")]

REST_FRAMEWORK_EXTENSIONS = {"DEFAULT_CACHE_RESPONSE_TIMEOUT": 1}
REST_FRAMEWORK = {
    "PAGE_SIZE": 100,
    "UPLOADED_FILES_USE_URL": env("ROLE") != "test",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_SCHEMA_CLASS": "rest_framework.schemas.coreapi.AutoSchema",
    "DEFAULT_PERMISSION_CLASSES": [],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
}
SWAGGER_SETTINGS = {
    "SECURITY_DEFINITIONS": {
        "merchant": {"type": "apiKey", "name": "merchant", "in": "headers"},
        "signature": {"type": "apiKey", "name": "signature", "in": "headers"},
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": True,
    "root": {"level": "DEBUG", "handlers": ["console"]},
    "formatters": {
        "verbose": {
            "format": "[%(levelname)s][%(asctime)s] %(module)s.%(funcName)s:%(lineno)d: %(message)s",
        },
    },
    "handlers": {"console": {"level": "DEBUG", "class": "logging.StreamHandler", "formatter": "verbose"}},
    "loggers": {
        "auth": {"level": "DEBUG", "handlers": ["console"], "propagate": False},
        "celery": {"level": "INFO", "handlers": ["console"], "propagate": False},
        "celery.tasks": {"level": "INFO", "handlers": ["console"], "propagate": False},
        "django.server": {"level": "DEBUG", "handlers": ["console"], "propagate": False},
        "django.request": {"level": "DEBUG", "handlers": ["console"], "propagate": False},
        "django.db.backends": {"level": "ERROR", "handlers": ["console"], "propagate": False},
    },
}
# if ROLE == "prod":
#     LOGGING["formatters"]["verbose"]["()"] = "project.logger_formatter.JSONFormatter"

APPEND_SLASH = True

LOGIN_URL = "/admin/login/"

DATA_UPLOAD_MAX_MEMORY_SIZE = 524288000

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"{REDIS_DSN}/2",
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
        "KEY_PREFIX": "django_cache",
    }
}

BROKER_URL = f"{REDIS_DSN}/0"
CELERY_BROKER_URL = f"{REDIS_DSN}/0"
CELERY_RESULT_BACKEND = f"{REDIS_DSN}/0"
CELERY_ENABLE_UTC = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_ACCEPT_CONTENT = ["application/json"]
CELERY_TASK_SERIALIZER = "json"
CELERYD_TIME_LIMIT = 200
CELERYD_SOFT_TIME_LIMIT = 120
CELERY_TASK_TRACK_STARTED = True
CELERY_ALWAYS_EAGER = env("CELERY_ALWAYS_EAGER")
CELERY_TASK_ALWAYS_EAGER = env("CELERY_ALWAYS_EAGER")

PROMETHEUS_LATENCY_BUCKETS = (
    0.01,
    0.025,
    0.05,
    0.075,
    0.1,
    0.25,
    0.5,
    0.75,
    1.0,
    2.5,
    5.0,
    7.5,
    10.0,
    25.0,
    50.0,
    75.0,
    float("inf"),
)

if ROLE == "test":
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

    class DisableMigrations(object):
        def __contains__(self, item):
            return True

        def __getitem__(self, item):
            return None

    MIGRATION_MODULES = DisableMigrations()

    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True

    CELERY_ALWAYS_EAGER = True
    CELERY_TASK_ALWAYS_EAGER = True
elif ROLE == "dev":
    ...
elif ROLE == "prod":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

import django
from django.utils.encoding import force_str
from django.utils.translation import gettext_lazy

django.utils.translation.ugettext = gettext_lazy
django.utils.encoding.force_text = force_str

include(optional("settings_local.py"))
