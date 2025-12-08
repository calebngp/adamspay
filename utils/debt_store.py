"""
Almacenamiento en memoria para el estado de las deudas
"""
import threading
import json
from datetime import datetime

class DebtStore:
    """
    Almacenamiento thread-safe para las deudas
    """
    def __init__(self):
        self._debts = {}
        self._lock = threading.Lock()
    
    def update_debt(self, debt_data):
        """
        Actualiza o crea una deuda
        
        Args:
            debt_data: Diccionario con los datos de la deuda
        """
        with self._lock:
            doc_id = debt_data.get('docId')
            if doc_id:
                # Guardar timestamp de última actualización
                debt_data['_last_updated'] = datetime.utcnow().isoformat()
                self._debts[doc_id] = debt_data
                return True
            return False
    
    def get_debt(self, doc_id):
        """
        Obtiene una deuda por ID
        
        Args:
            doc_id: ID de la deuda
            
        Returns:
            Diccionario con los datos de la deuda o None
        """
        with self._lock:
            return self._debts.get(doc_id)
    
    def get_all_debts(self):
        """
        Obtiene todas las deudas
        
        Returns:
            Lista de diccionarios con los datos de las deudas
        """
        with self._lock:
            # Convertir a lista ordenada por fecha de creación o última actualización (más recientes primero)
            debts = list(self._debts.values())
            
            def get_sort_key(debt):
                # Priorizar fecha de creación (validPeriod.start) si existe
                valid_period = debt.get('validPeriod', {})
                if valid_period and valid_period.get('start'):
                    return valid_period.get('start', '')
                # Si no hay fecha de creación, usar última actualización
                return debt.get('_last_updated', '')
            
            debts.sort(key=get_sort_key, reverse=True)
            # Remover el campo interno _last_updated antes de retornar
            for debt in debts:
                debt.pop('_last_updated', None)
            return debts
    
    def delete_debt(self, doc_id):
        """
        Elimina una deuda
        
        Args:
            doc_id: ID de la deuda
            
        Returns:
            True si se eliminó, False si no existía
        """
        with self._lock:
            if doc_id in self._debts:
                del self._debts[doc_id]
                return True
            return False
    
    def clear(self):
        """Limpia todas las deudas"""
        with self._lock:
            self._debts.clear()

# Instancia global del almacenamiento
debt_store = DebtStore()

