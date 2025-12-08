# Documentación de Módulos - Acapuedo

Este documento explica en detalle la arquitectura, módulos y funcionamiento del sistema Acapuedo.

## 📐 Arquitectura General

El sistema está compuesto por dos aplicaciones Flask principales:

1. **app.py** (Puerto 3000): API de gestión de deudas
2. **app_web.py** (Puerto 3001): Tienda en línea con integración de pagos

Ambas aplicaciones comparten módulos comunes y se comunican a través de:
- Almacenamiento compartido (CSV, stores en memoria)
- Sistema de eventos (EventBus)
- Webhooks de AdamsPay

## 🗂️ Estructura de Módulos

### 1. Aplicaciones Principales

#### `app.py`
Aplicación Flask para la gestión de deudas a través de la API de AdamsPay.

**Blueprints registrados:**
- `crear_bp`: Crear nuevas deudas
- `leer_bp`: Consultar deudas existentes
- `eliminar_bp`: Eliminar deudas
- `self_bp`: Endpoints de auto-consulta
- `views_bp`: Vistas HTML
- `webhook_bp`: Recepción de webhooks
- `dashboard_bp`: Dashboard de monitoreo

**Características:**
- Inicia automáticamente ngrok en el puerto 3000
- Integración directa con AdamsPay API
- Dashboard para visualización de deudas

#### `app_web.py`
Aplicación Flask para la tienda en línea.

**Blueprints registrados:**
- `store_productos_bp`: Gestión de productos
- `store_carrito_bp`: Carrito de compras
- `store_checkout_bp`: Proceso de checkout
- `store_ventas_bp`: Gestión de ventas
- `store_views_bp`: Vistas de la tienda
- `webhook_bp`: Recepción de webhooks (compartido)

**Características:**
- Sesiones Flask para carrito de compras
- Integración con AdamsPay para pagos
- Almacenamiento de ventas en CSV

### 2. Blueprints (Rutas)

#### `blueprints/crear.py`
**Funcionalidad:** Crear nuevas deudas en AdamsPay

**Endpoint principal:**
- `POST /api/crear`: Crea una deuda con los parámetros especificados

**Parámetros:**
- `id_deuda`: ID único de la deuda
- `monto`: Monto a cobrar
- `moneda`: Moneda (por defecto: PYG)
- `concepto`: Descripción de la deuda
- `dias_validez`: Días de validez del pago
- `si_existe`: Comportamiento si la deuda ya existe (update/reject)

**Flujo:**
1. Recibe datos del request
2. Construye el objeto de deuda según formato AdamsPay
3. Envía POST a AdamsPay API
4. Almacena la deuda en `debt_store` si es exitosa
5. Retorna respuesta con datos de la deuda

#### `blueprints/leer.py`
**Funcionalidad:** Consultar deudas existentes

**Endpoints:**
- `GET /api/leer`: Lista todas las deudas
- `GET /api/leer/<doc_id>`: Obtiene una deuda específica

**Fuentes de datos:**
- `debt_store`: Almacenamiento en memoria (actualizado por webhooks)
- AdamsPay API: Consulta directa si no está en memoria

#### `blueprints/eliminar.py`
**Funcionalidad:** Eliminar deudas

**Endpoint:**
- `DELETE /api/eliminar/<doc_id>`: Elimina una deuda

**Nota:** La eliminación se realiza tanto en AdamsPay como en el almacenamiento local.

#### `blueprints/dashboard.py`
**Funcionalidad:** Dashboard de monitoreo

**Endpoints:**
- `GET /dashboard`: Vista HTML del dashboard
- `GET /api/dashboard/stats`: Estadísticas en JSON
- `GET /api/dashboard/debts`: Lista de deudas
- `GET /api/dashboard/webhooks`: Notificaciones de webhooks
- `GET /api/dashboard/events`: Eventos en tiempo real (SSE)

**Características:**
- Visualización de deudas y su estado
- Historial de webhooks recibidos
- Estadísticas de pagos
- Actualización en tiempo real mediante Server-Sent Events (SSE)

