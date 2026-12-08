from django.conf import settings
from django.db.models import Avg, Count

from .seo import build_hreflang

_OG_LOCALE_MAP = {
    'cs': 'cs_CZ',
    'en': 'en_US',
    'ru': 'ru_RU',
}


def _social_urls():
    from .models import SiteSettings

    site = SiteSettings.load()
    return {
        'SITE_INSTAGRAM': site.instagram_url or settings.SITE_INSTAGRAM,
        'SITE_FACEBOOK': site.facebook_url or settings.SITE_FACEBOOK,
        # WhatsApp: Opletalova is the first/default; both are available via SITE_PHONES.
        # The chooser links in templates use SITE_PHONES for the full list.
        'SITE_WHATSAPP_URL': settings.PHONE_OPLETALOVA_WA,
    }


def site_settings(request):
    from django.utils.translation import get_language

    from apps.pages.models import Review
    from .models import SiteSettings

    site = SiteSettings.load()
    lang = (get_language() or settings.LANGUAGE_CODE)[:2]
    aggregate = Review.objects.filter(is_published=True).aggregate(
        avg=Avg('rating'), count=Count('id')
    )
    # Both studio phone numbers, ordered Opletalova first (owner decision 2026-12-08).
    phones = site.get_all_phones()
    return {
        'SITE_NAME': settings.SITE_NAME,
        'SITE_URL': settings.SITE_URL,
        # SITE_PHONE is intentionally absent; templates use SITE_PHONES instead.
        'SITE_PHONES': phones,                          # list of dicts with label/display/tel_href/wa_url
        'SITE_PHONE_OPLETALOVA': settings.PHONE_OPLETALOVA,
        'SITE_PHONE_SOUKENICKA': settings.PHONE_SOUKENICKA,
        'SITE_EMAIL': settings.SITE_EMAIL,
        'SITE_ADDRESS': settings.SITE_ADDRESS,
        'SITE_STREET': settings.SITE_STREET,
        'SITE_CITY': settings.SITE_CITY,
        'SITE_POSTAL': settings.SITE_POSTAL,
        'SITE_COUNTRY': settings.SITE_COUNTRY,
        'SITE_LAT': settings.SITE_LAT,
        'SITE_LNG': settings.SITE_LNG,
        'SITE_HOURS': site.get_hours_for_language(lang),
        **_social_urls(),
        'GA4_MEASUREMENT_ID': settings.GA4_MEASUREMENT_ID,
        'REVIEW_RATING': round(aggregate['avg'] or 0, 1),
        'REVIEW_COUNT': aggregate['count'] or 0,
    }


def hreflang(request):
    from django.utils.translation import get_language
    urls = build_hreflang(request)
    lang = (get_language() or settings.LANGUAGE_CODE)[:2]
    return {
        'hreflang_urls': urls,
        'hreflang_default': urls.get('x-default', ''),
        'OG_LOCALE': _OG_LOCALE_MAP.get(lang, 'cs_CZ'),
    }
