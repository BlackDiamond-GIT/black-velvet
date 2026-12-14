"""Unit tests for apps.core.phone_scrub.

Adapted from the shared test_phone_scrub.py for Django's TestCase runner.
All 54 cases from the original are present.
"""

from django.test import TestCase

from apps.core.phone_scrub import (
    foreign_phones,
    national_number,
    rewrite_content,
    scrub_phones,
)

OPL = "776599705"
SOU = "778622334"
ALLOWED = {OPL}  # owner decision 2026-12-12: Opletalova only
STUDIOS = (("Opletalova", OPL), ("SoukenickĂˇ", SOU))
NBSP = " "


def scrub(text):
    return scrub_phones(text, allowed=ALLOWED, fallback=OPL)


class NationalNumberTests(TestCase):
    def test_plus_420_spaced(self):
        self.assertEqual(national_number("+420 776 599 705"), OPL)

    def test_00420_compact(self):
        self.assertEqual(national_number("00420776599705"), OPL)

    def test_420_compact(self):
        self.assertEqual(national_number("420776599705"), OPL)

    def test_national_spaced(self):
        self.assertEqual(national_number("776 599 705"), OPL)

    def test_tel_sou(self):
        self.assertEqual(national_number("tel:+420778622334"), SOU)

    def test_empty(self):
        self.assertEqual(national_number(""), "")

    def test_none(self):
        self.assertEqual(national_number(None), "")

    def test_too_short(self):
        self.assertEqual(national_number("12345"), "")


class ForeignNumberReplacedTests(TestCase):
    def test_plus420_spaced(self):
        self.assertEqual(scrub("+420 607 365 598"), "+420 776 599 705")

    def test_plus420_compact(self):
        self.assertEqual(scrub("+420607365598"), "+420776599705")

    def test_00420_spaced(self):
        self.assertEqual(scrub("00420 607 365 598"), "00420 776 599 705")

    def test_local_spaced(self):
        self.assertEqual(scrub("607 365 598"), "776 599 705")

    def test_local_dotted(self):
        self.assertEqual(scrub("607.365.598"), "776.599.705")

    def test_local_hyphen(self):
        self.assertEqual(scrub("607-365-598"), "776-599-705")

    def test_nbsp_spaced(self):
        self.assertEqual(scrub(f"+420{NBSP}607{NBSP}365{NBSP}598"), f"+420{NBSP}776{NBSP}599{NBSP}705")

    def test_html_nbsp(self):
        self.assertEqual(scrub("+420&nbsp;607&nbsp;365&nbsp;598"), "+420&nbsp;776&nbsp;599&nbsp;705")

    def test_777(self):
        self.assertEqual(scrub("+420 777 060 456"), "+420 776 599 705")

    def test_tel_href(self):
        self.assertEqual(scrub('href="tel:+420607365598"'), 'href="tel:+420776599705"')

    def test_tel_href_national(self):
        self.assertEqual(scrub('href="tel:607365598"'), 'href="tel:776599705"')

    def test_tel_href_420(self):
        self.assertEqual(scrub('href="tel:420607365598"'), 'href="tel:420776599705"')

    def test_wa_me_href(self):
        self.assertEqual(
            scrub('href="https://wa.me/420607365598?text=Dobr%C3%BD"'),
            'href="https://wa.me/420776599705?text=Dobr%C3%BD"',
        )

    def test_whatsapp_api(self):
        self.assertEqual(
            scrub("https://api.whatsapp.com/send?phone=420607365598&text=a"),
            "https://api.whatsapp.com/send?phone=420776599705&text=a",
        )

    def test_json_ld(self):
        self.assertEqual(scrub('"telephone": "+420607365598"'), '"telephone": "+420776599705"')

    def test_in_sentence(self):
        self.assertEqual(scrub("Volejte +420 607 365 598."), "Volejte +420 776 599 705.")

    def test_in_parens(self):
        self.assertEqual(scrub("(+420 607 365 598)"), "(+420 776 599 705)")


