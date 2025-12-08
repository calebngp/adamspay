from flask import Blueprint, request, jsonify
import http.client
import json
import datetime
import os
from utils.config import get_api_config
from utils.csv_db import (
    leer_ventas, obtener_venta_por_id_pedido, obtener_venta_por_id_deuda,
    actualizar_estado_venta, eliminar_venta, agregar_venta
)

store_ventas_bp = Blueprint('store_ventas', __name__)

@store_ventas_bp.route('/api/store/ventas', methods=['GET'])
def listar_ventas():
    """Lista todas las ventas"""
    try:
        ventas = leer_ventas()
        return jsonify({
            'success': True,
            'ventas': ventas,
            'total': len(ventas)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_ventas_bp.route('/api/store/ventas/<id_pedido>', methods=['GET'])
def obtener_venta(id_pedido):
    """Obtiene una venta por ID de pedido"""
    try:
        venta = obtener_venta_por_id_pedido(id_pedido)
        if venta:
            return jsonify({
                'success': True,
                'venta': venta
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Venta no encontrada'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_ventas_bp.route('/api/store/ventas/<id_pedido>/estado', methods=['GET'])
def ver_estado_deuda(id_pedido):
    """Verifica el estado de la deuda en AdamsPay basado en el ID de pedido"""
    try:
        venta = obtener_venta_por_id_pedido(id_pedido)
        if not venta:
            return jsonify({
                'success': False,
                'message': 'Venta no encontrada'
            }), 404
        
        id_deuda = venta['id_deuda']
        
        # Usar la lógica del blueprint leer para obtener el estado
        config = get_api_config()
        path = f"{config['api_path']}/{id_deuda}"
        headers = {"apikey": config['api_key']}
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("GET", path, "", headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "debt" in response:
            debt = response["debt"]
            pay_status = debt.get("payStatus", {}).get("status", "")
            obj_status = debt.get("objStatus", {}).get("status", "")
            is_paid = pay_status == "paid"
            
            # Determinar el estado a actualizar en el CSV basado en payStatus y objStatus
            # (misma lógica que en el webhook para mantener consistencia)
            estado_csv = None
            if pay_status == 'paid':
                estado_csv = 'paid'
            elif pay_status == 'reversed':
                estado_csv = 'reversed'
            elif pay_status == 'refunded':
                estado_csv = 'refunded'
            elif pay_status == 'pending':
                # Si el pago está pendiente, verificar el estado del objeto
                if obj_status == 'canceled':
                    estado_csv = 'cancelled'
                elif obj_status == 'expired':
                    estado_csv = 'expired'
                elif obj_status == 'error':
                    estado_csv = 'error'
                else:
                    estado_csv = 'pending'
            else:
                # Para cualquier otro estado, usar el objStatus como respaldo
                if obj_status == 'canceled':
                    estado_csv = 'cancelled'
                elif obj_status == 'expired':
                    estado_csv = 'expired'
                elif obj_status == 'error':
                    estado_csv = 'error'
                else:
                    estado_csv = pay_status if pay_status else 'pending'
            
            # Actualizar estado en CSV si cambió (siempre sincronizar con el estado real)
            estado_anterior = venta['estado_pago']
            if estado_csv and estado_csv != estado_anterior:
                actualizar_estado_venta(id_pedido, estado_csv)
            
            return jsonify({
                "success": True,
                "message": "Estado de deuda obtenido",
                "data": {
                    "id_pedido": id_pedido,
                    "id_deuda": id_deuda,
                    "pay_status": pay_status,
                    "obj_status": obj_status,
                    "is_paid": is_paid,
                    "pay_url": debt.get("payUrl", ""),
                    "venta": venta
                }
            })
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

@store_ventas_bp.route('/api/store/ventas/crear-manual', methods=['POST'])
def crear_deuda_manual():
    """Crea una deuda manualmente y la registra como venta"""
    try:
        data = request.json
        
        # Datos requeridos
        concepto = data.get('concepto')
        monto = data.get('monto')
        productos = data.get('productos', [])
        
        if not concepto or not monto:
            return jsonify({
                'success': False,
                'message': 'Concepto y monto son requeridos'
            }), 400
        
        # Generar IDs
        import uuid
        id_deuda = data.get('id_deuda', f"manual_{uuid.uuid4().hex[:12]}")
        id_pedido = data.get('id_pedido', id_deuda)
        
        # Configurar deuda para AdamsPay
        config = get_api_config()
        moneda = data.get('moneda', 'PYG')
        dias_validez = int(data.get('dias_validez', 2))
        si_existe = data.get('si_existe', os.getenv('DEFAULT_IF_EXISTS', 'update'))
        
        # Hora DEBE ser en UTC!
        inicio_validez = datetime.datetime.utcnow().replace()
        fin_validez = inicio_validez + datetime.timedelta(days=dias_validez)
        
        # Crear modelo de la deuda
        deuda = {
            "docId": id_deuda,
            "amount": {"currency": moneda, "value": str(int(float(monto)))},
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
        
        # Crear webhook URL si está configurado
        webhook_url = os.getenv('WEBHOOK_URL')
        if webhook_url:
            headers["x-webhook"] = webhook_url
        
        conn = http.client.HTTPSConnection(config['host'])
        conn.request("POST", config['api_path'], payload, headers)
        
        response_data = conn.getresponse().read().decode("utf-8")
        response = json.JSONDecoder().decode(response_data)
        
        if "debt" in response:
            debt = response["debt"]
            pay_url = debt.get("payUrl", "")
            
            # Guardar venta en CSV
            fecha_creacion = inicio_validez.isoformat()
            fecha_vencimiento = fin_validez.isoformat()
            
            venta = agregar_venta(
                id_pedido=id_pedido,
                id_deuda=id_deuda,
                total=float(monto),
                productos=productos,
                pay_url=pay_url,
                concepto=concepto,
                fecha_creacion=fecha_creacion,
                fecha_vencimiento=fecha_vencimiento
            )
            
            return jsonify({
                "success": True,
                "message": "Deuda creada manualmente exitosamente",
                "data": {
                    "venta": venta,
                    "debt": debt
                }
            })
        else:
            return jsonify({
                "success": False,
                "message": "Error al crear deuda en AdamsPay",
                "error": response.get("meta", response)
            }), 400
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

@store_ventas_bp.route('/api/store/ventas/<id_pedido>/eliminar-deuda', methods=['POST'])
def eliminar_deuda_venta(id_pedido):
    """Elimina la deuda en AdamsPay y opcionalmente la venta del CSV"""
    try:
        venta = obtener_venta_por_id_pedido(id_pedido)
        if not venta:
            return jsonify({
                'success': False,
                'message': 'Venta no encontrada'
            }), 404
        
        id_deuda = venta['id_deuda']
        eliminar_venta_csv = request.json.get('eliminar_venta', False)
        notificar_webhook = request.json.get('notificar_webhook', 'true')
        
        # Eliminar deuda en AdamsPay
        config = get_api_config()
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
            # Opcionalmente eliminar la venta del CSV
            if eliminar_venta_csv:
                eliminar_venta(id_pedido)
                mensaje = "Deuda eliminada y venta borrada del registro"
            else:
                # Solo actualizar estado
                actualizar_estado_venta(id_pedido, 'cancelled')
                mensaje = "Deuda eliminada en AdamsPay"
            
            return jsonify({
                "success": True,
                "message": mensaje,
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

