from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('ms_citas', '0007_alter_bloqueatencion_fecha_alter_cita_fecha_cita_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='Contacto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=100)),
                ('email', models.EmailField(max_length=254)),
                ('telefono', models.CharField(blank=True, max_length=20, null=True)),
                ('asunto', models.CharField(blank=True, max_length=255, null=True)),
                ('mensaje', models.TextField()),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('estado', models.CharField(default='pendiente', max_length=20)),
                ('respuesta', models.TextField(blank=True, null=True)),
            ],
        ),
    ]
