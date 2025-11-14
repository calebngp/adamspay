from flask import Blueprint, request, jsonify
import http.client
import json
import os
from utils.config import get_api_config

eliminar_bp = Blueprint('eliminar', __name__)

@eliminar_bp.route('/api/eliminar', methods=['POST'])
def eliminar_deuda():
    """Elimina una deuda existente"""
    try:
        config = get_api_config()
        data = request.json
        id_deuda = data.get('id_deuda', os.getenv('DEFAULT_DEBT_ID'))
        notificar_webhook = data.get('notificar_webhook', os.getenv('DEFAULT_NOTIFY_WEBHOOK', 'true'))
        
        path = f"{config['api_path']}/{id_deuda}"
        headers = {
            "apikey": config['api_key'],
            "x-should-notify": notificar_webhook
        }
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("DELETE", path, "", headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "debt" in response:
            return jsonify({
                "success": True,
                "message": "Deuda borrada exitosamente",
                "data": response["debt"]
            })
        else:
            return jsonify({
                "success": False,
                "message": "Error al eliminar deuda",
                "error": response.get("meta", response)
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500