class AllowedNumbersKeptTests(TestCase):
    """Only Opletalova is in ALLOWED; Soukenická is now foreign."""

    def test_opl_display(self):
        t = "+420 776 599 705"
        self.assertEqual(scrub(t), t)

    def test_opl_wa(self):
        t = "https://wa.me/420776599705?text=x"
        self.assertEqual(scrub(t), t)

    def test_opl_tel_href(self):
        t = 'href="tel:+420776599705"'
        self.assertEqual(scrub(t), t)


class RetiredSoukenickaForeignTests(TestCase):
    """Soukenická (+420 778 622 334) retired 2026-12-12 — now foreign."""

    def test_sou_display_replaced(self):
        result = scrub("+420 778 622 334")
        self.assertEqual(result, "+420 776 599 705")

    def test_sou_tel_href_replaced(self):
        result = scrub('href="tel:+420778622334"')
        self.assertEqual(result, 'href="tel:+420776599705"')

    def test_sou_local_replaced(self):
        result = scrub("778 622 334")
        self.assertEqual(result, "776 599 705")


class NonPhonesUntouchedTests(TestCase):
    def test_cloudinary(self):
        t = "https://res.cloudinary.com/x/image/upload/v1712345678/a.jpg"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_v_prefix(self):
        t = "v1420123456789"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_id_param(self):
        t = "id=420111222333444"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_price(self):
        t = "cena 1 420 KÄŤ"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_long_price(self):
        t = "1 234 567 890 KÄŤ"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_decimal_prefix(self):
        t = "14.420607365598"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_filename(self):
        t = "photo-607365598.jpg"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_bare_nine_digits(self):
        t = "607365598"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_div_id(self):
        t = '<div id="m607365598">'
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_data_id(self):
        t = 'data-id="607365598"'
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_ico_dic(self):
        t = "IÄŚO 12345678, DIÄŚ CZ12345678"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_datetime(self):
        t = "2026-12-08 13:05:59"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_gtm(self):
        t = "GTM-KSKSGNL8 G-1234567890"
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())

    def test_empty_string(self):
        t = ""
        self.assertEqual(scrub(t), t)
        self.assertEqual(foreign_phones(t, ALLOWED), set())


class ScrubReportsReplacementsTests(TestCase):
    def test_reports_replacements_and_handles_empty(self):
        seen = []
        out = scrub_phones(
            "a +420 607 365 598 b tel:+420777060456",
            allowed=ALLOWED,
            fallback=SOU,
            on_replace=lambda old, new: seen.append((old, new)),
        )
        self.assertEqual(out, "a +420 778 622 334 b tel:+420778622334")
        self.assertEqual(seen, [("+420 607 365 598", "+420 778 622 334"), ("+420777060456", "+420778622334")])
        self.assertEqual(scrub_phones("", allowed=ALLOWED, fallback=OPL), "")
        self.assertIsNone(scrub_phones(None, allowed=ALLOWED, fallback=OPL))


class ForeignPhonesListsOnlyForeignTests(TestCase):
    def test_lists_foreign(self):
        html = (
            '<a href="tel:+420776599705">+420 776 599 705</a> '
            '<a href="https://wa.me/420607365598">WA</a>'
            " +420 777 060 456 v1712345678"
        )
        self.assertEqual(foreign_phones(html, ALLOWED), {"607365598", "777060456"})
        self.assertEqual(foreign_phones(None, ALLOWED), set())


