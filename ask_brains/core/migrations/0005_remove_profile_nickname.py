from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_create_missing_profiles'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='profile',
            name='nickname',
        ),
    ]
