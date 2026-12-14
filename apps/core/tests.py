from html import unescape

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import translation

from django.conf import settings
from django.conf import settings as django_settings

from apps.core.models import SiteSettings
from apps.core.seed_loader import load_bundle
from apps.services.models import Service

from apps.core.i18n import translate_url_for_language
from apps.core.phone_scrub import foreign_phones, scrub_phones


class DefaultLanguageRoutingTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_root_serves_czech_without_redirect(self):
        response = self.client.get(
            '/',
            HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Language'], 'cs')

    def test_root_no_longer_redirects_to_en(self):
        response = self.client.get(
            '/',
            HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9',
        )
        self.assertNotEqual(response.status_code, 302)

    def test_english_still_available_under_prefix(self):
        response = self.client.get('/en/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Language'], 'en')

    def test_legacy_cs_prefix_redirects_to_root(self):
        response = self.client.get('/cs/')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/')

    def test_legacy_cs_path_redirects_without_prefix(self):
        response = self.client.get('/cs/masaze/')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/masaze/')

    def test_home_reverse_uses_unprefixed_czech_url(self):
        with translation.override('cs'):
            self.assertEqual(reverse('core:home'), '/')

    def test_translate_url_from_english_to_czech(self):
        self.assertEqual(translate_url_for_language('/en/', 'cs'), '/')
        self.assertEqual(translate_url_for_language('/en/masaze/', 'cs'), '/masaze/')

    def test_set_language_switches_from_english_to_czech(self):
        home_en = self.client.get('/en/')
        token = home_en.context['csrf_token']
        response = self.client.post(
            reverse('set_language'),
            {
                'language': 'cs',
                'next': '/en/',
                'csrfmiddlewaretoken': token,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request['PATH_INFO'], '/')
        self.assertEqual(response['Content-Language'], 'cs')


class PragueRelaxPublicContentTests(TestCase):
    def setUp(self):
        self.client = Client()
        translation.deactivate()  # guard against language-state leakage from prior test classes

    def test_contact_defaults_use_new_salon_details(self):
        """Owner decision 2026-12-12: exactly one number (Opletalova), no MAIN."""
        site = SiteSettings.load()
        # SITE_PHONE was removed — the new API exposes PHONE_OPLETALOVA only
        self.assertEqual(settings.PHONE_OPLETALOVA, '+420 776 599 705')
        self.assertFalse(hasattr(settings, 'PHONE_SOUKENICKA'), 'PHONE_SOUKENICKA must not exist')
        self.assertFalse(hasattr(settings, 'PHONE_MAIN'), 'PHONE_MAIN must not exist')
        self.assertFalse(hasattr(settings, 'SITE_PHONE'), 'SITE_PHONE must not exist')
        self.assertEqual(settings.SITE_ADDRESS, 'Lužická 1416/29, 120 00 Vinohrady')
        # get_active_phone_display returns Opletalova
        self.assertEqual(site.get_active_phone_display(), '+420 776 599 705')
        self.assertEqual(site.get_active_whatsapp_number(), '420776599705')
        # Only Opletalova accessible via get_all_phones()
        phones = site.get_all_phones()
        self.assertEqual(len(phones), 1)
        self.assertEqual(phones[0]['label'], 'Opletalova')
        self.assertNotIn('607', str(phones))
        self.assertNotIn('778', str(phones))

    def test_home_uses_requested_seo_and_legal_notice(self):
        response = self.client.get('/')
        self.assertContains(response, 'Black Velvet Spa | Luxusní relaxační masáže Vinohrady')
        self.assertContains(response, 'Prémiový masážní salon v Praze na Vinohradech (Lužická 29).')
        self.assertContains(response, 'Prague relax s.r.o.')
        self.assertContains(response, 'IČO: 23481412')
        self.assertContains(response, 'registrovaná ochranná známka')

    def test_legal_notice_and_home_seo_are_translated(self):
        english = self.client.get('/en/')
        self.assertContains(english, 'The operator of Black Velvet Spa is Prague relax s.r.o.')
        self.assertContains(english, 'Black Velvet Spa | Luxury Relaxation Massages Vinohrady')
        self.assertIn(
            "Premium massage salon in Prague's Vinohrady district (Lužická 29).",
            unescape(english.content.decode()),
        )

        russian = self.client.get('/ru/')
        self.assertContains(russian, 'Оператор салона Black Velvet Spa')
        self.assertContains(russian, 'Black Velvet Spa | Роскошный расслабляющий массаж на Виноградах')
        self.assertContains(russian, 'Премиальный массажный салон в Праге на Виноградах (Lužická 29).')

    def test_contact_and_privacy_identify_operator_separately_from_salon(self):
        contact = self.client.get(reverse('pages:contact'))
        self.assertContains(contact, 'Provozovatel')
        self.assertContains(contact, 'Chvalská 718/10, Hloubětín, 198 00 Praha 9')
        self.assertContains(contact, 'Lužická 1416/29, 120 00 Vinohrady')

        privacy = self.client.get(reverse('pages:privacy'))
        self.assertContains(privacy, 'Správce údajů')
        self.assertContains(privacy, 'Provozovna')
        self.assertContains(privacy, 'Prague relax s.r.o.')

    def test_contact_places_operator_details_directly_under_address(self):
        for path in ('/kontakt/', '/en/kontakt/', '/ru/kontakt/'):
            response = self.client.get(path)
            html = response.content.decode()
            address_group = html.index('class="contact-card-group')
            address = html.index('Lužická 1416/29', address_group)
            operator = html.index('class="contact-operator"', address)
            company = html.index('Prague relax s.r.o.', operator)
            phone_card = html.index('tel:', company)
            self.assertLess(address, operator)
            self.assertLess(operator, company)
            self.assertLess(company, phone_card)

    def test_service_seed_has_requested_copy_and_no_active_elixir_seo(self):
        services = load_bundle()['services']
        by_slug = {service['slug']: service for service in services}
        self.assertEqual(
            by_slug['vip-masaz']['short_desc_cs'],
            'Exkluzivní a individuální celotělová péče s plnou pozorností certifikovaného terapeuta za využití prémiových bio olejů.',
        )
        self.assertEqual(
            by_slug['relaxacni-masaz']['short_desc_cs'],
            'Hluboká relaxační masáž celého těla s využitím prémiových bio olejů pro odbourání stresu a psychického napětí.',
        )
        self.assertEqual(
            by_slug['relaxacni-masaz']['short_desc_en'],
            'Deep full-body relaxation massage using premium organic oils to relieve stress and mental tension.',
        )
        self.assertEqual(
            by_slug['relaxacni-masaz']['short_desc_ru'],
            'Глубокий расслабляющий массаж всего тела с использованием премиальных био-масел для снятия стресса и психического напряжения.',
        )
        self.assertEqual(
            by_slug['masaz-pro-zeny']['short_desc_cs'],
            'Speciální masáž přizpůsobená potřebám ženského těla pro hlubokou relaxaci a harmonii.',
        )
        self.assertEqual(
            by_slug['masaz-pro-zeny']['short_desc_en'],
            'Special massage tailored to the needs of the female body for deep relaxation and harmony.',
        )
        self.assertEqual(
            by_slug['masaz-pro-zeny']['short_desc_ru'],
            'Специальный массаж, адаптированный к потребностям женского тела для глубокого расслабления и гармонии.',
        )
        active_short_copy = ' '.join(
            str(service.get(field, ''))
            for service in services
            if service.get('is_active')
            for field in ('short_desc_cs', 'short_desc_en', 'short_desc_ru')
        )
        self.assertNotIn('Zklidňující regenerační rituál', active_short_copy)
        self.assertNotIn('A soothing regenerative ritual', active_short_copy)
        self.assertNotIn('Успокаивающий восстанавливающий ритуал', active_short_copy)
        active_meta = ' '.join(
            service.get('meta_title', '')
            for service in services
            if service.get('is_active')
        )
        self.assertNotIn('Black Elixir', active_meta)


class PublicRoutingAndSeoTests(TestCase):
    LANGUAGE_PREFIXES = {
        'cs': '',
        'en': '/en',
        'ru': '/ru',
    }

    def test_price_label_is_localized_in_every_language(self):
        Service.objects.create(
            name='VIP masáž',
            name_cs='VIP masáž',
            name_en='VIP Massage',
            name_ru='VIP-массаж',
            slug='vip-masaz',
            short_desc='Test',
            short_desc_cs='Test',
            short_desc_en='Test',
            short_desc_ru='Тест',
            description='Test',
            description_cs='Test',
            description_en='Test',
            description_ru='Тест',
            duration_min=30,
            duration_max=90,
            price_czk=1800,
            price_label='od 1800 Kč',
            is_active=True,
        )
        expected = {
            'cs': 'od 1800 Kč',
            'en': 'from 1800 Kč',
            'ru': 'от 1800 Kč',
        }
        for language, prefix in self.LANGUAGE_PREFIXES.items():
            response = self.client.get(f'{prefix}/masaze/vip-masaz/')
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, f'<dd>{expected[language]}</dd>', html=True)
        self.assertNotContains(
            self.client.get('/en/masaze/vip-masaz/'),
            'Price from od',
        )
        self.assertNotContains(
            self.client.get('/ru/masaze/vip-masaz/'),
            'Цена от od',
        )

    def test_masseuse_detail_redirect_ignores_slug_in_every_language(self):
        for language, prefix in self.LANGUAGE_PREFIXES.items():
            response = self.client.get(f'{prefix}/maserky/julia/')
            self.assertRedirects(
                response,
                f'{prefix}/' if prefix else '/',
                fetch_redirect_response=False,
            )

    def test_retired_services_redirect_in_every_language(self):
        retired_slugs = (
            'aromaterapie',
            'cbd-relaxacni-masaz',
            'klasicka-masaz',
            'lymfaticka-masaz',
        )
        for language, prefix in self.LANGUAGE_PREFIXES.items():
            for retired_slug in retired_slugs:
                response = self.client.get(
                    f'{prefix}/masaze/{retired_slug}/'
                )
                self.assertRedirects(
                    response,
                    f'{prefix}/masaze/relaxacni-masaz/',
                    status_code=301,
                    fetch_redirect_response=False,
                )

    def test_robots_and_sitemap_cover_all_public_languages(self):
        robots = self.client.get('/robots.txt')
        self.assertEqual(robots.status_code, 200)
        self.assertContains(
            robots,
            'Sitemap: https://black-velvet.cz/sitemap.xml',
        )
        self.assertContains(robots, 'Disallow: /en/rezervace/krok/')
        self.assertContains(robots, 'Disallow: /ru/rezervace/krok/')

        sitemap = self.client.get('/sitemap.xml')
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn('application/xml', sitemap['Content-Type'])
        sitemap_xml = sitemap.content.decode()
        self.assertIn('https://testserver/', sitemap_xml)
        self.assertIn('https://testserver/en/', sitemap_xml)
        self.assertIn('https://testserver/ru/', sitemap_xml)
        for language in ('cs', 'en', 'ru', 'x-default'):
            self.assertIn(f'hreflang="{language}"', sitemap_xml)
        for retired_slug in (
            'aromaterapie',
            'cbd-relaxacni-masaz',
            'klasicka-masaz',
            'lymfaticka-masaz',
        ):
            self.assertNotIn(retired_slug, sitemap_xml)


