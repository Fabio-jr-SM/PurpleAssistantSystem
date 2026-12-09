from pathlib import Path
from decouple import config
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'django-insecure-*1(lc4ic+qlh@)$&3y2$0vq)ty#@$17a6s2nhp8a1q1(a_v0&^'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']


# Application definition

INSTALLED_APPS = [
    'daphne',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'channels',

    #apps
    'core',
    'apps.users',
    'apps.dashboard',
    'apps.history',
    'apps.networkconfig',
    'apps.reportscontent',
    'apps.assistantapi',
    'apps.reconhecimento',
    'apps.talk',

    'rest_framework',
    'corsheaders',
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
     "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ]
}


MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

CORS_ALLOW_ALL_ORIGINS = True

ROOT_URLCONF = 'purpleassistant.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR/'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'purpleassistant.wsgi.application'
ASGI_APPLICATION = 'purpleassistant.asgi.application'

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    },
}

ESP32_WS_TOKEN = config("ESP32_WS_TOKEN", default="")
ESP32_MOUTH_DEVICE_ID = config("ESP32_MOUTH_DEVICE_ID", default="purple-esp32")
ESP32_PUBLIC_BASE_URL = config(
    "ESP32_PUBLIC_BASE_URL",
    default="http://192.168.21.139:8000",
).rstrip("/")
ESP32_MOUTH_DELAY_MS = config("ESP32_MOUTH_DELAY_MS", cast=int, default=600)
ESP32_AUDIO_CHUNK_BYTES = config("ESP32_AUDIO_CHUNK_BYTES", cast=int, default=4096)
ESP32_MAX_CAPTURE_BYTES = config("ESP32_MAX_CAPTURE_BYTES", cast=int, default=1_000_000)


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 30,
        },
    }
}
"""
DATABASES = {
    'default': {
        'ENGINE': 'mssql',
        'NAME': 'PurpleAssistant',
        'HOST':'localhost',
        'OPTIONS': {
            'driver': 'ODBC Driver 17 for SQL Server',
            'trusted_connection': 'yes',
        },
    }
}"""


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Cuiaba'   # ou America/Sao_Paulo

USE_I18N = True

USE_TZ = True   # importante para datas aparecerem corretamente no BR


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR/'staticfiles'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# OPENAI KEY

GEMINI_API_KEY = config("GEMINI_API_KEY")

MEDIA_URL = "/media/"   
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
# Transcrição local com Faster-Whisper
WHISPER_MODEL = config("WHISPER_MODEL", default="small")
WHISPER_DEVICE = config("WHISPER_DEVICE", default="cpu")
WHISPER_COMPUTE_TYPE = config("WHISPER_COMPUTE_TYPE", default="int8")
WHISPER_CPU_THREADS = config("WHISPER_CPU_THREADS", cast=int, default=4)
WHISPER_BEAM_SIZE = config("WHISPER_BEAM_SIZE", cast=int, default=5)
