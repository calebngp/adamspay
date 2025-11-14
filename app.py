from flask import Flask
from blueprints.crear import crear_bp
from blueprints.leer import leer_bp
from blueprints.eliminar import eliminar_bp
from blueprints.self import self_bp
from blueprints.views import views_bp
from blueprints.webhook import webhook_bp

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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)