class PhoneNumberGuardTests(TestCase):
    """Guard tests (owner decision 2026-12-12): public pages must contain
    the Opletalova number and no forbidden number.
    These tests MUST NOT be weakened or deleted."""

    REQUIRED_OPLETALOVA = '776599705'   # bare digits, no spaces

    LANGUAGE_PREFIXES = {'cs': '', 'en': '/en', 'ru': '/ru'}

    PUBLIC_PAGES = [
        '/',
        '/masaze/',
        '/cenik/',
        '/rozvrh/',   # RedirectView -> home; follow=True in _assert_phone_guard
        '/kontakt/',
        '/o-nas/',
        '/pravidla-salonu/',
    ]

    def setUp(self):
        self.client = Client()

    def _assert_phone_guard(self, path, follow=False):
        response = self.client.get(path, follow=follow)
        self.assertIn(
            response.status_code, (200, 301, 302),
            msg=f'Unexpected status {response.status_code} for {path}',
        )
        if response.status_code != 200:
            return  # redirect targets are tested separately
        from apps.core.phone_scrub import foreign_phones
        html = response.content.decode()
        fp = foreign_phones(html, django_settings.ALLOWED_NATIONALS)
        self.assertEqual(fp, set(), msg=f'Foreign phones {fp} found in {path}')
        compact = html.replace(' ', '').replace('\u00a0', '')
        self.assertIn(
            self.REQUIRED_OPLETALOVA,
            compact,
            msg=f'Opletalova number (+420 776 599 705) missing from {path}',
        )
        self.assertNotIn(
            '778622334',
            compact,
            msg=f'Retired Soukenicka number found in {path}',
        )
        self.assertNotIn(
            '797669633',
            compact,
            msg=f'Old Opletalova number (misused, retired 2026-12-14) found in {path}',
        )

    def test_public_pages_have_opletalova_no_forbidden_cs(self):
        for page in self.PUBLIC_PAGES:
            self._assert_phone_guard(page, follow=True)

    def test_public_pages_have_opletalova_no_forbidden_en(self):
        for page in self.PUBLIC_PAGES:
            self._assert_phone_guard('/en' + page if page != '/' else '/en/', follow=True)

    def test_public_pages_have_opletalova_no_forbidden_ru(self):
        for page in self.PUBLIC_PAGES:
            self._assert_phone_guard('/ru' + page if page != '/' else '/ru/', follow=True)

    def test_404_contains_no_forbidden_number(self):
        for prefix in ('', '/en', '/ru'):
            response = self.client.get(f'{prefix}/nonexistent-page-xyz/')
            if response.status_code == 404:
                html = response.content.decode()
                fp = foreign_phones(html, django_settings.ALLOWED_NATIONALS)
                self.assertEqual(fp, set(), msg='Foreign phone found in 404 page')

    def test_booking_out_opletalova_redirects_to_wa_opletalova(self):
        response = self.client.get('/booking/out/?placement=test&studio=opletalova')
        self.assertEqual(response.status_code, 302)
        self.assertIn('420776599705', response['Location'])
        self.assertNotIn('607', response['Location'])

    def test_booking_out_soukenicka_redirects_to_opletalova(self):
        """Soukenická retired 2026-12-12: studio=soukenicka now goes to Opletalova."""
        response = self.client.get('/booking/out/?placement=test&studio=soukenicka')
        self.assertEqual(response.status_code, 302)
        self.assertIn('420776599705', response['Location'])
        self.assertNotIn('420778622334', response['Location'])

    def test_booking_out_no_studio_defaults_to_opletalova(self):
        response = self.client.get('/booking/out/?placement=test')
        self.assertEqual(response.status_code, 302)
        self.assertIn('420776599705', response['Location'])
        self.assertNotIn('607', response['Location'])

    def test_settings_allowed_phones_contains_exactly_one(self):
        from django.conf import settings
        self.assertEqual(settings.ALLOWED_PHONES, {settings.PHONE_OPLETALOVA})
        self.assertNotIn('+420 607 365 598', settings.ALLOWED_PHONES)
        self.assertNotIn('+420 778 622 334', settings.ALLOWED_PHONES)
        # Whitelist nationals — only Opletalova
        self.assertEqual(settings.ALLOWED_NATIONALS, {'776599705'})
        self.assertEqual(settings.FIRST_NATIONAL, '776599705')

    def test_json_ld_local_business_contains_opletalova_only(self):
        response = self.client.get('/')
        html = response.content.decode()
        self.assertIn('420776599705', html.replace(" ", ""))
        self.assertNotIn('420778622334', html.replace(" ", ""))
        self.assertNotIn('607365598', html.replace(" ", ""))


