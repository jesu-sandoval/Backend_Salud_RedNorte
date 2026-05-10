import os
from django.core.asgi import get_asgi_application

#configura los settings para el servidor asgi (citas usa config)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()