#### `blueprints/webhook.py`
**Funcionalidad:** Recepción y procesamiento de webhooks de AdamsPay

**Endpoint:**
- `POST /webhook/adamspay`: Recibe notificaciones de AdamsPay

**Proceso de validación:**
1. Extrae el hash HMAC de la cabecera `x-adams-notify-hash`
2. Calcula el HMAC esperado: `md5('adams' + post_body + secret)`
3. Compara ambos hashes para validar autenticidad

**Tipos de eventos procesados:**
- `debtStatus`: Cambio en el estado de una deuda
  - Estados: `paid`, `pending`, `reversed`, `refunded`, `cancelled`, `expired`, `error`
  - Actualiza automáticamente el estado en `ventas.csv`

**Flujo de procesamiento:**
1. Validar HMAC
2. Parsear JSON del webhook
3. Extraer información de la notificación
4. Guardar notificación en `webhook_store`
5. Procesar según tipo de evento
6. Actualizar `debt_store` si aplica
7. Actualizar estado de venta en CSV si existe
8. Publicar evento en `event_bus` para notificar clientes
9. Retornar HTTP 200 (siempre, para evitar reintentos)

#### `blueprints/store_productos.py`
**Funcionalidad:** API REST para gestión de productos

**Endpoints:**
- `GET /api/store/productos`: Lista todos los productos
- `GET /api/store/productos/<id>`: Obtiene un producto
- `POST /api/store/productos`: Crea un producto
- `PUT /api/store/productos/<id>`: Actualiza un producto
- `DELETE /api/store/productos/<id>`: Elimina un producto

**Almacenamiento:** Archivo CSV `data/productos.csv`

#### `blueprints/store_carrito.py`
**Funcionalidad:** Gestión del carrito de compras

**Endpoints:**
- `GET /api/store/carrito`: Obtiene el carrito actual
- `POST /api/store/carrito`: Agrega producto al carrito
- `PUT /api/store/carrito/<producto_id>`: Actualiza cantidad
- `DELETE /api/store/carrito/<producto_id>`: Elimina producto
- `DELETE /api/store/carrito`: Vacía el carrito

**Almacenamiento:** Sesión Flask (`session['carrito']`)

#### `blueprints/store_checkout.py`
**Funcionalidad:** Proceso de checkout y creación de pedidos

**Endpoints:**
- `POST /api/store/checkout`: Crea un pedido y genera deuda en AdamsPay
- `GET /api/store/pedidos`: Lista los pedidos del usuario

**Flujo de checkout:**
1. Valida que el carrito no esté vacío
2. Calcula el total del pedido
3. Genera ID único para la deuda (`pedido_<uuid>`)
4. Crea deuda en AdamsPay con el monto total
5. Guarda la venta en `data/ventas.csv`
6. Almacena información del pedido en la sesión
7. Limpia el carrito
8. Retorna URL de pago (`payUrl`)

#### `blueprints/store_ventas.py`
**Funcionalidad:** Gestión y visualización de ventas

**Endpoints:**
- `GET /api/store/ventas`: Lista todas las ventas
- `GET /api/store/ventas/<id_pedido>`: Obtiene una venta específica

**Datos almacenados:**
- ID de pedido y deuda
- Fecha de creación y vencimiento
- Total y productos
- Estado de pago (pending, paid, cancelled, etc.)
- URL de pago

#### `blueprints/store_views.py`
**Funcionalidad:** Vistas HTML de la tienda

**Rutas:**
- `GET /tienda`: Catálogo de productos
- `GET /tienda/carrito`: Vista del carrito
- `GET /tienda/ventas`: Historial de ventas
- `GET /tienda/admin`: Panel de administración

### 3. Módulos de Utilidades (`utils/`)

#### `utils/config.py`
**Funcionalidad:** Gestión de configuración desde variables de entorno

