from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = (('site_checker_app', '0002_align_checksite_fields_django52'),)

    operations = (
        # Keep all existing services active; new services are inactive by default.
        migrations.AddField(
            model_name='checksite',
            name='active',
            field=models.BooleanField(default=True, help_text='Enable scheduled checks and public status display.'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='checksite',
            name='active',
            field=models.BooleanField(default=False, help_text='Enable scheduled checks and public status display.'),
        ),
    )
