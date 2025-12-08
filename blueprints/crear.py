from flask import Blueprint, request, jsonify
import http.client
import json
import datetime
import os
from utils.config import get_api_config
from utils.debt_store import debt_store

crear_bp = Blueprint('crear', __name__)

@crear_bp.route('/api/crear', methods=['POST'])
def crear_deuda():
    """Crea una nueva deuda"""
    try:
        config = get_api_config()
        data = request.json
        
        id_deuda = data.get('id_deuda', os.getenv('DEFAULT_DEBT_ID'))
        monto = data.get('monto', '50000')
        moneda = data.get('moneda', 'PYG')
        concepto = data.get('concepto', 'Aporte camiseta del equipo')
        dias_validez = int(data.get('dias_validez', 2))
        si_existe = data.get('si_existe', os.getenv('DEFAULT_IF_EXISTS', 'update'))
        
        # Hora DEBE ser en UTC!
        inicio_validez = datetime.datetime.utcnow().replace()
        fin_validez = inicio_validez + datetime.timedelta(days=dias_validez)
        
        # Crear modelo de la deuda
        deuda = {
            "docId": id_deuda,
            "amount": {"currency": moneda, "value": str(monto)},
            "label": concepto,
            "validPeriod": {
                "start": inicio_validez.strftime("%Y-%m-%dT%H:%M:%S"),
                "end": fin_validez.strftime("%Y-%m-%dT%H:%M:%S")
            }
        }
        
        # El post debe llevar la deuda en la propiedad "debt"
        post = {"debt": deuda}
        
        # Crear JSON
        payload = json.JSONEncoder().encode(post).encode("utf-8")
        
        headers = {
            "apikey": config['api_key'],
            "Content-Type": "application/json",
            "x-if-exists": si_existe
        }
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("POST", config['api_path'], payload, headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "debt" in response:
            # Guardar la deuda en el almacenamiento
            debt_store.update_debt(response["debt"])
            return jsonify({
                "success": True,
                "message": "Deuda creada exitosamente",
                "data": response["debt"]
            })
        else:
            return jsonify({
                "success": False,
                "message": "Error al crear deuda",
                "error": response.get("meta", response)
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

