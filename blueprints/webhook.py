from flask import Blueprint, request, jsonify, render_template
import json
import hashlib
import logging
import os
from utils.config import get_api_config

logger = logging.getLogger(__name__)
webhook_bp = Blueprint('webhook', __name__)

# Almacenar eventos recibidos (en producción usar Redis o base de datos)
webhook_events = []
MAX_EVENTS = 50

@webhook_bp.route('/webhook')
def webhook_interface():
    """Interfaz web para visualizar y probar el webhook"""
    return render_template('webhook.html')

@webhook_bp.route('/api/webhook/events', methods=['GET'])
def get_webhook_events():
    """Obtiene los últimos eventos recibidos"""
    return jsonify({
        'success': True,
        'events': webhook_events[-20:],  # Últimos 20 eventos
        'total': len(webhook_events)
    })

@webhook_bp.route('/api/webhook', methods=['POST'])
def webhook_adamspay():
    """
    Recibe notificaciones de AdamsPay cuando cambia el estado de una deuda
    URL de webhook configurada en AdamsPay: https://tu-dominio.com/api/webhook
    """
    try:
        # Obtener datos del POST
        post_data = request.get_data(as_text=True)
        data = request.get_json() if request.is_json else json.loads(post_data) if post_data else {}
        
        if not data or 'notify' not in data:
            logger.warning("Webhook recibido sin formato válido")
            return jsonify({'success': False, 'message': 'Formato inválido'}), 200  # Retornar 200 para que no reintente
        
        notify = data['notify']
        event_type = notify.get('type')
        app_id = notify.get('app')
        
        logger.info(f"🔔 Webhook recibido - tipo: {event_type}, app: {app_id}")
        
        # Guardar evento para la interfaz
        from datetime import datetime
        event_record = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'app_id': app_id,
            'data': data,
            'headers': dict(request.headers)
        }
        webhook_events.append(event_record)
        if len(webhook_events) > MAX_EVENTS:
            webhook_events.pop(0)  # Mantener solo los últimos MAX_EVENTS
        
        # Validar HMAC si está disponible
        hmac_received = request.headers.get('x-adams-notify-hash')
        app_id_header = request.headers.get('x-adams-notify-app')
        
        # Obtener configuración de API
        config = get_api_config()
        api_secret = os.getenv('ADAMSPAY_API_SECRET') or config.get('api_secret')
        
        if hmac_received and api_secret:
            # Calcular HMAC esperado
            # El formato de AdamsPay es: md5('adams' + post_data + secret)
            hmac_expected = hashlib.md5(
                ('adams' + post_data + api_secret).encode('utf-8')
            ).hexdigest()
            
            if hmac_expected != hmac_received:
                logger.warning(f"⚠️  Validación HMAC falló para webhook")
                logger.warning(f"   Esperado: {hmac_expected[:20]}...")
                logger.warning(f"   Recibido: {hmac_received[:20]}...")
                # Continuar de todas formas, pero loguear la advertencia
            else:
                logger.info("✅ Validación HMAC exitosa")
        
        if event_type == 'debtStatus':
            # Estado de deuda cambió
            debt = data.get('debt', {})
            doc_id = debt.get('docId')
            pay_status = debt.get('payStatus', {}).get('status')
            obj_status = debt.get('objStatus', {}).get('status')
            
            logger.info(f"📊 Estado de deuda - doc_id: {doc_id}, pay_status: {pay_status}, obj_status: {obj_status}")
            
            if pay_status == 'paid':
                # Pago completado
                logger.info(f"✅ Pago confirmado para deuda: {doc_id}")
                
                # Aquí puedes agregar lógica adicional:
                # - Actualizar base de datos
                # - Enviar notificaciones
                # - Procesar el pedido
                # - etc.
                
                return jsonify({
                    'success': True,
                    'message': 'Pago procesado correctamente',
                    'debt_id': doc_id,
                    'status': pay_status
                }), 200
            else:
                # Estado diferente (pending, cancelled, etc.)
                logger.info(f"ℹ️  Estado de pago: {pay_status} para deuda: {doc_id}")
                return jsonify({
                    'success': True,
                    'message': 'Estado recibido',
                    'debt_id': doc_id,
                    'status': pay_status
                }), 200
        else:
            # Otro tipo de evento
            logger.info(f"ℹ️  Evento recibido: {event_type}")
            return jsonify({
                'success': True,
                'message': 'Evento recibido',
                'event_type': event_type
            }), 200
            
    except json.JSONDecodeError as e:
        logger.error(f"Error parseando JSON del webhook: {e}")
        return jsonify({'success': False, 'message': 'JSON inválido'}), 200
    except Exception as e:
        logger.error(f"Error procesando webhook: {e}")
        import traceback
        traceback.print_exc()
        # Siempre retornar 200 para que AdamsPay no reintente
        return jsonify({'success': False, 'message': 'Error procesando webhook'}), 200

@webhook_bp.route('/api/webhook/test', methods=['GET', 'POST'])
def webhook_test():
    """
    Endpoint de prueba para verificar que el webhook está funcionando
    """
    if request.method == 'GET':
        return jsonify({
            'message': 'Webhook endpoint activo',
            'endpoint': '/api/webhook',
            'method': 'POST',
            'headers_required': ['x-adams-notify-hash', 'x-adams-notify-app'],
            'body_format': {
                'notify': {
                    'type': 'debtStatus',
                    'app': 'app_id'
                },
                'debt': {
                    'docId': 'debt_id',
                    'payStatus': {
                        'status': 'paid'
                    }
                }
            }
        }), 200
    
    # POST - simular webhook
    return jsonify({
        'message': 'Test webhook recibido',
        'data': request.get_json() if request.is_json else {}
    }), 200

