import os
from django.core.wsgi import get_wsgi_application

#configura los settings para el servidor wsgi
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Salud_RedNorte.settings')

application = get_wsgi_application()
