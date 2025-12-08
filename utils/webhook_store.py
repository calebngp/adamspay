"""
Almacenamiento en memoria para las notificaciones del webhook
"""
import threading
from datetime import datetime

class WebhookStore:
    """
    Almacenamiento thread-safe para las notificaciones del webhook
    """
    def __init__(self, max_notifications=100):
        self._notifications = []
        self._lock = threading.Lock()
        self._max_notifications = max_notifications
        self._last_notification_time = None
        self._total_received = 0
        self._total_errors = 0
    
    def add_notification(self, notification_data):
        """
        Agrega una notificación al almacenamiento
        
        Args:
            notification_data: Diccionario con los datos de la notificación
        """
        with self._lock:
            timestamp = datetime.utcnow().isoformat()
            notification = {
                'timestamp': timestamp,
                'type': notification_data.get('type', 'unknown'),
                'notification_id': notification_data.get('notification_id'),
                'event_type': notification_data.get('event_type'),
                'doc_id': notification_data.get('doc_id'),
                'status': notification_data.get('status', 'success'),
                'message': notification_data.get('message', ''),
                'app_id': notification_data.get('app_id'),
                'merchant_id': notification_data.get('merchant_id'),
                'env': notification_data.get('env'),
                'hmac_valid': notification_data.get('hmac_valid', True)
            }
            
            self._notifications.insert(0, notification)  # Agregar al inicio
            self._last_notification_time = timestamp
            self._total_received += 1
            
            if notification_data.get('status') == 'error':
                self._total_errors += 1
            
            # Mantener solo las últimas N notificaciones
            if len(self._notifications) > self._max_notifications:
                self._notifications = self._notifications[:self._max_notifications]
            
            return notification
    
    def get_recent_notifications(self, limit=10):
        """
        Obtiene las notificaciones más recientes
        
        Args:
            limit: Número máximo de notificaciones a retornar
            
        Returns:
            Lista de diccionarios con los datos de las notificaciones
        """
        with self._lock:
            return self._notifications[:limit]
    
    def get_all_notifications(self):
        """
        Obtiene todas las notificaciones almacenadas
        
        Returns:
            Lista de diccionarios con los datos de las notificaciones
        """
        with self._lock:
            return self._notifications.copy()
    
    def get_stats(self):
        """
        Obtiene estadísticas del webhook
        
        Returns:
            Diccionario con estadísticas
        """
        with self._lock:
            return {
                'last_notification_time': self._last_notification_time,
                'total_received': self._total_received,
                'total_errors': self._total_errors,
                'total_success': self._total_received - self._total_errors,
                'is_active': self._last_notification_time is not None,
                'stored_count': len(self._notifications)
            }
    
    def clear(self):
        """Limpia todas las notificaciones"""
        with self._lock:
            self._notifications.clear()
            self._last_notification_time = None
            self._total_received = 0
            self._total_errors = 0

# Instancia global del almacenamiento
webhook_store = WebhookStore()


