"""Configuration de BDE-Vote. Les valeurs secretes viennent du fichier .env."""

from pathlib import Path

import environ
from django.contrib.messages import constants as niveaux

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
# Render donne lui-meme l'adresse du site.
ADRESSE_RENDER = env("RENDER_EXTERNAL_HOSTNAME", default="")
if ADRESSE_RENDER:
    ALLOWED_HOSTS.append(ADRESSE_RENDER)

INSTALLED_APPS = [
    "config.apps.AdministrationConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "comptes",
    "elections",
    "campagnes",
    "vote",
    "resultats",
]

AUTH_USER_MODEL = "comptes.Utilisateur"
AUTHENTICATION_BACKENDS = ["comptes.backends.MatriculeOuEmailBackend"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Avant CommonMiddleware, qui sinon trahirait /admin en ajoutant le « / » final.
    "config.securite.ProtectionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "campagnes.contexte.notifications",
            ],
        },
    },
]

DATABASES = {"default": env.db("DATABASE_URL")}
# Neon est distant : les connexions sont reutilisees, apres verification.
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
DATABASES["default"].setdefault("OPTIONS", {})["pool"] = {"min_size": 1, "max_size": 5}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Compteurs d'essais de connexion. Ils supposent un seul processus (voir render.yaml).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "OPTIONS": {"MAX_ENTRIES": 20000},
    }
}

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Dakar"
USE_I18N = True
# Textes francais de Django, sans accents.
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

LOGIN_URL = "comptes:connexion"
LOGIN_REDIRECT_URL = "mon_espace"
LOGOUT_REDIRECT_URL = "accueil"

# Sans serveur d'e-mail configure, les messages s'affichent dans le terminal.
vars().update(env.email_url("EMAIL_URL", default="consolemail://"))
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="BDE-Vote <ne-pas-repondre@localhost>")

# Django dit "error", Bootstrap dit "danger".
MESSAGE_TAGS = {niveaux.ERROR: "danger"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Aucun script n'a besoin de lire ce cookie.
CSRF_COOKIE_HTTPONLY = True

# En ligne, tout passe par HTTPS. Render redirige deja les adresses en http.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # Pendant un an, le navigateur refuse d'ouvrir le site sans HTTPS.
    SECURE_HSTS_SECONDS = 31536000
