"""New Opletalova number +420 776 599 705 — owner decision 2026-12-14.

The old Opletalova number +420 797 669 633 was misused and must not appear on
the site in any notation. The new number is used for phone and WhatsApp.

What this migration does
------------------------
1. Every content text field in the project apps: the old number in any notation
   (``+420 797 669 633``, ``+420797669633``, ``420797669633``, ``797-669-633``,
   ``tel:``/``wa.me/``/``phone=`` links, ``&nbsp;`` spacing) becomes the new one
   in the same notation. Only the nine national digits change.
2. ``SiteSettings.whatsapp_url`` and ``LegacyRedirect.new_path`` (URL/path
   columns, skipped by step 1) get the same swap explicitly.

Not touched: customer data and logs (reservations, contact messages, booking
clicks), media records, and identifier/URL/path/slug/e-mail/hash/icon columns.
Other numbers are left as they are.

The numbers are frozen here so the migration keeps doing what it did when it
ran, whatever settings.STUDIOS turns into later.

Idempotent: running twice produces the same result.
Reverse: no-op (forward-only by policy).
"""

import re

from django.db import migrations, models

# Frozen: only the nine national digits change, prefix and separators are kept.
_SEP = r'(?:[   .\-]|&nbsp;|&#160;)'
_OLD_RE = re.compile(
    rf'(?:(?<=420)|(?<!\d))797(?P<s1>{_SEP}?)669(?P<s2>{_SEP}?)633(?!\d)'
)

# Customer data and logs: a customer's own number is not a studio number.
_SKIP_MODELS = frozenset({
    'reservations.reservation',
    'pages.contactmessage',
    'booking.bookingclick',
    'media_library.cloudinaryimage',
})
# Text fields that hold identifiers, paths or URLs, never copy.
_SKIP_FIELD_PARTS = ('url', 'embed', 'slug', 'email', 'path', 'hash', '_id', 'icon')

_PROJECT_APPS = (
    'core', 'blog', 'pages', 'services', 'team',
    'booking', 'reservations',
)


def _swap(text):
    return _OLD_RE.sub(lambda m: f"776{m['s1']}599{m['s2']}705", text)


def _content_fields(model):
    out = []
    for f in model._meta.concrete_fields:
        if not isinstance(f, (models.CharField, models.TextField)):
            continue
        if isinstance(f, (models.SlugField, models.EmailField, models.URLField)):
            continue
        if f.choices or f.primary_key or f.unique:
            continue
        if any(part in f.name for part in _SKIP_FIELD_PARTS):
            continue
        out.append(f.name)
    return out


def _swap_fields(model, names, label, counts):
    for obj in model.objects.all().iterator():
        changes = {}
        for name in names:
            val = getattr(obj, name, None)
            if not isinstance(val, str) or not val:
                continue
            new_val = _swap(val)
            if new_val != val:
                changes[name] = new_val
        if changes:
            model.objects.filter(pk=obj.pk).update(**changes)
            for name in changes:
                key = f'{label}.{name}'
                counts[key] = counts.get(key, 0) + 1


def swap_number(apps, schema_editor):
    counts = {}
    for label in _PROJECT_APPS:
        try:
            app_config = apps.get_app_config(label)
        except LookupError:
            continue
        for model in app_config.get_models():
            if model._meta.label_lower in _SKIP_MODELS:
                continue
            names = _content_fields(model)
            if names:
                _swap_fields(model, names, model._meta.label_lower, counts)

    SiteSettings = apps.get_model('core', 'SiteSettings')
    _swap_fields(SiteSettings, ('whatsapp_url',), 'core.sitesettings', counts)
    LegacyRedirect = apps.get_model('core', 'LegacyRedirect')
    _swap_fields(LegacyRedirect, ('new_path',), 'core.legacyredirect', counts)

    print(f'\n[0013] cislo_776_599_705: {sum(counts.values())} field(s) changed.')
    for key in sorted(counts):
        print(f'[0013]   {key}: {counts[key]}')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0012_cislo_776_599_705'),
        ('blog', '0001_initial'),
        ('pages', '0003_multi_currency_and_shifts'),
        ('services', '0005_deactivate_old_services_add_new'),
        ('team', '0004_alter_masseuse_options_masseuse_age_masseuse_bust_and_more'),
        ('booking', '0005_rename_booking_cl_clicked_7a8b2d_idx_booking_boo_clicked_ea19a3_idx'),
        ('reservations', '0002_admin_verbose_names'),
    ]

    operations = [
        migrations.RunPython(swap_number, migrations.RunPython.noop),
    ]
