from flask import Blueprint, render_template

store_views_bp = Blueprint('store_views', __name__)

@store_views_bp.route('/tienda')
@store_views_bp.route('/tienda/')
def tienda():
    """Página principal de la tienda"""
    return render_template('store/index.html')

@store_views_bp.route('/tienda/admin')
def admin():
    """Página de administración de productos"""
    return render_template('store/admin.html')

@store_views_bp.route('/tienda/carrito')
def carrito():
    """Página del carrito de compras"""
    return render_template('store/carrito.html')

@store_views_bp.route('/tienda/ventas')
def ventas():
    """Página de administración de ventas"""
    return render_template('store/ventas.html')

@store_views_bp.route('/tienda/dashboard')
def dashboard():
    """Dashboard unificado de administración (productos y ventas)"""
    return render_template('store/dashboard.html')

