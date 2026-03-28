from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-uhhtaf7rrg09#_i90$^_i#xbtmxq4smn#o7n)iykc=su_qk4vw"

DEBUG = True

ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "monitor",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "content_monitor.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "content_monitor.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --- Static files ---
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [
    BASE_DIR / "monitor" / "static",
]

# --- DRF ---
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
}

# --- Logging ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "monitor": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
}

# --- Jazzmin ---
JAZZMIN_SETTINGS = {
    "site_title":        "Content Monitor",
    "site_header":       "Content Monitor",
    "site_brand":        "CM",
    "site_logo":         None,
    "welcome_sign":      "Welcome back",
    "copyright":         "Content Monitor",
    "search_model":      ["monitor.Flag", "monitor.Keyword", "monitor.ContentItem"],

    "topmenu_links": [
        {"name": "Site",     "url": "/",              "new_window": True},
        {"name": "API",      "url": "/api/flags/",    "new_window": True},
        {"name": "Keywords", "url": "/api/keywords/", "new_window": True},
    ],

    "usermenu_links": [
        {"name": "View site", "url": "/", "new_window": True},
    ],

    "show_sidebar":        True,
    "navigation_expanded": True,
    "hide_apps":           [],
    "hide_models":         [],

    "order_with_respect_to": [
        "monitor",
        "monitor.flag",
        "monitor.keyword",
        "monitor.contentitem",
        "auth",
    ],

    "icons": {
        "auth":                "fas fa-shield-alt",
        "auth.user":           "fas fa-user-circle",
        "auth.group":          "fas fa-users",
        "monitor":             "fas fa-satellite-dish",
        "monitor.keyword":     "fas fa-tag",
        "monitor.contentitem": "fas fa-newspaper",
        "monitor.flag":        "fas fa-flag",
    },

    "default_icon_parents":  "fas fa-folder",
    "default_icon_children": "fas fa-circle",
    "related_modal_active":  True,
    "custom_js": None,
    "custom_css": "monitor/css/admin_custom.css",
    "show_ui_builder":       False,
    "changeform_format":     "single",
    "changeform_format_exclude": [],
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text":         False,
    "footer_small_text":         True,
    "body_small_text":           False,
    "brand_small_text":          False,
    "brand_colour":              "navbar-dark",
    "accent":                    "accent-primary",
    "navbar":                    "navbar-dark",
    "no_navbar_border":          True,
    "navbar_fixed":              True,
    "layout_boxed":              False,
    "footer_fixed":              False,
    "sidebar_fixed":             True,
    "sidebar":                   "sidebar-dark-primary",
    "sidebar_nav_small_text":    False,
    "sidebar_disable_expand":    False,
    "sidebar_nav_child_indent":  True,
    "sidebar_nav_compact_style": True,
    "sidebar_nav_legacy_style":  False,
    "sidebar_nav_flat_style":    False,
    "theme":                     "darkly",
    "dark_mode_theme":           "darkly",
    "button_classes": {
        "primary":   "btn-outline-primary",
        "secondary": "btn-outline-secondary",
        "info":      "btn-outline-info",
        "warning":   "btn-outline-warning",
        "danger":    "btn-outline-danger",
        "success":   "btn-outline-success",
    },
    "actions_sticky_top": True,
}