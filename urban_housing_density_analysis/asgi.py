import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'urban_housing_density_analysis.settings')
application = get_asgi_application()
