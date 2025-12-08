import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

def get_api_config():
    """Obtiene la configuración de la API desde variables de entorno"""
    return {
        'api_key': os.getenv('API_KEY'),
        'host': os.getenv('API_HOST'),
        'api_path': os.getenv('API_PATH'),
        'webhook_secret': os.getenv('WEBHOOK_SECRET')  # Secreto para validar webhooks
    }