class PhoneScrubMiddlewareTests(TestCase):
    """Tests for PhoneScrubMiddleware.

    Uses foreign_phones() to check the whitelist invariant:
    after scrubbing, no foreign phone remains.
    An unrelated number (+420 731 234 567) is ALSO foreign and must be rewritten.
    """

    def _get_scrubbed(self, body: str) -> str:
        from apps.core.middleware import PhoneScrubMiddleware
        from django.test import RequestFactory
        from django.http import HttpResponse
        rf = RequestFactory()
        request = rf.get('/')
        response = HttpResponse(body, content_type='text/html; charset=utf-8')
        mw = PhoneScrubMiddleware(lambda r: response)
        result = mw(request)
        return result.content.decode('utf-8')

    def test_foreign_607_is_rewritten_in_all_forms(self):
        body = (
            '<a href="tel:+420607365598">+420 607 365 598</a> '
            '<a href="https://wa.me/420607365598">WA</a>'
        )
        result = self._get_scrubbed(body)
        self.assertEqual(foreign_phones(result, django_settings.ALLOWED_NATIONALS), set())

    def test_unrelated_number_is_also_rewritten(self):
        """Whitelist rule: +420 731 234 567 is foreign too and must disappear."""
        body = '<p>+420 731 234 567</p>'
        result = self._get_scrubbed(body)
        self.assertEqual(foreign_phones(result, django_settings.ALLOWED_NATIONALS), set())
        self.assertNotIn('731234567', result.replace(' ', ''))

    def test_allowed_opletalova_passes_through(self):
        """Only Opletalova is allowed; 778 is now foreign (retired 2026-12-12)."""
        body = '<a href="tel:+420776599705">+420 776 599 705</a>'
        result = self._get_scrubbed(body)
        self.assertEqual(result, body)

    def test_retired_soukenicka_is_rewritten(self):
        """Soukenická retired 2026-12-12: 778 622 334 is now foreign."""
        body = '<p>+420 778 622 334</p>'
        result = self._get_scrubbed(body)
        self.assertNotIn('778622334', result.replace(' ', ''))
        self.assertIn('776599705', result.replace(' ', ''))

    def test_old_opletalova_797_is_rewritten(self):
        """The old Opletalova number (retired 2026-12-14) is foreign in every notation."""
        body = (
            '<a href="tel:+420797669633">+420 797 669 633</a> '
            '<a href="https://wa.me/420797669633">WA</a> 797-669-633'
        )
        result = self._get_scrubbed(body)
        self.assertEqual(foreign_phones(result, django_settings.ALLOWED_NATIONALS), set())
        self.assertNotIn('797669633', result.replace(' ', '').replace('-', ''))
        self.assertIn('776599705', result.replace(' ', ''))

    def test_non_phone_digit_runs_pass_through(self):
        """False positives: none of these should change."""
        for text in [
            'src="/v1420123456789/image.jpg"',
            '<div id="420111222333444">x</div>',
            '<dd>1 420 Kč</dd>',
            'https://res.cloudinary.com/demo/image/upload/v1607365598/sample.jpg',
        ]:
            result = self._get_scrubbed(text)
            self.assertEqual(result, text, msg=f'Should be unchanged: {text!r}')

    def test_admin_path_not_touched(self):
        from apps.core.middleware import PhoneScrubMiddleware
        from django.test import RequestFactory
        from django.http import HttpResponse
        body = '<p>+420 607 365 598</p>'
        rf = RequestFactory()
        request = rf.get('/admin/core/sitesettings/')
        response = HttpResponse(body, content_type='text/html')
        mw = PhoneScrubMiddleware(lambda r: response)
        result = mw(request)
        # Admin path: untouched
        self.assertEqual(result.content.decode(), body)

    def test_scrub_exception_returns_original_response(self):
        from apps.core.middleware import PhoneScrubMiddleware
        from django.test import RequestFactory
        from django.http import HttpResponse
        rf = RequestFactory()
        request = rf.get('/')
        body = b'<p>hello</p>'
        response = HttpResponse(body, content_type='text/html')
        # Force an exception by patching _scrub
        original_scrub = PhoneScrubMiddleware._scrub
        def bad_scrub(self, req, resp):
            raise RuntimeError('injected')
        PhoneScrubMiddleware._scrub = bad_scrub
        try:
            mw = PhoneScrubMiddleware(lambda r: response)
            result = mw(request)
            self.assertEqual(result.content, body)
        finally:
            PhoneScrubMiddleware._scrub = original_scrub


