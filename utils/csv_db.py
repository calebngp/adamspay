import csv
import os
import json
from typing import List, Dict, Optional

# En Vercel, usar /tmp porque el sistema de archivos es de solo lectura
# Nota: Los datos en /tmp se perderán entre invocaciones en Vercel
IS_VERCEL = os.environ.get('VERCEL') == '1'

if IS_VERCEL:
    DATA_DIR = '/tmp/data'
    CSV_FILE = os.path.join(DATA_DIR, 'productos.csv')
    VENTAS_FILE = os.path.join(DATA_DIR, 'ventas.csv')
else:
    CSV_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'productos.csv')
    VENTAS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'ventas.csv')

def ensure_data_dir():
    """Asegura que el directorio data existe"""
    data_dir = os.path.dirname(CSV_FILE)
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)

def leer_productos() -> List[Dict]:
    """Lee todos los productos del CSV"""
    ensure_data_dir()
    productos = []
    
    if not os.path.exists(CSV_FILE):
        return productos
    
    try:
        with open(CSV_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                productos.append({
                    'id': len(productos) + 1,
                    'nombre': row['Nombre'],
                    'precio': row['Precio'],
                    'descripcion': row['Descripción'],
                    'imagen': row['LinkImagen']
                })
    except Exception as e:
        print(f"Error leyendo CSV: {e}")
    
    return productos

def obtener_producto_por_id(producto_id: int) -> Optional[Dict]:
    """Obtiene un producto por su ID"""
    productos = leer_productos()
    try:
        idx = int(producto_id) - 1
        if 0 <= idx < len(productos):
            return productos[idx]
    except (ValueError, IndexError):
        pass
    return None

def agregar_producto(nombre: str, precio: str, descripcion: str, imagen: str) -> Dict:
    """Agrega un nuevo producto al CSV"""
    ensure_data_dir()
    
    # Leer productos existentes
    productos = leer_productos()
    
    # Agregar nuevo producto
    nuevo_producto = {
        'id': len(productos) + 1,
        'nombre': nombre,
        'precio': precio,
        'descripcion': descripcion,
        'imagen': imagen
    }
    
    # Escribir todos los productos al CSV
    with open(CSV_FILE, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['Nombre', 'Precio', 'Descripción', 'LinkImagen']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        # Escribir productos existentes
        for p in productos:
            writer.writerow({
                'Nombre': p['nombre'],
                'Precio': p['precio'],
                'Descripción': p['descripcion'],
                'LinkImagen': p['imagen']
            })
        
        # Escribir nuevo producto
        writer.writerow({
            'Nombre': nombre,
            'Precio': precio,
            'Descripción': descripcion,
            'LinkImagen': imagen
        })
    
    return nuevo_producto

def eliminar_producto(producto_id: int) -> bool:
    """Elimina un producto del CSV"""
    productos = leer_productos()
    
    try:
        idx = int(producto_id) - 1
        if 0 <= idx < len(productos):
            productos.pop(idx)
            
            # Reescribir CSV sin el producto eliminado
            with open(CSV_FILE, 'w', encoding='utf-8', newline='') as f:
                fieldnames = ['Nombre', 'Precio', 'Descripción', 'LinkImagen']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for p in productos:
                    writer.writerow({
                        'Nombre': p['nombre'],
                        'Precio': p['precio'],
                        'Descripción': p['descripcion'],
                        'LinkImagen': p['imagen']
                    })
            
            return True
    except (ValueError, IndexError):
        pass
    
    return False

def actualizar_producto(producto_id: int, nombre: str, precio: str, descripcion: str, imagen: str) -> Optional[Dict]:
    """Actualiza un producto existente"""
    productos = leer_productos()
    
    try:
        idx = int(producto_id) - 1
        if 0 <= idx < len(productos):
            productos[idx] = {
                'id': idx + 1,
                'nombre': nombre,
                'precio': precio,
                'descripcion': descripcion,
                'imagen': imagen
            }
            
            # Reescribir CSV
            with open(CSV_FILE, 'w', encoding='utf-8', newline='') as f:
                fieldnames = ['Nombre', 'Precio', 'Descripción', 'LinkImagen']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for p in productos:
                    writer.writerow({
                        'Nombre': p['nombre'],
                        'Precio': p['precio'],
                        'Descripción': p['descripcion'],
                        'LinkImagen': p['imagen']
                    })
            
            return productos[idx]
    except (ValueError, IndexError):
        pass
    
    return None

# ========== FUNCIONES PARA VENTAS ==========

def leer_ventas() -> List[Dict]:
    """Lee todas las ventas del CSV"""
    ensure_data_dir()
    ventas = []
    
    if not os.path.exists(VENTAS_FILE):
        return ventas
    
    try:
        with open(VENTAS_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    productos = json.loads(row.get('Productos', '[]'))
                except:
                    productos = []
                
                ventas.append({
                    'id_pedido': row.get('ID_Pedido', ''),
                    'id_deuda': row.get('ID_Deuda', ''),
                    'fecha': row.get('Fecha', ''),
                    'total': float(row.get('Total', 0)),
                    'productos': productos,
                    'estado_pago': row.get('Estado_Pago', 'pending'),
                    'pay_url': row.get('Pay_URL', ''),
                    'concepto': row.get('Concepto', ''),
                    'fecha_creacion': row.get('Fecha_Creacion', ''),
                    'fecha_vencimiento': row.get('Fecha_Vencimiento', '')
                })
    except Exception as e:
        print(f"Error leyendo ventas CSV: {e}")
    
    # Ordenar por fecha de creación (más recientes primero)
    # Si no hay fecha_creacion, usar fecha como respaldo
    ventas.sort(key=lambda x: (
        x.get('fecha_creacion', '') or x.get('fecha', '')
    ), reverse=True)
    
    return ventas

def obtener_venta_por_id_pedido(id_pedido: str) -> Optional[Dict]:
    """Obtiene una venta por su ID de pedido"""
    ventas = leer_ventas()
    for venta in ventas:
        if venta['id_pedido'] == id_pedido:
            return venta
    return None

def obtener_venta_por_id_deuda(id_deuda: str) -> Optional[Dict]:
    """Obtiene una venta por su ID de deuda"""
    ventas = leer_ventas()
    for venta in ventas:
        if venta['id_deuda'] == id_deuda:
            return venta
    return None

def agregar_venta(id_pedido: str, id_deuda: str, total: float, productos: List[Dict], 
                  pay_url: str, concepto: str, fecha_creacion: str = None, 
                  fecha_vencimiento: str = None) -> Dict:
    """Agrega una nueva venta al CSV"""
    ensure_data_dir()
    
    from datetime import datetime
    if fecha_creacion is None:
        fecha_creacion = datetime.now().isoformat()
    
    nueva_venta = {
        'ID_Pedido': id_pedido,
        'ID_Deuda': id_deuda,
        'Fecha': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'Total': str(total),
        'Productos': json.dumps(productos, ensure_ascii=False),
        'Estado_Pago': 'pending',
        'Pay_URL': pay_url,
        'Concepto': concepto,
        'Fecha_Creacion': fecha_creacion,
        'Fecha_Vencimiento': fecha_vencimiento or ''
    }
    
    # Verificar si el archivo existe
    file_exists = os.path.exists(VENTAS_FILE)
    
    with open(VENTAS_FILE, 'a', encoding='utf-8', newline='') as f:
        fieldnames = ['ID_Pedido', 'ID_Deuda', 'Fecha', 'Total', 'Productos', 
                      'Estado_Pago', 'Pay_URL', 'Concepto', 'Fecha_Creacion', 'Fecha_Vencimiento']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
        
        writer.writerow(nueva_venta)
    
    return {
        'id_pedido': id_pedido,
        'id_deuda': id_deuda,
        'total': total,
        'productos': productos,
        'estado_pago': 'pending',
        'pay_url': pay_url,
        'concepto': concepto,
        'fecha_creacion': fecha_creacion,
        'fecha_vencimiento': fecha_vencimiento
    }

def actualizar_estado_venta(id_pedido: str, estado_pago: str) -> bool:
    """Actualiza el estado de pago de una venta"""
    ventas = leer_ventas()
    
    encontrado = False
    for venta in ventas:
        if venta['id_pedido'] == id_pedido:
            venta['estado_pago'] = estado_pago
            encontrado = True
            break
    
    if not encontrado:
        return False
    
    # Reescribir CSV
    with open(VENTAS_FILE, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['ID_Pedido', 'ID_Deuda', 'Fecha', 'Total', 'Productos', 
                      'Estado_Pago', 'Pay_URL', 'Concepto', 'Fecha_Creacion', 'Fecha_Vencimiento']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for v in ventas:
            writer.writerow({
                'ID_Pedido': v['id_pedido'],
                'ID_Deuda': v['id_deuda'],
                'Fecha': v['fecha'],
                'Total': str(v['total']),
                'Productos': json.dumps(v['productos'], ensure_ascii=False),
                'Estado_Pago': v['estado_pago'],
                'Pay_URL': v['pay_url'],
                'Concepto': v['concepto'],
                'Fecha_Creacion': v['fecha_creacion'],
                'Fecha_Vencimiento': v['fecha_vencimiento']
            })
    
    return True

def eliminar_venta(id_pedido: str) -> bool:
    """Elimina una venta del CSV"""
    ventas = leer_ventas()
    
    ventas_actualizadas = [v for v in ventas if v['id_pedido'] != id_pedido]
    
    if len(ventas_actualizadas) == len(ventas):
        return False  # No se encontró la venta
    
    # Reescribir CSV
    with open(VENTAS_FILE, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['ID_Pedido', 'ID_Deuda', 'Fecha', 'Total', 'Productos', 
                      'Estado_Pago', 'Pay_URL', 'Concepto', 'Fecha_Creacion', 'Fecha_Vencimiento']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for v in ventas_actualizadas:
            writer.writerow({
                'ID_Pedido': v['id_pedido'],
                'ID_Deuda': v['id_deuda'],
                'Fecha': v['fecha'],
                'Total': str(v['total']),
                'Productos': json.dumps(v['productos'], ensure_ascii=False),
                'Estado_Pago': v['estado_pago'],
                'Pay_URL': v['pay_url'],
                'Concepto': v['concepto'],
                'Fecha_Creacion': v['fecha_creacion'],
                'Fecha_Vencimiento': v['fecha_vencimiento']
            })
    
    return True

