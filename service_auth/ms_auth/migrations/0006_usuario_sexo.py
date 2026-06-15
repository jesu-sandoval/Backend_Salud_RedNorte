#generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('ms_auth', '0005_alter_usuario_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='usuario',
            name='sexo',
            field=models.CharField(blank=True, max_length=20, null=True),
        ),
    ]
