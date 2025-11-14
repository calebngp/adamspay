from flask import Blueprint, request, jsonify, session
import http.client
import json
import datetime
import os
import uuid
from utils.config import get_api_config
from utils.csv_db import obtener_producto_por_id, agregar_venta

store_checkout_bp = Blueprint('store_checkout', __name__)

def init_carrito():
    """Inicializa el carrito en la sesión si no existe"""
    if 'carrito' not in session:
        session['carrito'] = []

@store_checkout_bp.route('/api/store/checkout', methods=['POST'])
def crear_pedido():
    """Crea un pedido y genera la deuda en AdamsPay"""
    try:
        init_carrito()
        carrito = session.get('carrito', [])
        
        if not carrito or len(carrito) == 0:
            return jsonify({
                'success': False,
                'message': 'El carrito está vacío'
            }), 400
        
        # Calcular total y crear descripción del pedido
        productos_pedido = []
        total = 0.0
        
        for item in carrito:
            producto = obtener_producto_por_id(item['producto_id'])
            if producto:
                cantidad = item['cantidad']
                # Extraer precio numérico
                precio_str = producto['precio'].replace('Gs ', '').replace('USD ', '').strip()
                try:
                    precio_num = float(precio_str)
                    subtotal = precio_num * cantidad
                    total += subtotal
                    
                    productos_pedido.append({
                        'nombre': producto['nombre'],
                        'cantidad': cantidad,
                        'precio': precio_num,
                        'subtotal': subtotal
                    })
                except ValueError:
                    pass
        
        if total <= 0:
            return jsonify({
                'success': False,
                'message': 'Total inválido'
            }), 400
        
        # Crear descripción del pedido
        descripcion_items = ', '.join([f"{p['cantidad']}x {p['nombre']}" for p in productos_pedido])
        concepto = f"Pedido tienda: {descripcion_items}"
        
        # Generar ID único para la deuda
        id_deuda = f"pedido_{uuid.uuid4().hex[:12]}"
        
        # Configurar deuda para AdamsPay
        config = get_api_config()
        monto = str(int(total))  # Convertir a entero y luego string
        moneda = 'PYG'  # Guaraníes paraguayos
        dias_validez = int(os.getenv('DEFAULT_DAYS_VALIDITY', 2))
        si_existe = os.getenv('DEFAULT_IF_EXISTS', 'update')
        
        # Hora DEBE ser en UTC!
        inicio_validez = datetime.datetime.utcnow().replace()
        fin_validez = inicio_validez + datetime.timedelta(days=dias_validez)
        
        # Crear modelo de la deuda
        deuda = {
            "docId": id_deuda,
            "amount": {"currency": moneda, "value": monto},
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
            
            agregar_venta(
                id_pedido=id_deuda,
                id_deuda=id_deuda,
                total=total,
                productos=productos_pedido,
                pay_url=pay_url,
                concepto=concepto,
                fecha_creacion=fecha_creacion,
                fecha_vencimiento=fecha_vencimiento
            )
            
            # Guardar información del pedido en la sesión
            if 'pedidos' not in session:
                session['pedidos'] = []
            
            session['pedidos'].append({
                'id_deuda': id_deuda,
                'total': total,
                'productos': productos_pedido,
                'pay_url': pay_url,
                'fecha': datetime.datetime.now().isoformat()
            })
            session.modified = True
            
            # Limpiar el carrito después de crear el pedido
            session['carrito'] = []
            session.modified = True
            
            return jsonify({
                "success": True,
                "message": "Pedido creado exitosamente",
                "data": {
                    "id_deuda": id_deuda,
                    "pay_url": pay_url,
                    "total": total,
                    "concepto": concepto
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

@store_checkout_bp.route('/api/store/pedidos', methods=['GET'])
def listar_pedidos():
    """Lista los pedidos del usuario"""
    try:
        pedidos = session.get('pedidos', [])
        return jsonify({
            'success': True,
            'pedidos': pedidos
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

