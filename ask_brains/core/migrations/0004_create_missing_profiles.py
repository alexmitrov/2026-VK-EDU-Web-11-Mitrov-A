from django.conf import settings
from django.db import migrations


def create_missing_profiles(apps, schema_editor):
    Profile = apps.get_model('core', 'Profile')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    existing_user_ids = Profile.objects.values_list('user_id', flat=True)
    profiles = [
        Profile(user_id=user_id)
        for user_id in User.objects.exclude(pk__in=existing_user_ids).values_list('pk', flat=True)
    ]
    Profile.objects.bulk_create(profiles, ignore_conflicts=True)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_alter_profile_fields'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(create_missing_profiles, migrations.RunPython.noop),
    ]
