from flask import Flask
from blueprints.crear import crear_bp
from blueprints.leer import leer_bp
from blueprints.eliminar import eliminar_bp
from blueprints.self import self_bp
from blueprints.views import views_bp
from blueprints.webhook import webhook_bp
from blueprints.dashboard import dashboard_bp
from utils.ngrok_setup import start_ngrok, stop_ngrok
import atexit

app = Flask(__name__)

# Configurar logging
import logging
logging.basicConfig(level=logging.INFO)

# Registrar blueprints
app.register_blueprint(crear_bp)
app.register_blueprint(leer_bp)
app.register_blueprint(eliminar_bp)
app.register_blueprint(self_bp)
app.register_blueprint(views_bp)
app.register_blueprint(webhook_bp)
app.register_blueprint(dashboard_bp)

if __name__ == '__main__':
    PORT = 3000
    
    # Iniciar ngrok automáticamente (solo en el proceso hijo del reloader)
    ngrok_tunnel = start_ngrok(PORT)
    
    # Registrar función para cerrar ngrok al salir (solo si se creó un túnel)
    if ngrok_tunnel is not None:
        atexit.register(stop_ngrok)
    
    app.run(debug=True, host='0.0.0.0', port=PORT)
