from flask import Blueprint, request, jsonify
from utils.csv_db import leer_productos, obtener_producto_por_id, agregar_producto, eliminar_producto, actualizar_producto

store_productos_bp = Blueprint('store_productos', __name__)

@store_productos_bp.route('/api/store/productos', methods=['GET'])
def listar_productos():
    """Lista todos los productos disponibles"""
    try:
        productos = leer_productos()
        return jsonify({
            'success': True,
            'productos': productos,
            'total': len(productos)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_productos_bp.route('/api/store/productos/<int:producto_id>', methods=['GET'])
def obtener_producto(producto_id):
    """Obtiene un producto específico por ID"""
    try:
        producto = obtener_producto_por_id(producto_id)
        if producto:
            return jsonify({
                'success': True,
                'producto': producto
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Producto no encontrado'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_productos_bp.route('/api/store/productos', methods=['POST'])
def crear_producto():
    """Crea un nuevo producto"""
    try:
        data = request.json
        nombre = data.get('nombre')
        precio = data.get('precio')
        descripcion = data.get('descripcion', '')
        imagen = data.get('imagen', 'https://via.placeholder.com/300x200.png?text=Producto')
        
        if not nombre or not precio:
            return jsonify({
                'success': False,
                'message': 'Nombre y precio son requeridos'
            }), 400
        
        producto = agregar_producto(nombre, precio, descripcion, imagen)
        return jsonify({
            'success': True,
            'message': 'Producto creado exitosamente',
            'producto': producto
        }), 201
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_productos_bp.route('/api/store/productos/<int:producto_id>', methods=['PUT'])
def actualizar_producto_endpoint(producto_id):
    """Actualiza un producto existente"""
    try:
        data = request.json
        nombre = data.get('nombre')
        precio = data.get('precio')
        descripcion = data.get('descripcion', '')
        imagen = data.get('imagen', 'https://via.placeholder.com/300x200.png?text=Producto')
        
        if not nombre or not precio:
            return jsonify({
                'success': False,
                'message': 'Nombre y precio son requeridos'
            }), 400
        
        producto = actualizar_producto(producto_id, nombre, precio, descripcion, imagen)
        if producto:
            return jsonify({
                'success': True,
                'message': 'Producto actualizado exitosamente',
                'producto': producto
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Producto no encontrado'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@store_productos_bp.route('/api/store/productos/<int:producto_id>', methods=['DELETE'])
def eliminar_producto_endpoint(producto_id):
    """Elimina un producto"""
    try:
        if eliminar_producto(producto_id):
            return jsonify({
                'success': True,
                'message': 'Producto eliminado exitosamente'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Producto no encontrado'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500