**Función principal:**
- `get_api_config()`: Retorna diccionario con:
  - `api_key`: API Key de AdamsPay
  - `host`: Host de la API (api.adamspay.com)
  - `api_path`: Ruta de la API (/v1/debts)
  - `webhook_secret`: Secreto para validar HMAC

**Uso:** Carga variables desde archivo `.env` usando `python-dotenv`

#### `utils/csv_db.py`
**Funcionalidad:** Base de datos basada en archivos CSV

**Funciones para productos:**
- `leer_productos()`: Lee todos los productos
- `obtener_producto_por_id(id)`: Obtiene un producto específico
- `agregar_producto(...)`: Agrega un nuevo producto
- `actualizar_producto(...)`: Actualiza un producto existente
- `eliminar_producto(id)`: Elimina un producto

**Funciones para ventas:**
- `leer_ventas()`: Lee todas las ventas
- `obtener_venta_por_id_pedido(id)`: Obtiene venta por ID de pedido
- `obtener_venta_por_id_deuda(id)`: Obtiene venta por ID de deuda
- `agregar_venta(...)`: Agrega una nueva venta
- `actualizar_estado_venta(id_pedido, estado)`: Actualiza estado de pago
- `eliminar_venta(id_pedido)`: Elimina una venta

**Archivos:**
- `data/productos.csv`: Catálogo de productos
- `data/ventas.csv`: Historial de ventas

**Formato CSV productos:**
```csv
Nombre,Precio,Descripción,LinkImagen
```

**Formato CSV ventas:**
```csv
ID_Pedido,ID_Deuda,Fecha,Total,Productos,Estado_Pago,Pay_URL,Concepto,Fecha_Creacion,Fecha_Vencimiento
```

#### `utils/debt_store.py`
**Funcionalidad:** Almacenamiento en memoria de deudas (thread-safe)

**Clase `DebtStore`:**
- `update_debt(debt_data)`: Actualiza o crea una deuda
- `get_debt(doc_id)`: Obtiene una deuda por ID
- `get_all_debts()`: Obtiene todas las deudas (ordenadas por fecha)
- `delete_debt(doc_id)`: Elimina una deuda
- `clear()`: Limpia todas las deudas

**Características:**
- Thread-safe usando `threading.Lock`
- Mantiene timestamp de última actualización
- Ordena deudas por fecha de creación (más recientes primero)

**Instancia global:** `debt_store`

#### `utils/webhook_store.py`
**Funcionalidad:** Almacenamiento en memoria de notificaciones de webhooks

**Clase `WebhookStore`:**
- `add_notification(notification_data)`: Agrega una notificación
- `get_recent_notifications(limit)`: Obtiene notificaciones recientes
- `get_all_notifications()`: Obtiene todas las notificaciones
- `get_stats()`: Retorna estadísticas (total recibidas, errores, etc.)
- `clear()`: Limpia todas las notificaciones

**Características:**
- Thread-safe
- Mantiene máximo de notificaciones (por defecto: 100)
- Estadísticas de recepción y errores
- Timestamp de última notificación

**Instancia global:** `webhook_store`

#### `utils/event_bus.py`
**Funcionalidad:** Sistema de eventos para notificaciones en tiempo real

**Clase `EventBus`:**
- `subscribe()`: Crea una suscripción y retorna una cola
- `unsubscribe(event_queue)`: Elimina una suscripción
- `publish(event_type, data)`: Publica un evento a todos los suscriptores
- `get_subscriber_count()`: Retorna número de suscriptores activos

**Uso:**
- Dashboard utiliza SSE (Server-Sent Events) para recibir actualizaciones
- Cuando se recibe un webhook, se publica evento `webhook_received`
- Cuando se actualiza una deuda, se publica evento `debt_updated`

**Instancia global:** `event_bus`

#### `utils/ngrok_setup.py`
**Funcionalidad:** Configuración automática de ngrok para desarrollo local

**Funciones:**
- `start_ngrok(port, reuse_existing=True)`: Inicia túnel ngrok
- `stop_ngrok()`: Cierra todos los túneles

