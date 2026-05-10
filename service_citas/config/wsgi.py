import os
from django.core.wsgi import get_wsgi_application

#configura los settings para el servidor wsgi (citas usa config)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