class NewOpletalovaNumberMigrationTests(TestCase):
    """Migration core.0013: +420 797 669 633 becomes +420 776 599 705 (2026-12-14)."""

    @staticmethod
    def _mig():
        from importlib import import_module
        return import_module('apps.core.migrations.0013_cislo_776_599_705_data')

    def test_swap_keeps_the_notation(self):
        swap = self._mig()._swap
        cases = {
            '+420 797 669 633': '+420 776 599 705',
            '+420797669633': '+420776599705',
            '00420797669633': '00420776599705',
            '797-669-633': '776-599-705',
            '797.669.633': '776.599.705',
            '+420&nbsp;797&nbsp;669&nbsp;633': '+420&nbsp;776&nbsp;599&nbsp;705',
            '+420\u00a0797\u00a0669\u00a0633': '+420\u00a0776\u00a0599\u00a0705',
            'tel:+420797669633': 'tel:+420776599705',
            'https://wa.me/420797669633?text=x': 'https://wa.me/420776599705?text=x',
            'https://api.whatsapp.com/send?phone=420797669633': (
                'https://api.whatsapp.com/send?phone=420776599705'
            ),
        }
        for old, new in cases.items():
            self.assertEqual(swap(old), new, msg=old)
            self.assertEqual(swap(new), new, msg=f'idempotent: {new}')

    def test_swap_leaves_other_numbers_and_digit_runs(self):
        swap = self._mig()._swap
        for text in (
            '+420 607 365 598',
            '+420 778 622 334',
            'v1797669633',
            '7976696331',
            '1 797 669 6330',
        ):
            self.assertEqual(swap(text), text, msg=text)

    def test_data_is_swapped_and_customer_data_is_not(self):
        from django.apps import apps as global_apps
        from apps.core.models import LegacyRedirect
        from apps.pages.models import FAQ, ContactMessage

        site = SiteSettings.load()
        SiteSettings.objects.filter(pk=site.pk).update(
            phone_primary='+420 797 669 633',
            whatsapp_number='420797669633',
            whatsapp_url='https://wa.me/420797669633',
        )
        faq = FAQ.objects.create(question='Kde?', answer='Volejte +420 797 669 633.')
        redirect = LegacyRedirect.objects.create(
            old_path='/stara-rezervace/', new_path='https://wa.me/420797669633'
        )
        message = ContactMessage.objects.create(
            name='Host', email='host@example.com', phone='+420 797 669 633', message='797 669 633'
        )

        self._mig().swap_number(global_apps, None)

        site.refresh_from_db()
        self.assertEqual(site.phone_primary, '+420 776 599 705')
        self.assertEqual(site.whatsapp_number, '420776599705')
        self.assertEqual(site.whatsapp_url, 'https://wa.me/420776599705')
        faq.refresh_from_db()
        self.assertEqual(faq.answer, 'Volejte +420 776 599 705.')
        redirect.refresh_from_db()
        self.assertEqual(redirect.new_path, 'https://wa.me/420776599705')
        message.refresh_from_db()
        self.assertEqual(message.phone, '+420 797 669 633')
        self.assertEqual(message.message, '797 669 633')