**Características:**
- Reutiliza túneles existentes si están activos
- Verifica API local de ngrok antes de crear nuevo túnel
- Evita iniciar en el proceso padre del reloader de Flask
- Requiere `NGROK_AUTH_TOKEN` en variables de entorno

**Uso:**
- Se inicia automáticamente al ejecutar `app.py` o `app_web.py`
- Muestra URL pública en consola
- Se cierra automáticamente al salir de la aplicación

## 🔄 Flujos Principales

### Flujo de Creación de Deuda

1. Cliente envía `POST /api/crear` con datos de la deuda
2. `crear.py` construye objeto de deuda según formato AdamsPay
3. Envía POST a `https://api.adamspay.com/v1/debts`
4. AdamsPay retorna deuda con `payUrl`
5. Deuda se almacena en `debt_store`
6. Se retorna respuesta con datos de la deuda

### Flujo de Checkout en Tienda

1. Usuario agrega productos al carrito (sesión Flask)
2. Usuario inicia checkout: `POST /api/store/checkout`
3. `store_checkout.py` calcula total del pedido
4. Genera ID único para la deuda
5. Crea deuda en AdamsPay con monto total
6. Guarda venta en `data/ventas.csv` con estado `pending`
7. Almacena pedido en sesión
8. Limpia carrito
9. Retorna `payUrl` para que usuario pague

### Flujo de Webhook

1. AdamsPay envía POST a `/webhook/adamspay` cuando cambia estado de pago
2. `webhook.py` valida HMAC de la cabecera
3. Parsea JSON del webhook
4. Guarda notificación en `webhook_store`
5. Si es evento `debtStatus`:
   - Actualiza deuda en `debt_store`
   - Busca venta asociada en CSV
   - Actualiza estado de venta según `payStatus` y `objStatus`
6. Publica evento en `event_bus`
7. Clientes conectados (dashboard) reciben actualización en tiempo real
8. Retorna HTTP 200

### Flujo de Actualización de Estado

**Estados posibles:**
- `pending`: Pago pendiente
- `paid`: Pago completado
- `reversed`: Pago revertido
- `refunded`: Reembolsado
- `cancelled`: Cancelado
- `expired`: Expirado
- `error`: Error en el pago

**Lógica de determinación:**
1. Prioriza `payStatus` sobre `objStatus`
2. Si `payStatus == 'paid'` → estado `paid`
3. Si `payStatus == 'pending'` → verifica `objStatus`:
   - `canceled` → `cancelled`
   - `expired` → `expired`
   - `error` → `error`
   - Otro → `pending`
4. Actualiza `ventas.csv` con el nuevo estado

## 🔐 Seguridad

### Validación HMAC

Los webhooks se validan mediante HMAC MD5:
```
HMAC = md5('adams' + post_body + WEBHOOK_SECRET)
```

El hash calculado se compara con el recibido en la cabecera `x-adams-notify-hash`.

### Variables de Entorno

Todas las credenciales y configuraciones sensibles se almacenan en `.env`:
- API Key de AdamsPay
- Webhook Secret
- Token de ngrok
- URLs y configuraciones

**Importante:** El archivo `.env` debe estar en `.gitignore` y no debe subirse al repositorio.

## 📊 Almacenamiento de Datos

### En Memoria
- **Deudas**: `debt_store` (actualizado por webhooks)
- **Notificaciones**: `webhook_store` (historial de webhooks)

### Persistente (CSV)
- **Productos**: `data/productos.csv`
- **Ventas**: `data/ventas.csv`

### Sesiones Flask
- **Carrito de compras**: `session['carrito']`
- **Pedidos del usuario**: `session['pedidos']`

## 🚀 Mejoras Futuras

- Migración de CSV a base de datos SQL (SQLite/PostgreSQL)
- Autenticación de usuarios
- Sistema de roles y permisos
- Notificaciones por email
- Reportes y analytics avanzados
- API REST completa con documentación OpenAPI
- Tests automatizados


