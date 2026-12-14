"""Opletalova number back to +420 797 669 633 (Martin's decision 2026-12-14).

The switch to +420 776 599 705 earlier that day was stopped: the site keeps
the original Opletalova number. The previous migration already ran on the
live database, so this forward migration writes the original number back.

The new number in any notation (``+420 776 599 705``, ``+420776599705``,
``420776599705``, ``776-599-705``, ``&nbsp;`` spacing, ``tel:``/``wa.me/``/
``phone=`` links) becomes the original one in the same notation, in exactly
the fields the previous migration rewrote. Only the nine national digits
change. Customer data, logs and media records are left alone, as before.

Idempotent; forward-only (backwards is a no-op).
"""

import re

from django.db import migrations, models

# Frozen: only the nine national digits change, prefix and separators are kept.
_SEP = r'(?:[   .\-]|&nbsp;|&#160;)'
_OLD_RE = re.compile(
    rf'(?:(?<=420)|(?<!\d))776(?P<s1>{_SEP}?)599(?P<s2>{_SEP}?)705(?!\d)'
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
    return _OLD_RE.sub(lambda m: f"797{m['s1']}669{m['s2']}633", text)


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

    print(f'\n[0015] cislo_797_669_633_zpet: {sum(counts.values())} field(s) changed.')
    for key in sorted(counts):
        print(f'[0015]   {key}: {counts[key]}')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0014_cislo_797_669_633_zpet'),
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
