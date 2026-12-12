"""Retire Soukenická (+420 778 622 334) — owner decision 2026-12-12.

Only Opletalova (+420 797 669 633) may appear on the site.

What this migration does
------------------------
1. Scrubs every content text field in the project apps: any occurrence of
   778 622 334 (all notations) is replaced by 797 669 633 in the same
   notation using :func:`scrub_phones`.
2. Explicitly fixes SiteSettings phone columns that may still hold the
   Soukenická number.

Idempotent: running twice produces the same result.
Reverse: no-op (forward-only by policy).
"""

from django.db import migrations, models

# Migration-time literal values.
_OPLETALOVA        = '+420 797 669 633'
_OPLETALOVA_DIGITS = '420797669633'
_OPLETALOVA_WA     = 'https://wa.me/420797669633'
_ALLOWED_NATIONALS = frozenset({'797669633'})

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
        out.append(f)
    return out


def fix_phones(apps, schema_editor):
    from apps.core.phone_scrub import foreign_phones, scrub_phones

    total = 0

    for label in _PROJECT_APPS:
        try:
            app_config = apps.get_app_config(label)
        except LookupError:
            continue
        for model in app_config.get_models():
            if model._meta.label_lower in _SKIP_MODELS:
                continue
            char_text_fields = _content_fields(model)
            if not char_text_fields:
                continue
            for obj in model.objects.all().iterator():
                changed = []
                for field in char_text_fields:
                    name = field.name
                    val = getattr(obj, name, None)
                    if not isinstance(val, str) or not foreign_phones(val, _ALLOWED_NATIONALS):
                        continue
                    new_val = scrub_phones(
                        val,
                        allowed=_ALLOWED_NATIONALS,
                        fallback='797669633',
                    )
                    if new_val is not val and new_val != val:
                        setattr(obj, name, new_val)
                        changed.append(name)
                        total += 1
                if changed:
                    obj.save(update_fields=changed)

    # Explicitly fix SiteSettings phone columns.
    try:
        SiteSettings = apps.get_model('core', 'SiteSettings')
        site, _ = SiteSettings.objects.get_or_create(pk=1)
        needs_save = []
        for col in ('phone_primary', 'rotation_phone_1', 'rotation_phone_2',
                    'rotation_phone_3', 'location_phone_1', 'phone_secondary',
                    'location_phone_2'):
            val = getattr(site, col, '') or ''
            if '778' in val.replace(' ', ''):
                setattr(site, col, _OPLETALOVA)
                needs_save.append(col)
                total += 1
        if site.whatsapp_number and '778' in site.whatsapp_number.replace(' ', ''):
            site.whatsapp_number = _OPLETALOVA_DIGITS
            needs_save.append('whatsapp_number')
            total += 1
        if needs_save:
            site.save(update_fields=needs_save)
    except Exception as exc:  # noqa: BLE001
        print(f'[0011] SiteSettings fix skipped: {exc}')

    print(f'[0011] jen_opletalova: {total} replacement(s) applied.')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0010_dve_cisla_studii'),
    ]

    operations = [
        migrations.RunPython(fix_phones, migrations.RunPython.noop),
    ]