class RewriteContentTests(TestCase):
    def test_tel_link_becomes_one_link_per_studio(self):
        src = '<p>Volejte <a href="tel:+420607365598" class="x">+420 607 365 598</a> kdykoli.</p>'
        self.assertEqual(
            rewrite_content(src, studios=STUDIOS),
            '<p>Volejte <a href="tel:+420776599705" class="x">+420 776 599 705</a> (Opletalova) / '
            '<a href="tel:+420778622334" class="x">+420 778 622 334</a> (SoukenickĂˇ) kdykoli.</p>',
        )

    def test_whatsapp_link_keeps_text_and_query(self):
        src = '<a rel="noopener" href="https://wa.me/420607365598?text=Dobr%C3%BD%20den">WhatsApp</a>'
        self.assertEqual(
            rewrite_content(src, studios=STUDIOS),
            '<a rel="noopener" href="https://wa.me/420776599705?text=Dobr%C3%BD%20den">WhatsApp</a> (Opletalova) / '
            '<a rel="noopener" href="https://wa.me/420778622334?text=Dobr%C3%BD%20den">WhatsApp</a> (SoukenickĂˇ)',
        )

    def test_bare_number_names_both_studios(self):
        self.assertEqual(
            rewrite_content("Rezervace na +420 607 365 598.", studios=STUDIOS),
            "Rezervace na +420 776 599 705 (Opletalova) / +420 778 622 334 (SoukenickĂˇ).",
        )
        self.assertEqual(
            rewrite_content("tel. 607 365 598", studios=STUDIOS),
            "tel. 776 599 705 (Opletalova) / 778 622 334 (SoukenickĂˇ)",
        )

    def test_respects_site_order(self):
        reverse = (("SoukenickĂˇ", SOU), ("Opletalova", OPL))
        self.assertEqual(
            rewrite_content("+420 607 365 598", studios=reverse),
            "+420 778 622 334 (SoukenickĂˇ) / +420 776 599 705 (Opletalova)",
        )

    def test_other_link_target_falls_back_to_first(self):
        src = '<area href="tel:+420607365598">'
        self.assertEqual(rewrite_content(src, studios=STUDIOS), '<area href="tel:+420776599705">')

    def test_idempotent_and_leaves_clean_text_alone(self):
        src = (
            '<p><a href="tel:+420607365598">+420 607 365 598</a>, WhatsApp '
            '<a href="https://wa.me/420607365598">zde</a>, nebo 607 365 598.</p>'
        )
        once = rewrite_content(src, studios=STUDIOS)
        # Use the allowed set derived from STUDIOS (not site-level ALLOWED) for
        # the idempotency check; rewrite_content uses its own studios-derived set.
        studios_allowed = {national for _, national in STUDIOS}
        self.assertEqual(foreign_phones(once, studios_allowed), set())
        self.assertIs(rewrite_content(once, studios=STUDIOS), once)
        clean = '<a href="tel:+420776599705">+420 776 599 705</a> a v1712345678'
        self.assertIs(rewrite_content(clean, studios=STUDIOS), clean)
        self.assertEqual(rewrite_content("", studios=STUDIOS), "")
        self.assertIsNone(rewrite_content(None, studios=STUDIOS))

    def test_link_to_allowed_number_is_not_split(self):
        src = '<a href="tel:+420778622334">SoukenickĂˇ</a> a jinak +420 607 365 598'
        self.assertEqual(
            rewrite_content(src, studios=STUDIOS),
            '<a href="tel:+420778622334">SoukenickĂˇ</a> a jinak '
            "+420 776 599 705 (Opletalova) / +420 778 622 334 (SoukenickĂˇ)",
        )

    def test_two_links_in_one_paragraph_are_split_separately(self):
        src = '<a href="tel:+420607365598">A</a> text <a href="tel:+420777060456">B</a>'
        self.assertEqual(
            rewrite_content(src, studios=STUDIOS),
            '<a href="tel:+420776599705">A</a> (Opletalova) / <a href="tel:+420778622334">A</a> (SoukenickĂˇ)'
            " text "
            '<a href="tel:+420776599705">B</a> (Opletalova) / <a href="tel:+420778622334">B</a> (SoukenickĂˇ)',
        )

