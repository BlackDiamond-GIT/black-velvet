"""Template tags for booking redirect URLs and WhatsApp links."""

from __future__ import annotations

from django import template

from apps.booking.booking_urls import (
    build_booking_out_url,
    build_booking_out_url_pair,
    build_reservation_url,
)

register = template.Library()


def _page_from_context(context: dict) -> str:
    request = context.get("request")
    if request is not None:
        return request.path or ""
    return ""


@register.simple_tag(takes_context=True)
def whatsapp_link(
    context: dict,
    masseuse: object | None = None,
    service: object | None = None,
    duration: str = "",
    placement: str = "unknown",
) -> str:
    masseuse_slug = getattr(masseuse, "slug", "") if masseuse else ""
    service_slug = getattr(service, "slug", "") if service else ""
    return build_booking_out_url(
        placement=placement,
        masseuse_slug=str(masseuse_slug),
        service_slug=str(service_slug),
        duration=duration,
        page=_page_from_context(context),
        studio="opletalova",
    )


@register.simple_tag(takes_context=True)
def booking_out_link(
    context: dict,
    placement: str,
    masseuse: object | None = None,
    service: object | None = None,
    duration: str = "",
) -> str:
    masseuse_slug = getattr(masseuse, "slug", "") if masseuse else ""
    service_slug = getattr(service, "slug", "") if service else ""
    return build_booking_out_url(
        placement=placement,
        masseuse_slug=str(masseuse_slug),
        service_slug=str(service_slug),
        duration=duration,
        page=_page_from_context(context),
        studio="opletalova",
    )


@register.simple_tag(takes_context=True)
def whatsapp_url(context: dict, placement: str = "unknown") -> str:
    """Return Opletalova booking URL.  Templates that need a chooser should
    use ``whatsapp_chooser_urls`` instead."""
    return build_booking_out_url(
        placement=placement,
        page=_page_from_context(context),
        studio="opletalova",
    )


@register.simple_tag(takes_context=True)
def whatsapp_chooser_urls(
    context: dict,
    placement: str = "unknown",
    masseuse: object | None = None,
    service: object | None = None,
    duration: str = "",
) -> dict:
    """Return a dict with both studio booking URLs plus phone/WA display info.

    Usage in template::

        {% whatsapp_chooser_urls placement="hero" as chooser %}
        <a href="{{ chooser.opletalova_url }}"
           data-wa-chooser
           data-wa-opletalova="{{ chooser.opletalova_url }}"
           data-wa-soukenicka="{{ chooser.soukenicka_url }}">
          Rezervovat
        </a>
    """
    from django.conf import settings as django_settings

    masseuse_slug = getattr(masseuse, "slug", "") if masseuse else ""
    service_slug = getattr(service, "slug", "") if service else ""
    page = _page_from_context(context)
    opletalova_url, soukenicka_url = build_booking_out_url_pair(
        placement=placement,
        masseuse_slug=str(masseuse_slug),
        service_slug=str(service_slug),
        duration=duration,
        page=page,
    )
    return {
        "opletalova_url": opletalova_url,
        "soukenicka_url": soukenicka_url,
        "phone_opletalova": django_settings.PHONE_OPLETALOVA,
        "phone_soukenicka": django_settings.PHONE_SOUKENICKA,
        "wa_opletalova": django_settings.PHONE_OPLETALOVA_WA,
        "wa_soukenicka": django_settings.PHONE_SOUKENICKA_WA,
    }


@register.simple_tag(takes_context=True)
def reservation_link(context: dict, placement: str) -> str:
    return build_reservation_url(placement=placement, page=_page_from_context(context))
