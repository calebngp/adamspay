from flask import Blueprint, request, jsonify
import http.client
import json
import datetime
import os
from utils.config import get_api_config
from utils.debt_store import debt_store

leer_bp = Blueprint('leer', __name__)

@leer_bp.route('/api/leer', methods=['POST'])
def leer_deuda():
    """Lee una deuda existente"""
    try:
        config = get_api_config()
        data = request.json
        id_deuda = data.get('id_deuda', os.getenv('DEFAULT_DEBT_ID'))
        
        path = f"{config['api_path']}/{id_deuda}"
        headers = {"apikey": config['api_key']}
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("GET", path, "", headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "debt" in response:
            debt = response["debt"]
            # Guardar la deuda en el almacenamiento
            debt_store.update_debt(debt)
            
            pay_url = debt.get("payUrl", "")
            label = debt.get("label", "")
            obj_status = debt.get("objStatus", {}).get("status", "")
            pay_status = debt.get("payStatus", {}).get("status", "")
            is_paid = pay_status == "paid"
            is_active = obj_status in ["active", "alert", "success"]
            
            result = {
                "success": True,
                "message": "Deuda encontrada",
                "data": {
                    "pay_url": pay_url,
                    "label": label,
                    "obj_status": obj_status,
                    "pay_status": pay_status,
                    "is_paid": is_paid,
                    "is_active": is_active
                }
            }
            
            if is_paid and "payStatus" in debt and "time" in debt["payStatus"]:
                date = datetime.datetime.fromisoformat(debt["payStatus"]["time"])
                result["data"]["pay_date"] = date.ctime()
            
            return jsonify(result)
        else:
            return jsonify({
                "success": False,
                "message": "Error al leer deuda",
                "error": response.get("meta", response)
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500



