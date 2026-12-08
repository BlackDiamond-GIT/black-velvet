from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-dev-key-change-in-production')
DEBUG = config('DEBUG', default=False, cast=bool)
CLOUDINARY_URL = config('CLOUDINARY_URL', default='')
CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY = config('CLOUDINARY_API_KEY', default='')
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default='')
USE_CLOUDINARY = bool(CLOUDINARY_URL) or all([
    CLOUDINARY_CLOUD_NAME,
    CLOUDINARY_API_KEY,
    CLOUDINARY_API_SECRET,
])
SERVE_MEDIA = config('SERVE_MEDIA', default=False, cast=bool) and not USE_CLOUDINARY
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

SITE_URL = config('SITE_URL', default='https://black-velvet.cz')
SITE_NAME = 'Black Velvet Spa'
SITE_EMAIL = 'info@black-velvet.cz'
SITE_ADDRESS = 'Lužická 1416/29, 120 00 Vinohrady'
SITE_STREET = 'Lužická 1416/29'
SITE_CITY = 'Praha 2'
SITE_POSTAL = '120 00'
SITE_COUNTRY = 'CZ'
SITE_LAT = 50.0736378
SITE_LNG = 14.4461347
SITE_INSTAGRAM = config('SITE_INSTAGRAM', default='')
SITE_FACEBOOK = config('SITE_FACEBOOK', default='')

# ── Phone numbers (owner decision 2026-12-08) ─────────────────────────────────
# Exactly two numbers allowed on the website — one per studio.
# 607 365 598 is reserved for Facebook/Instagram ads and must NOT appear here.
# No rotation, no DB/env/hub override, no "main" single-number concept.
#
# STUDIOS is the single source of truth. All other constants are derived from it.
# (street label, nine national digits) — Opletalova first (site order)
STUDIOS = (("Opletalova", "797669633"), ("Soukenická", "778622334"))
ALLOWED_NATIONALS = frozenset(n for _label, n in STUDIOS)
FIRST_NATIONAL = STUDIOS[0][1]   # 797669633

def phone_display(n): return f"+420 {n[:3]} {n[3:6]} {n[6:]}"  # +420 797 669 633
def phone_tel(n):     return f"tel:+420{n}"
def phone_wa(n):      return f"420{n}"
def phone_wa_url(n):  return f"https://wa.me/420{n}"

# Named constants derived from STUDIOS — these names are used throughout the codebase
_OPL, _SOU = STUDIOS[0][1], STUDIOS[1][1]
PHONE_OPLETALOVA        = phone_display(_OPL)   # '+420 797 669 633'
PHONE_OPLETALOVA_DIGITS = phone_wa(_OPL)        # '420797669633'
PHONE_OPLETALOVA_WA     = phone_wa_url(_OPL)    # 'https://wa.me/420797669633'
PHONE_SOUKENICKA        = phone_display(_SOU)   # '+420 778 622 334'
PHONE_SOUKENICKA_DIGITS = phone_wa(_SOU)        # '420778622334'
PHONE_SOUKENICKA_WA     = phone_wa_url(_SOU)    # 'https://wa.me/420778622334'
# ALLOWED_PHONES kept for backward compat (tests reference it)
ALLOWED_PHONES          = {PHONE_OPLETALOVA, PHONE_SOUKENICKA}

INSTALLED_APPS = [
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'unfold.contrib.inlines',
    'modeltranslation',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'django.contrib.humanize',
    'django_htmx',
    'tinymce',
]

if USE_CLOUDINARY:
    INSTALLED_APPS += [
        'cloudinary_storage',
        'cloudinary',
    ]

INSTALLED_APPS += [
    'apps.core',
    'apps.media_library',
    'apps.services',
    'apps.team',
    'apps.reservations',
    'apps.booking',
    'apps.blog',
    'apps.pages',
    'apps.hub_client',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'apps.core.middleware.CsPrefixRedirectMiddleware',
    'apps.core.middleware.AdminLocaleMiddleware',
    'apps.core.middleware.PhoneScrubMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
]

ROOT_URLCONF = 'black_velvet.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'apps.core.context_processors.site_settings',
                'apps.core.context_processors.hreflang',
            ],
        },
    },
]

WSGI_APPLICATION = 'black_velvet.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'cs'
LANGUAGES = [
    ('cs', 'Čeština'),
    ('en', 'English'),
    ('ru', 'Русский'),
]
LOCALE_PATHS = [BASE_DIR / 'locale']
TIME_ZONE = 'Europe/Prague'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {
        'BACKEND': (
            'cloudinary_storage.storage.MediaCloudinaryStorage'
            if USE_CLOUDINARY
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

if USE_CLOUDINARY and not CLOUDINARY_URL:
    CLOUDINARY_STORAGE = {
        'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
        'API_KEY': CLOUDINARY_API_KEY,
        'API_SECRET': CLOUDINARY_API_SECRET,
    }

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST', default='')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default=SITE_EMAIL)

GA4_MEASUREMENT_ID = config('GA4_MEASUREMENT_ID', default='')

MODELTRANSLATION_DEFAULT_LANGUAGE = 'cs'
MODELTRANSLATION_LANGUAGES = ('cs', 'en', 'ru')
MODELTRANSLATION_FALLBACK_LANGUAGES = {'default': ('cs', 'en', 'ru')}

from apps.core.unfold_config import UNFOLD  # noqa: E402

TINYMCE_DEFAULT_CONFIG = {
    'height': 360,
    'menubar': False,
    'plugins': 'link lists autoresize code',
    'toolbar': 'undo redo | bold italic underline | bullist numlist | link | removeformat | code',
    'statusbar': False,
    'branding': False,
    'skin': 'oxide-dark',
    'content_css': 'dark',
}

# ─── Hub API (tantra-prague.com) ──────────────────────────────────────────────
HUB_API_URL = config('HUB_API_URL', default='https://tantra-prague.com')
HUB_API_KEY = config('HUB_API_KEY', default='')
HUB_SITE_SLUG = 'black-velvet'
