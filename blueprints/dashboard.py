"""
Blueprint para el dashboard de deudas
"""
from flask import Blueprint, render_template, jsonify, request, Response
import http.client
import json as json_lib
import time
import queue
from utils.config import get_api_config
from utils.debt_store import debt_store
from utils.webhook_store import webhook_store
from utils.event_bus import event_bus

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
def dashboard():
    """Página principal del dashboard"""
    return render_template('dashboard.html')

@dashboard_bp.route('/api/dashboard/debts')
def get_all_debts():
    """
    API endpoint para obtener todas las deudas almacenadas
    """
    try:
        debts = debt_store.get_all_debts()
        return jsonify({
            "success": True,
            "data": debts,
            "count": len(debts)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

@dashboard_bp.route('/api/dashboard/debt/<doc_id>')
def get_debt(doc_id):
    """
    API endpoint para obtener una deuda específica
    Actualiza desde AdamsPay si no está en el almacenamiento o si se solicita actualizar
    """
    try:
        config = get_api_config()
        
        # Primero intentar obtener del almacenamiento
        debt = debt_store.get_debt(doc_id)
        
        # Si no existe o se solicita actualizar, consultar a AdamsPay
        update = request.args.get('update', 'false').lower() == 'true'
        if not debt or update:
            path = f"{config['api_path']}/{doc_id}"
            headers = {"apikey": config['api_key']}
            
            conn = http.client.HTTPSConnection(config['host'])
            conn.request("GET", path, "", headers)
            
            response_data = conn.getresponse().read().decode("utf-8")
            response = json_lib.JSONDecoder().decode(response_data)
            
            if "debt" in response:
                debt = response["debt"]
                # Actualizar el almacenamiento
                debt_store.update_debt(debt)
        
        if debt:
            return jsonify({
                "success": True,
                "data": debt
            })
        else:
            return jsonify({
                "success": False,
                "message": "Deuda no encontrada"
            }), 404
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

@dashboard_bp.route('/api/dashboard/webhook/status')
def get_webhook_status():
    """
    API endpoint para obtener el estado y estadísticas del webhook
    """
    try:
        stats = webhook_store.get_stats()
        recent_notifications = webhook_store.get_recent_notifications(limit=20)
        
        return jsonify({
            "success": True,
            "stats": stats,
            "recent_notifications": recent_notifications
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

@dashboard_bp.route('/api/dashboard/events')
def stream_events():
    """
    Endpoint SSE para recibir eventos en tiempo real
    """
    def event_stream():
        # Crear suscripción al bus de eventos
        event_queue = event_bus.subscribe()
        
        try:
            # Enviar mensaje de conexión inicial
            yield f"data: {json_lib.dumps({'type': 'connected', 'message': 'Conectado al stream de eventos'})}\n\n"
            
            # Mantener conexión abierta y enviar eventos
            while True:
                try:
                    # Esperar evento con timeout para mantener conexión viva
                    event = event_queue.get(timeout=30)
                    
                    # Formatear como SSE
                    event_data = json_lib.dumps(event)
                    yield f"data: {event_data}\n\n"
                    
                except queue.Empty:
                    # Enviar ping para mantener conexión viva
                    yield f"data: {json_lib.dumps({'type': 'ping', 'timestamp': time.time()})}\n\n"
                    
        except GeneratorExit:
            # Cliente desconectado
            pass
        finally:
            # Limpiar suscripción
            event_bus.unsubscribe(event_queue)
    
    return Response(
        event_stream(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )

