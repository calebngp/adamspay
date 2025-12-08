# Acapuedo

Sistema de gestión de deudas y tienda en línea integrado con AdamsPay para procesamiento de pagos.

## 📋 Descripción

Acapuedo es una aplicación web desarrollada en Flask que permite:
- **Gestión de deudas**: Crear, leer, actualizar y eliminar deudas a través de la API de AdamsPay
- **Tienda en línea**: Catálogo de productos, carrito de compras y checkout con integración de pagos
- **Webhooks**: Recepción y procesamiento de notificaciones de pago en tiempo real
- **Dashboard**: Monitoreo de deudas, ventas y notificaciones de webhooks

## 🚀 Inicio Rápido

### Requisitos Previos

- Python 3.8 o superior
- Cuenta de AdamsPay con API Key
- Token de autenticación de ngrok (opcional, para desarrollo local)

### Instalación

1. **Clonar el repositorio**
```bash
git clone <url-del-repositorio>
cd acapuedo
```

2. **Crear entorno virtual**
```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**

Crear un archivo `.env` en la raíz del proyecto:

```env
# Configuración de AdamsPay
API_KEY=tu_api_key_de_adamspay
API_HOST=api.adamspay.com
API_PATH=/v1/debts
WEBHOOK_SECRET=tu_webhook_secret

# Configuración de ngrok (opcional)
NGROK_AUTH_TOKEN=tu_token_de_ngrok

# Configuración de webhook
WEBHOOK_URL=https://tu-dominio.com/webhook/adamspay

# Configuración por defecto
DEFAULT_DEBT_ID=deuda_default
DEFAULT_IF_EXISTS=update
DEFAULT_DAYS_VALIDITY=2
```

5. **Iniciar la aplicación**

**Aplicación principal (API de gestión de deudas):**
```bash
python app.py
```
La aplicación estará disponible en `http://localhost:3000`

**Aplicación web (Tienda en línea):**
```bash
python app_web.py
```
La aplicación estará disponible en `http://localhost:3001`

## 📁 Estructura del Proyecto

```
acapuedo/
├── app.py                 # Aplicación principal (API de deudas)
├── app_web.py            # Aplicación web (Tienda)
├── blueprints/           # Módulos de rutas Flask
│   ├── crear.py          # Crear deudas
│   ├── leer.py           # Leer deudas
│   ├── eliminar.py       # Eliminar deudas
│   ├── dashboard.py      # Dashboard principal
│   ├── webhook.py        # Manejo de webhooks
│   ├── store_productos.py    # API de productos
│   ├── store_carrito.py      # Carrito de compras
│   ├── store_checkout.py     # Proceso de checkout
│   ├── store_ventas.py       # Gestión de ventas
│   └── store_views.py        # Vistas de la tienda
├── utils/                # Utilidades y módulos auxiliares
│   ├── config.py         # Configuración
│   ├── csv_db.py         # Base de datos CSV
│   ├── debt_store.py     # Almacenamiento de deudas
│   ├── webhook_store.py  # Almacenamiento de webhooks
│   ├── event_bus.py      # Sistema de eventos
│   └── ngrok_setup.py    # Configuración de ngrok
├── templates/            # Plantillas HTML
│   ├── dashboard.html    # Dashboard principal
│   ├── index.html        # Página de inicio
│   └── store/            # Plantillas de la tienda
│       ├── index.html    # Catálogo de productos
│       ├── carrito.html  # Carrito de compras
│       ├── ventas.html   # Historial de ventas
│       └── admin.html    # Panel de administración
└── data/                 # Datos almacenados
    ├── productos.csv     # Catálogo de productos
    └── ventas.csv        # Historial de ventas
```

## 🔧 Funcionalidades Principales

### 1. Gestión de Deudas

- **Crear deuda**: `POST /api/crear`
- **Leer deuda**: `GET /api/leer`
- **Eliminar deuda**: `DELETE /api/eliminar`
- **Dashboard**: Visualización de todas las deudas y su estado

### 2. Tienda en Línea

- **Catálogo de productos**: Visualización y gestión de productos
- **Carrito de compras**: Agregar productos al carrito
- **Checkout**: Proceso de pago integrado con AdamsPay
- **Historial de ventas**: Seguimiento de pedidos y pagos

### 3. Webhooks

- **Recepción de notificaciones**: Endpoint `/webhook/adamspay`
- **Validación HMAC**: Seguridad en las notificaciones
- **Actualización automática**: Estado de pagos actualizado en tiempo real

## 📚 Documentación Adicional

Para información detallada sobre los módulos y la arquitectura del sistema, consulta [MODULES.md](MODULES.md).

Para configuración de ngrok, consulta [NGROK_SETUP.md](NGROK_SETUP.md).

Para configuración de webhooks, consulta [WEBHOOK_SETUP.md](WEBHOOK_SETUP.md).

## 🛠️ Tecnologías Utilizadas

- **Flask**: Framework web de Python
- **AdamsPay API**: Sistema de pagos
- **ngrok**: Túneles para desarrollo local
- **CSV**: Almacenamiento de datos (productos y ventas)
- **Python-dotenv**: Gestión de variables de entorno

## 📝 Notas de Desarrollo

- El proyecto utiliza dos aplicaciones Flask separadas:
  - `app.py`: API de gestión de deudas (puerto 3000)
  - `app_web.py`: Tienda en línea (puerto 3001)
- Los datos se almacenan en archivos CSV en el directorio `data/`
- El sistema de webhooks requiere una URL pública accesible (usar ngrok en desarrollo)
- Las notificaciones de webhook se validan mediante HMAC MD5

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto es de código abierto y está disponible bajo la licencia MIT.

