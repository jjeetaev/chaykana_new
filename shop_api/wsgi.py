import os
from django.core.wsgi import get_wsgi_application

try:
    import dotenv
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if hasattr(dotenv, 'load_dotenv'):
        dotenv.load_dotenv(env_path)
    elif hasattr(dotenv, 'read_dotenv'):
        dotenv.read_dotenv(env_path)
except ImportError:
    pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shop_api.settings')

application = get_wsgi_application()
