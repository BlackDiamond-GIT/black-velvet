"""Build first-party booking redirect URLs (click tracking before wa.me)."""

from __future__ import annotations

import urllib.parse

from django.urls import reverse

from .utils import STUDIO_OPLETALOVA, STUDIO_SOUKENICKA


def build_booking_out_url(
    *,
    placement: str,
    masseuse_slug: str = "",
    service_slug: str = "",
    duration: str = "",
    page: str = "",
    studio: str = "",
) -> str:
    """Return /booking/out/?placement=… for server-side click logging.

    ``studio`` should be ``"opletalova"`` or ``"soukenicka"``.  When omitted,
    the redirect view defaults to Opletalova.
    """
    params: dict[str, str] = {"placement": placement}
    if masseuse_slug:
        params["masseuse"] = masseuse_slug
    if service_slug:
        params["service"] = service_slug
    if duration:
        params["duration"] = duration
    if page:
        params["page"] = page[:200]
    if studio:
        params["studio"] = studio
    query = urllib.parse.urlencode(params)
    return f"{reverse('booking:booking_out')}?{query}"


def build_booking_out_url_pair(
    *,
    placement: str,
    masseuse_slug: str = "",
    service_slug: str = "",
    duration: str = "",
    page: str = "",
) -> tuple[str, str]:
    """Return (opletalova_url, soukenicka_url) pair for the studio chooser."""
    return (
        build_booking_out_url(
            placement=placement,
            masseuse_slug=masseuse_slug,
            service_slug=service_slug,
            duration=duration,
            page=page,
            studio=STUDIO_OPLETALOVA,
        ),
        build_booking_out_url(
            placement=placement,
            masseuse_slug=masseuse_slug,
            service_slug=service_slug,
            duration=duration,
            page=page,
            studio=STUDIO_SOUKENICKA,
        ),
    )


def build_reservation_url(*, placement: str, page: str = "") -> str:
    """Return reservation URL with click-tracking query params."""
    params: dict[str, str] = {"placement": placement}
    if page:
        params["page"] = page[:200]
    query = urllib.parse.urlencode(params)
    return f"{reverse('reservation_page')}?{query}"
