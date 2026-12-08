"""Safety net for the rule "only our two phone numbers on the website".

Owner's decision of 8 Dec 2026: the website may show only the phone of the
Opletalova studio and the phone of the Soukenická studio, nothing else. This
module holds the number-matching logic; the numbers themselves live in the
site's constants module and are passed in, so this file is identical on every
site of the studios (the regex is the one that has guarded tantra-prague.com
since 30 Oct 2026).

Two tools:

* :func:`scrub_phones` — runtime net for whole HTML responses. A foreign
  number is replaced by ``fallback`` in the same notation, so it is safe inside
  ``href``, attributes and JSON-LD. It never raises and never touches digit
  runs that are not phones (image versions, IDs, prices).
* :func:`rewrite_content` — one-off rewrite of stored copy (articles, FAQ,
  CMS pages) in data migrations: a ``tel:``/WhatsApp link to a foreign number
  becomes one link per studio, a bare foreign number becomes both numbers with
  their street names.

No Django imports here on purpose: the module is unit-testable on its own.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Sequence

__all__ = [
    "PHONE_RE",
    "foreign_phones",
    "national_number",
    "rewrite_content",
    "scrub_phones",
]


def national_number(value: str | None) -> str:
    """Return the nine national digits of a Czech number in any notation, or ``""``.

    ``+420 797 669 633``, ``00420797669633``, ``420797669633`` and
    ``797 669 633`` all give ``797669633``.
    """
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 14 and digits.startswith("00420"):
        digits = digits[5:]
    elif len(digits) == 12 and digits.startswith("420"):
        digits = digits[3:]
    return digits if len(digits) == 9 else ""


# A separator between digit groups: space, no-break spaces (raw or as the HTML
# entity a rich-text editor writes), dot or hyphen. Kept in the match so the
# replacement keeps the notation of each occurrence.
_SEP = r"(?:[   .\-]|&nbsp;|&#160;)"
# Not the tail of a longer number ("1 234 567 890", "14.420797669633").
_NOT_AFTER_NUMBER = r"(?<!\d[   .,\-])(?<!\d&nbsp;)(?<!\d&#160;)"
PHONE_RE = re.compile(
    # Cheap first test: only a digit or "+" can start a number.
    r"(?=[+\d])"
    # Never glued to a word or a "+": keeps image versions (v1712345678),
    # map IDs and hashes out.
    r"(?<![\w+])"
    # "+420" starts a number wherever it stands; "00420", "420" and a bare
    # number only when they do not continue a number before them.
    rf"(?P<prefix>\+420{_SEP}?|{_NOT_AFTER_NUMBER}(?:00)?420{_SEP}?|{_NOT_AFTER_NUMBER})"
    rf"(?P<a>[2-9]\d\d)(?P<s1>{_SEP}?)(?P<b>\d{{3}})(?P<s2>{_SEP}?)(?P<c>\d{{3}})"
    # Not followed by more digits or a file extension.
    rf"(?!\w|{_SEP}\d|\.[A-Za-z])"
)
# A bare run of nine digits counts as a phone only right after one of these.
_PHONE_CONTEXTS = ("tel:", "callto:", "wa.me/", "phone=")


def _context_before(text: str, start: int) -> str:
    return text[max(0, start - 8) : start].lower()


def _is_phone(match: re.Match[str], before: str) -> bool:
    """A prefixed number, a 3-3-3 group, or nine digits after tel:/wa.me/…"""
    return bool(
        match["prefix"] or (match["s1"] and match["s2"]) or before.endswith(_PHONE_CONTEXTS)
    )


def _in_notation(match: re.Match[str], national: str) -> str:
    """``national`` written with the prefix and separators of ``match``."""
    return f"{match['prefix']}{national[:3]}{match['s1']}{national[3:6]}{match['s2']}{national[6:]}"


def foreign_phones(text: str | None, allowed: Collection[str]) -> set[str]:
    """National digits of every phone number in ``text`` that is not in ``allowed``.

    For guard tests: ``assert not foreign_phones(html, ALLOWED_NATIONALS)``.
    """
    found: set[str] = set()
    if not text:
        return found
    for match in PHONE_RE.finditer(text):
        if not _is_phone(match, _context_before(text, match.start())):
            continue
        national = match["a"] + match["b"] + match["c"]
        if national not in allowed:
            found.add(national)
    return found


def scrub_phones(
    text: str,
    *,
    allowed: Collection[str],
    fallback: str,
    on_replace: Callable[[str, str], None] | None = None,
) -> str:
    """Replace every phone number not in ``allowed`` with ``fallback``, same notation.

    ``allowed`` and ``fallback`` are nine-digit national numbers. A foreign
    ``+420 xxx xxx xxx`` becomes ``+420 <fallback>`` with the same spacing,
    ``tel:+420xxxxxxxxx`` and ``wa.me/420xxxxxxxxx`` keep their form. Text
    without a foreign number is returned unchanged.
    """
    if not text:
        return text

    def _replace(match: re.Match[str]) -> str:
        if not _is_phone(match, _context_before(text, match.start())):
            return match.group(0)  # an ID, not a phone
        if match["a"] + match["b"] + match["c"] in allowed:
            return match.group(0)
        new = _in_notation(match, fallback)
        if on_replace is not None:
            on_replace(match.group(0), new)
        return new

    return PHONE_RE.sub(_replace, text)


_PHONE_LINK_RE = re.compile(
    r"<a\b[^>]*\bhref\s*=\s*(?P<q>[\"'])"
    r"(?:tel:|callto:|https?://(?:wa\.me/|(?:api|web)\.whatsapp\.com/send/?\?(?:[^\"'>]*&(?:amp;)?)?phone=))"
    r"[^\"'>]*(?P=q)[^>]*>.*?</a\s*>",
    re.IGNORECASE | re.DOTALL,
)


def rewrite_content(text: str, *, studios: Sequence[tuple[str, str]]) -> str:
    """Rewrite stored copy so that it names only the studios' numbers.

    ``studios`` is the site's ordered list of ``(street label, national number)``.

    * ``<a href="tel:…">…</a>`` or a WhatsApp link whose target is a foreign
      number becomes one link per studio, each followed by its street name:
      ``<a href="tel:+420797669633">+420 797 669 633</a> (Opletalova) / <a …>…</a> (Soukenická)``.
    * A bare foreign number in text becomes
      ``+420 797 669 633 (Opletalova) / +420 778 622 334 (Soukenická)``.
    * A foreign number in any other link target falls back to the first studio.

    Idempotent: text that already names only the studios' numbers is returned
    unchanged.
    """
    if not text:
        return text
    allowed = {national for _label, national in studios}
    first = studios[0][1]
    if not foreign_phones(text, allowed):
        return text

    def _split_link(match: re.Match[str]) -> str:
        link = match.group(0)
        if not foreign_phones(link, allowed):
            return link
        return " / ".join(
            f"{scrub_phones(link, allowed=allowed, fallback=national)} ({label})"
            for label, national in studios
        )

    text = _PHONE_LINK_RE.sub(_split_link, text)

    def _both(match: re.Match[str]) -> str:
        before = _context_before(text, match.start())
        if not _is_phone(match, before):
            return match.group(0)
        if match["a"] + match["b"] + match["c"] in allowed:
            return match.group(0)
        if before.endswith(_PHONE_CONTEXTS):
            return _in_notation(match, first)  # a link target cannot hold two numbers
        return " / ".join(f"{_in_notation(match, national)} ({label})" for label, national in studios)

    return PHONE_RE.sub(_both, text)
