from flask import Flask, redirect, url_for
from blueprints.store_productos import store_productos_bp
from blueprints.store_carrito import store_carrito_bp
from blueprints.store_views import store_views_bp
from blueprints.store_checkout import store_checkout_bp
from blueprints.store_ventas import store_ventas_bp
from blueprints.webhook import webhook_bp
from utils.ngrok_setup import start_ngrok, stop_ngrok
import atexit
import os

app = Flask(__name__)

# Configurar secret key para sesiones
app.secret_key = os.getenv('SECRET_KEY', 'tu-secret-key-cambiar-en-produccion')

# Configurar logging
import logging
logging.basicConfig(level=logging.INFO)

# Ruta raíz que redirige a la tienda
@app.route('/')
def index():
    """Redirige a la página principal de la tienda"""
    return redirect('/tienda')

# Registrar blueprints
app.register_blueprint(store_productos_bp)
app.register_blueprint(store_carrito_bp)
app.register_blueprint(store_views_bp)
app.register_blueprint(store_checkout_bp)
app.register_blueprint(store_ventas_bp)
app.register_blueprint(webhook_bp)

if __name__ == '__main__':
    PORT = 3001
    
    # No iniciar ngrok en Vercel (solo en desarrollo local)
    if not os.environ.get('VERCEL'):
        # Iniciar ngrok automáticamente (solo en el proceso hijo del reloader)
        ngrok_tunnel = start_ngrok(PORT)
        
        # Registrar función para cerrar ngrok al salir (solo si se creó un túnel)
        if ngrok_tunnel is not None:
            atexit.register(stop_ngrok)
    
    app.run(debug=True, host='0.0.0.0', port=PORT)

