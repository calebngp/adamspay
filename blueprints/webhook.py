"""
Blueprint para recibir webhooks de AdamsPay
"""
from flask import Blueprint, request, jsonify
import hashlib
import json
import logging
from utils.config import get_api_config
from utils.debt_store import debt_store
from utils.webhook_store import webhook_store
from utils.event_bus import event_bus
from utils.csv_db import obtener_venta_por_id_deuda, actualizar_estado_venta

webhook_bp = Blueprint('webhook', __name__)
logger = logging.getLogger(__name__)

def validate_hmac(post_body, received_hash, secret):
    """
    Valida el HMAC de la notificación de AdamsPay
    
    Args:
        post_body: El cuerpo del POST (raw bytes o string)
        received_hash: El hash recibido en la cabecera x-adams-notify-hash
        secret: El secreto de la aplicación
        
    Returns:
        bool: True si la validación es exitosa, False en caso contrario
    """
    if not secret:
        logger.warning("WEBHOOK_SECRET no configurado, omitiendo validación HMAC")
        return True  # Permitir si no hay secreto configurado (para desarrollo)
    
    if not received_hash:
        logger.warning("Cabecera x-adams-notify-hash no presente")
        return False
    
    # Convertir el cuerpo a string si es bytes
    if isinstance(post_body, bytes):
        post_body = post_body.decode('utf-8')
    
    # Calcular el HMAC: md5('adams' + post_body + secret)
    hmac_string = 'adams' + post_body + secret
    expected_hash = hashlib.md5(hmac_string.encode('utf-8')).hexdigest()
    
    return expected_hash.lower() == received_hash.lower()

@webhook_bp.route('/webhook/adamspay', methods=['POST'])
def receive_webhook():
    """
    Endpoint para recibir notificaciones de AdamsPay
    
    Procesa los webhooks y valida su autenticidad usando HMAC.
    Siempre retorna HTTP 200 para evitar reintentos de AdamsPay.
    """
    try:
        # Obtener el cuerpo del POST
        post_body = request.get_data()
        
        # Obtener las cabeceras de validación
        received_hash = request.headers.get('x-adams-notify-hash')
        app_id = request.headers.get('x-adams-notify-app')
        
        # Obtener la configuración
        config = get_api_config()
        webhook_secret = config.get('webhook_secret')
        
        # Validar HMAC
        hmac_valid = validate_hmac(post_body, received_hash, webhook_secret)
        if not hmac_valid:
            logger.error(f"Validación HMAC fallida para webhook de app {app_id}")
            # Guardar notificación de error
            webhook_store.add_notification({
                'type': 'webhook',
                'notification_id': None,
                'event_type': 'unknown',
                'status': 'error',
                'message': 'Validación HMAC fallida',
                'app_id': app_id,
                'hmac_valid': False
            })
            # Retornar 200 de todas formas para evitar reintentos
            return jsonify({
                "status": "error",
                "message": "Validación HMAC fallida"
            }), 200
        
        # Parsear el JSON
        try:
            data = json.loads(post_body)
        except json.JSONDecodeError as e:
            logger.error(f"Error al parsear JSON del webhook: {e}")
            return jsonify({
                "status": "error",
                "message": "JSON inválido"
            }), 200
        
        # Verificar que tenga la propiedad notify
        if 'notify' not in data:
            logger.error("Webhook sin propiedad 'notify'")
            return jsonify({
                "status": "error",
                "message": "Estructura de webhook inválida"
            }), 200
        
        notify = data['notify']
        event_type = notify.get('type')
        notification_id = notify.get('id')
        merchant_id = notify.get('merchant')
        app_id_notify = notify.get('app')
        env = notify.get('env')
        
        logger.info(f"Webhook recibido: tipo={event_type}, id={notification_id}, "
                   f"app={app_id_notify}, merchant={merchant_id}, env={env}")
        
        # Obtener doc_id de la deuda si existe
        doc_id = None
        if 'debt' in data:
            doc_id = data['debt'].get('docId')
        
        # Guardar notificación
        webhook_store.add_notification({
            'type': 'webhook',
            'notification_id': notification_id,
            'event_type': event_type,
            'doc_id': doc_id,
            'status': 'success',
            'message': 'Webhook recibido y procesado',
            'app_id': app_id_notify,
            'merchant_id': merchant_id,
            'env': env,
            'hmac_valid': True
        })
        
        # Procesar según el tipo de evento
        if event_type == 'debtStatus':
            process_debt_status(data)
            # Guardar/actualizar la deuda en el almacenamiento
            if 'debt' in data:
                debt_store.update_debt(data['debt'])
                logger.info(f"Deuda {data['debt'].get('docId')} actualizada en el almacenamiento")
                # Notificar a los clientes conectados que hay una actualización
                event_bus.publish('debt_updated', {
                    'doc_id': data['debt'].get('docId'),
                    'event_type': event_type
                })
        else:
            logger.info(f"Evento desconocido recibido: {event_type}")
            # Retornar 200 de todas formas para evitar reintentos
        
        # Notificar que se recibió un webhook
        event_bus.publish('webhook_received', {
            'event_type': event_type,
            'notification_id': notification_id,
            'doc_id': doc_id
        })
        
        # Siempre retornar 200 para indicar que se recibió correctamente
        return jsonify({
            "status": "success",
            "message": "Webhook recibido y procesado",
            "notification_id": notification_id
        }), 200
        
    except Exception as e:
        logger.error(f"Error al procesar webhook: {e}", exc_info=True)
        # Guardar notificación de error
        webhook_store.add_notification({
            'type': 'webhook',
            'notification_id': None,
            'event_type': 'error',
            'status': 'error',
            'message': f'Error interno: {str(e)}',
            'hmac_valid': False
        })
        # Retornar 200 de todas formas para evitar reintentos de AdamsPay
        return jsonify({
            "status": "error",
            "message": f"Error interno: {str(e)}"
        }), 200

