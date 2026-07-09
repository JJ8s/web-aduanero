import os
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv('API_BASE_URL', 'http://127.0.0.1:8090').rstrip('/')
REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '20'))
APP_PORT = int(os.getenv('APP_PORT', os.getenv('PORT', '8070')))
APP_HOST = os.getenv('APP_HOST', '0.0.0.0')
NICEGUI_RELOAD = os.getenv('NICEGUI_RELOAD', 'true').strip().lower() == 'true'
