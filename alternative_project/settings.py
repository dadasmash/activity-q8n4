import os
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parents[1]


def _read_env(path):
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def _local_env():
    base = os.environ.get("LOCALAPPDATA", "")
    if not base:
        return {}
    return _read_env(Path(base) / "partisan_survey_runtime" / "local.env")


LOCAL_ENV = _local_env()
ON_RENDER = bool(os.environ.get("RENDER_EXTERNAL_HOSTNAME"))

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "local-alternative-activity-only-not-for-deployment")
DEBUG = os.environ.get("DEBUG", "false" if ON_RENDER else "true").lower() == "true"
CANDIDATE_SURVEY_URL = os.environ.get("CANDIDATE_SURVEY_URL", "https://survey-k7m2.onrender.com/")
ALLOWED_HOSTS = [host for host in os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if host]
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
if RENDER_HOST and RENDER_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_HOST)
CSRF_TRUSTED_ORIGINS = ["https://" + RENDER_HOST] if RENDER_HOST else []

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "activity",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "alternative_project.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": []},
}]
WSGI_APPLICATION = "alternative_project.wsgi.application"
def _database():
    url = os.environ.get("DATABASE_URL", "")
    if url:
        parsed = urlparse(url)
        config = {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": parsed.path.lstrip("/"),
            "USER": parsed.username or "",
            "PASSWORD": parsed.password or "",
            "HOST": parsed.hostname or "",
            "PORT": str(parsed.port or ""),
        }
    else:
        config = {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "alternative_local",
            "USER": LOCAL_ENV.get("POSTGRES_USER", "survey"),
            "PASSWORD": LOCAL_ENV.get("POSTGRES_PASSWORD", ""),
            "HOST": LOCAL_ENV.get("POSTGRES_HOST", "127.0.0.1"),
            "PORT": LOCAL_ENV.get("POSTGRES_PORT", "5433"),
        }
    config["CONN_MAX_AGE"] = 60
    config["CONN_HEALTH_CHECKS"] = True
    return config


DATABASES = {"default": _database()}
LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/New_York"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    CSRF_COOKIE_SECURE = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
