"""Switch from MAIN (607 365 598) to two studio numbers (owner decision 2026-12-08).

Allowed numbers after this migration:
  OPLETALOVA = +420 797 669 633  (wa.me/420797669633)
  SOUKENICKA = +420 778 622 334  (wa.me/420778622334)

607 365 598 must not appear anywhere in the public site.

What this migration does
------------------------
1. Updates SiteSettings field defaults.
2. Fixes the live SiteSettings row (pk=1):
   - phone_primary, rotation_phone_* -> OPLETALOVA
   - whatsapp_number, whatsapp_url   -> OPLETALOVA values
   - location_phone_1               -> OPLETALOVA (ignored at runtime, kept clean)
3. Sweeps the content text fields of the project apps with rewrite_content()
   from apps.core.phone_scrub. Customer data (reservations, contact messages),
   click logs and URL/slug/e-mail/identifier fields are left alone.
4. Prints a summary.

Idempotent: running twice produces the same result.
Reverse: no-op (forward-only by policy).
"""

from django.db import migrations, models

# Migration-time literal values (the only place allowed to have phone literals
# outside of settings/base.py, per the instructions).
_OPLETALOVA        = '+420 797 669 633'
_OPLETALOVA_DIGITS = '420797669633'
_OPLETALOVA_WA     = 'https://wa.me/420797669633'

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
    # Import at function level so the module is available at migration runtime.
    from apps.core.phone_scrub import foreign_phones, rewrite_content, scrub_phones
    from apps.core.phone_constants import STUDIOS, ALLOWED_NATIONALS, FIRST_NATIONAL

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
                    if not isinstance(val, str) or not foreign_phones(val, ALLOWED_NATIONALS):
                        continue
                    new_val = rewrite_content(val, studios=STUDIOS)
                    if new_val is not val and new_val != val:
                        # CharField has max_length; rewrite_content can expand text
                        # (e.g. one number → "Opletalova … / Soukenická …").
                        # Fall back to scrub_phones (same-length replacement) when
                        # the rewritten value would overflow the column.
                        max_len = getattr(field, 'max_length', None)
                        if max_len is not None and len(new_val) > max_len:
                            new_val = scrub_phones(
                                val,
                                allowed=ALLOWED_NATIONALS,
                                fallback=FIRST_NATIONAL,
                            )
                        setattr(obj, name, new_val)
                        changed.append(name)
                        total += 1
                if changed:
                    obj.save(update_fields=changed)

    # Explicitly fix SiteSettings phone columns (set to canonical values).
    try:
        SiteSettings = apps.get_model('core', 'SiteSettings')
        site, _ = SiteSettings.objects.get_or_create(pk=1)
        site.phone_primary    = _OPLETALOVA
        site.whatsapp_number  = _OPLETALOVA_DIGITS
        site.whatsapp_url     = _OPLETALOVA_WA
        site.rotation_phone_1 = _OPLETALOVA
        site.rotation_phone_2 = _OPLETALOVA
        site.rotation_phone_3 = _OPLETALOVA
        site.location_phone_1 = _OPLETALOVA
        site.save(update_fields=[
            'phone_primary', 'whatsapp_number', 'whatsapp_url',
            'rotation_phone_1', 'rotation_phone_2', 'rotation_phone_3',
            'location_phone_1',
        ])
        total += 1
    except Exception as exc:  # noqa: BLE001
        print(f'[0010] SiteSettings fix skipped: {exc}')

    print(f'[0010] dve_cisla_studii: {total} replacement(s) applied.')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0009_fix_phones_607'),
        # Every app the sweep reads must have its tables in place first.
        ('blog', '0001_initial'),
        ('booking', '0005_rename_booking_cl_clicked_7a8b2d_idx_booking_boo_clicked_ea19a3_idx'),
        ('pages', '0003_multi_currency_and_shifts'),
        ('services', '0005_deactivate_old_services_add_new'),
        ('team', '0004_alter_masseuse_options_masseuse_age_masseuse_bust_and_more'),
        ('reservations', '0002_admin_verbose_names'),
    ]

    operations = [
        # Update field defaults to Opletalova
        migrations.AlterField(
            model_name='sitesettings',
            name='phone_primary',
            field=models.CharField(
                default=_OPLETALOVA, max_length=30,
                verbose_name='Основний телефон',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='whatsapp_number',
            field=models.CharField(
                default=_OPLETALOVA_DIGITS,
                help_text='e.g. 420797669633 — used in wa.me/ links (ignored at runtime)',
                max_length=20,
                verbose_name='WhatsApp (без + і пробілів)',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='whatsapp_url',
            field=models.URLField(
                blank=True, default=_OPLETALOVA_WA,
                verbose_name='WhatsApp URL',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='rotation_phone_1',
            field=models.CharField(
                default=_OPLETALOVA, max_length=30,
                verbose_name='Ротаційний телефон 1',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='rotation_phone_2',
            field=models.CharField(
                default=_OPLETALOVA, max_length=30,
                verbose_name='Ротаційний телефон 2',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='rotation_phone_3',
            field=models.CharField(
                default=_OPLETALOVA, max_length=30,
                verbose_name='Ротаційний телефон 3',
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='location_phone_1',
            field=models.CharField(
                default=_OPLETALOVA, max_length=30,
                verbose_name='Телефон (студія 1)',
            ),
        ),
        migrations.RunPython(fix_phones, migrations.RunPython.noop),
    ]
