"""Project middleware."""

import logging

from django.http import HttpResponsePermanentRedirect
from django.utils import translation

from .phone_constants import ALLOWED_NATIONALS, FIRST_NATIONAL  # noqa: E402
from .phone_scrub import scrub_phones  # noqa: E402

_ADMIN_LANG_COOKIE = 'admin_lang'
_ALLOWED_ADMIN_LANGS = frozenset(('en', 'uk'))

logger = logging.getLogger('apps.core.middleware')


class CsPrefixRedirectMiddleware:
    """Redirect legacy /cs/… URLs to unprefixed Czech URLs."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if path == '/cs' or path.startswith('/cs/'):
            new_path = path[3:] or '/'
            query = request.META.get('QUERY_STRING', '')
            target = f'{new_path}?{query}' if query else new_path
            return HttpResponsePermanentRedirect(target)
        return self.get_response(request)


class AdminLocaleMiddleware:
    """Force Ukrainian (or English via cookie) for Django admin routes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/admin/'):
            lang = request.COOKIES.get(_ADMIN_LANG_COOKIE, 'uk')
            if lang not in _ALLOWED_ADMIN_LANGS:
                lang = 'uk'
            with translation.override(lang):
                response = self.get_response(request)
                translation.deactivate()
                return response
        return self.get_response(request)


class PhoneScrubMiddleware:
    """Runtime net: only the two studio numbers may reach a public response.

    Rewrites, never blocks: a foreign number becomes the site's first studio
    number in the same notation and the page is served with its status.
    """

    _SKIP_PREFIXES = ('/admin/', '/static/', '/media/')
    _CONTENT_TYPES = frozenset({
        'text/html', 'application/xhtml+xml', 'text/plain',
        'application/json', 'application/ld+json', 'text/xml', 'application/xml',
    })

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        try:
            return self._scrub(request, response)
        except Exception:  # the net must never break a page
            logger.exception('phone scrub failed on %s', request.path)
            return response

    def _scrub(self, request, response):
        if getattr(response, 'streaming', False) or request.path.startswith(self._SKIP_PREFIXES):
            return response
        content_type = response.get('Content-Type', '').split(';')[0].strip().lower()
        if content_type not in self._CONTENT_TYPES:
            return response
        charset = response.charset or 'utf-8'
        text = response.content.decode(charset)
        replaced = []
        clean = scrub_phones(
            text, allowed=ALLOWED_NATIONALS, fallback=FIRST_NATIONAL,
            on_replace=lambda old, new: replaced.append(old),
        )
        if replaced:
            logger.warning('foreign phone %s rewritten on %s', sorted(set(replaced)), request.path)
            response.content = clean.encode(charset)
            if response.has_header('Content-Length'):
                response['Content-Length'] = str(len(response.content))
            if response.has_header('ETag'):
                del response['ETag']
        return response
