from flask import Blueprint, request, jsonify
import http.client
import json
from utils.config import get_api_config

self_bp = Blueprint('self', __name__)

@self_bp.route('/api/self', methods=['GET'])
def obtener_info_api():
    """
    Obtiene la información sobre el apikey utilizado que incluye 
    los datos del comercio y la aplicación relacionada.
    """
    try:
        config = get_api_config()
        path = "/api/v1/self"
        headers = {"apikey": config['api_key']}
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("GET", path, "", headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "app" in response:
            return jsonify({
                "success": True,
                "message": "Información de la aplicación obtenida exitosamente",
                "data": response["app"]
            })
        else:
            return jsonify({
                "success": False,
                "message": "Error al obtener información",
                "error": response.get("meta", response)
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500



