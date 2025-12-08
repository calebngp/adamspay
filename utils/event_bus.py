"""
Sistema de eventos para notificar actualizaciones en tiempo real
"""
import threading
import queue
import time
from typing import List

class EventBus:
    """
    Sistema de eventos simple para notificar a clientes conectados
    """
    def __init__(self):
        self._subscribers: List[queue.Queue] = []
        self._lock = threading.Lock()
    
    def subscribe(self):
        """
        Crea una nueva suscripción y retorna una cola para recibir eventos
        
        Returns:
            queue.Queue: Cola para recibir eventos
        """
        event_queue = queue.Queue()
        with self._lock:
            self._subscribers.append(event_queue)
        return event_queue
    
    def unsubscribe(self, event_queue):
        """
        Elimina una suscripción
        
        Args:
            event_queue: La cola a eliminar
        """
        with self._lock:
            if event_queue in self._subscribers:
                self._subscribers.remove(event_queue)
    
    def publish(self, event_type, data=None):
        """
        Publica un evento a todos los suscriptores
        
        Args:
            event_type: Tipo de evento (ej: 'webhook_received', 'debt_updated')
            data: Datos adicionales del evento
        """
        event = {
            'type': event_type,
            'data': data,
            'timestamp': time.time()
        }
        
        with self._lock:
            # Enviar a todos los suscriptores
            for subscriber in self._subscribers[:]:  # Copiar lista para evitar problemas durante iteración
                try:
                    subscriber.put_nowait(event)
                except queue.Full:
                    # Si la cola está llena, eliminar la suscripción
                    try:
                        self._subscribers.remove(subscriber)
                    except ValueError:
                        pass
    
    def get_subscriber_count(self):
        """
        Retorna el número de suscriptores activos
        """
        with self._lock:
            return len(self._subscribers)

# Instancia global del bus de eventos
event_bus = EventBus()


