from flask import Blueprint, request, jsonify, session
from utils.csv_db import obtener_producto_por_id, leer_productos

store_carrito_bp = Blueprint('store_carrito', __name__)

def init_carrito():
    """Inicializa el carrito en la sesión si no existe"""
    if 'carrito' not in session:
        session['carrito'] = []

@store_carrito_bp.route('/api/store/carrito', methods=['GET'])
def obtener_carrito():
    """Obtiene el contenido del carrito"""
    try:
        init_carrito()
        carrito = session.get('carrito', [])
        
        # Enriquecer con información de productos
        productos_completos = []
        total = 0.0
        
        for item in carrito:
            producto = obtener_producto_por_id(item['producto_id'])
            if producto:
                cantidad = item['cantidad']
                # Extraer precio numérico (ej: "Gs 66500" -> 66500 o "USD 9.50" -> 9.50)
                precio_str = producto['precio'].replace('Gs ', '').replace('USD ', '').strip()
                try:
                    precio_num = float(precio_str)
                    subtotal = precio_num * cantidad
                    total += subtotal
                    
                    productos_completos.append({
                        'producto_id': producto['id'],
                        'nombre': producto['nombre'],
                        'precio': producto['precio'],
                        'precio_num': precio_num,
                        'cantidad': cantidad,
                        'subtotal': round(subtotal, 2),
                        'imagen': producto['imagen']
                    })
                except ValueError:
                    pass
        
        return jsonify({
            'success': True,
            'carrito': productos_completos,
            'total': round(total, 2),
            'total_items': sum(item['cantidad'] for item in carrito)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_carrito_bp.route('/api/store/carrito', methods=['POST'])
def agregar_al_carrito():
    """Agrega un producto al carrito"""
    try:
        init_carrito()
        data = request.json
        producto_id = data.get('producto_id')
        cantidad = int(data.get('cantidad', 1))
        
        if not producto_id:
            return jsonify({
                'success': False,
                'message': 'producto_id es requerido'
            }), 400
        
        # Verificar que el producto existe
        producto = obtener_producto_por_id(producto_id)
        if not producto:
            return jsonify({
                'success': False,
                'message': 'Producto no encontrado'
            }), 404
        
        carrito = session.get('carrito', [])
        
        # Buscar si el producto ya está en el carrito
        encontrado = False
        for item in carrito:
            if item['producto_id'] == producto_id:
                item['cantidad'] += cantidad
                encontrado = True
                break
        
        if not encontrado:
            carrito.append({
                'producto_id': producto_id,
                'cantidad': cantidad
            })
        
        session['carrito'] = carrito
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': 'Producto agregado al carrito',
            'carrito': carrito
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_carrito_bp.route('/api/store/carrito/<int:producto_id>', methods=['DELETE'])
def eliminar_del_carrito(producto_id):
    """Elimina un producto del carrito"""
    try:
        init_carrito()
        carrito = session.get('carrito', [])
        
        carrito = [item for item in carrito if item['producto_id'] != producto_id]
        session['carrito'] = carrito
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': 'Producto eliminado del carrito',
            'carrito': carrito
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_carrito_bp.route('/api/store/carrito/<int:producto_id>', methods=['PUT'])
def actualizar_cantidad(producto_id):
    """Actualiza la cantidad de un producto en el carrito"""
    try:
        init_carrito()
        data = request.json
        cantidad = int(data.get('cantidad', 1))
        
        if cantidad <= 0:
            return jsonify({
                'success': False,
                'message': 'La cantidad debe ser mayor a 0'
            }), 400
        
        carrito = session.get('carrito', [])
        
        for item in carrito:
            if item['producto_id'] == producto_id:
                item['cantidad'] = cantidad
                session['carrito'] = carrito
                session.modified = True
                return jsonify({
                    'success': True,
                    'message': 'Cantidad actualizada',
                    'carrito': carrito
                })
        
        return jsonify({
            'success': False,
            'message': 'Producto no encontrado en el carrito'
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_carrito_bp.route('/api/store/carrito/limpiar', methods=['POST'])
def limpiar_carrito():
    """Limpia todo el carrito"""
    try:
        session['carrito'] = []
        session.modified = True
        return jsonify({
            'success': True,
            'message': 'Carrito limpiado'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