def process_debt_status(data):
    """
    Procesa el evento debtStatus cuando cambia el estado de una deuda
    
    Args:
        data: Diccionario con la estructura del webhook
    """
    try:
        notify = data.get('notify', {})
        debt = data.get('debt', {})
        
        if not debt:
            logger.warning("Evento debtStatus sin datos de deuda")
            return
        
        doc_id = debt.get('docId')
        pay_status = debt.get('payStatus', {})
        obj_status = debt.get('objStatus', {})
        
        pay_status_value = pay_status.get('status', 'unknown')
        obj_status_value = obj_status.get('status', 'unknown')
        
        logger.info(f"Estado de deuda actualizado: docId={doc_id}, "
                   f"payStatus={pay_status_value}, objStatus={obj_status_value}")
        
        # Intentar obtener la venta asociada
        venta = None
        try:
            venta = obtener_venta_por_id_deuda(doc_id)
        except Exception as e:
            logger.warning(f"   No se pudo obtener venta para deuda {doc_id}: {e}")
        
        # Determinar el estado a actualizar en el CSV basado en payStatus y objStatus
        estado_csv = None
        mensaje_log = None
        
        # Priorizar payStatus sobre objStatus para determinar el estado final
        if pay_status_value == 'paid':
            estado_csv = 'paid'
            pay_time = pay_status.get('time', 'N/A')
            mensaje_log = f"✅ DEUDA PAGADA: {doc_id} (Tiempo: {pay_time})"
        elif pay_status_value == 'reversed':
            estado_csv = 'reversed'
            mensaje_log = f"🔄 DEUDA REVERTIDA: {doc_id}"
        elif pay_status_value == 'pending':
            # Si el pago está pendiente, verificar el estado del objeto
            if obj_status_value == 'canceled':
                estado_csv = 'cancelled'
                mensaje_log = f"⚠️  DEUDA CANCELADA: {doc_id}"
            elif obj_status_value == 'expired':
                estado_csv = 'expired'
                mensaje_log = f"⏰ DEUDA EXPIRADA: {doc_id}"
            elif obj_status_value == 'error':
                estado_csv = 'error'
                mensaje_log = f"❌ ERROR EN DEUDA: {doc_id}"
            else:
                # Mantener como pending si no hay otro estado específico
                estado_csv = 'pending'
                mensaje_log = f"📝 Deuda en estado pendiente: {doc_id}"
        elif pay_status_value == 'refunded':
            estado_csv = 'refunded'
            mensaje_log = f"💰 DEUDA REEMBOLSADA: {doc_id}"
        else:
            # Para cualquier otro estado, usar el objStatus como respaldo
            if obj_status_value == 'canceled':
                estado_csv = 'cancelled'
                mensaje_log = f"⚠️  DEUDA CANCELADA: {doc_id}"
            elif obj_status_value == 'expired':
                estado_csv = 'expired'
                mensaje_log = f"⏰ DEUDA EXPIRADA: {doc_id}"
            elif obj_status_value == 'error':
                estado_csv = 'error'
                mensaje_log = f"❌ ERROR EN DEUDA: {doc_id}"
            else:
                # Estado desconocido, pero intentar actualizar con el estado actual
                estado_csv = pay_status_value if pay_status_value != 'unknown' else obj_status_value
                mensaje_log = f"📋 Estado de deuda actualizado: {doc_id} (payStatus: {pay_status_value}, objStatus: {obj_status_value})"
        
        # Log del mensaje
        if mensaje_log:
            logger.info(mensaje_log)
        
        # Actualizar estado de venta en CSV si existe y hay un estado definido
        if venta and estado_csv:
            try:
                actualizar_estado_venta(venta['id_pedido'], estado_csv)
                logger.info(f"   ✅ Estado de venta actualizado en CSV: {venta['id_pedido']} -> {estado_csv}")
            except Exception as e:
                logger.error(f"   ❌ No se pudo actualizar venta en CSV: {e}")
        elif venta and not estado_csv:
            logger.warning(f"   ⚠️  No se pudo determinar estado para actualizar CSV de venta {venta.get('id_pedido', 'N/A')}")
        elif not venta:
            logger.debug(f"   ℹ️  No se encontró venta asociada a la deuda {doc_id}")
        
        # Log completo de la deuda (opcional, para debugging)
        logger.debug(f"Datos completos de la deuda: {json.dumps(debt, indent=2)}")
        
    except Exception as e:
        logger.error(f"Error al procesar debtStatus: {e}", exc_info=True)


