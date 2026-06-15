#generado manualmente

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('ms_auth', '0006_usuario_sexo'),
    ]

    operations = [
        migrations.AddField(
            model_name='usuario',
            name='foto',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='usuario',
            name='firma',
            field=models.TextField(blank=True, null=True),
        ),
    ]
