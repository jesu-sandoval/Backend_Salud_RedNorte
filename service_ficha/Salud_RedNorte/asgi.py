import os
from django.core.asgi import get_asgi_application

#configura los settings para el servidor asgi
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Salud_RedNorte.settings')

application = get_asgi_application()
