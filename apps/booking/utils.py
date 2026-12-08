"""WhatsApp URL builder utility."""

from __future__ import annotations

import urllib.parse

from django.conf import settings as django_settings
from django.utils.translation import get_language

# Studio keys — used in URL param studio=opletalova|soukenicka
STUDIO_OPLETALOVA = "opletalova"
STUDIO_SOUKENICKA = "soukenicka"


def _number_for_studio(studio: str | None) -> str:
    """Return wa.me digits for the given studio key.

    Defaults to Opletalova when studio is unknown/unset.
    Owner decision 2026-12-08: only these two numbers are allowed.
    """
    if studio == STUDIO_SOUKENICKA:
        return django_settings.PHONE_SOUKENICKA_DIGITS
    # Default / opletalova — also covers any unrecognised value
    return django_settings.PHONE_OPLETALOVA_DIGITS


def build_whatsapp_url(
    masseuse_name: str = "",
    service_name: str = "",
    duration: str = "",
    lang: str | None = None,
    studio: str | None = None,
) -> str:
    """Build wa.me URL with pre-filled booking message.

    ``studio`` must be ``"opletalova"`` or ``"soukenicka"``; any other value
    falls back to Opletalova.  Owner decision 2026-12-08: 607 365 598 must
    never appear in the output.
    """
    number = _number_for_studio(studio)

    if not lang:
        lang = get_language() or "cs"

    # Build message
    parts = []
    if masseuse_name:
        parts.append(f"Masseuse: {masseuse_name}")
    if service_name:
        parts.append(f"Service: {service_name}")
    if duration:
        parts.append(f"Duration: {duration} min")

    message = "Hello, I would like to book:\n" + "\n".join(parts) if parts else ""

    if lang == "cs":
        message = "Dobrý den, rád/a bych zarezervoval/a:\n" + "\n".join(parts) if parts else ""
    elif lang == "ru":
        message = "\u0417\u0434\u0440\u0430\u0432\u0441\u0442\u0432\u0443\u0439\u0442\u0435, \u0445\u043e\u0447\u0443 \u0437\u0430\u043f\u0438\u0441\u0430\u0442\u044c\u0441\u044f:\n" + "\n".join(parts) if parts else ""

    encoded = urllib.parse.quote(message)
    return f"https://wa.me/{number}?text={encoded}"
