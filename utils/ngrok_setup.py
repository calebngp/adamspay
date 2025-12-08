"""
Configuración de ngrok para exponer la aplicación Flask localmente
"""
import os
import re
import requests
from pyngrok import ngrok
from dotenv import load_dotenv

load_dotenv()

def _check_ngrok_api():
    """Verifica si hay un proceso ngrok corriendo consultando su API local"""
    for api_port in [4040, 4041]:
        try:
            response = requests.get(f'http://127.0.0.1:{api_port}/api/tunnels', timeout=0.5)
            if response.status_code == 200:
                return response.json()
        except:
            continue
    return None

def start_ngrok(port, reuse_existing=True):
    """
    Inicia un túnel ngrok para el puerto especificado
    
    Args:
        port (int): Puerto local al que se conectará ngrok
        reuse_existing (bool): Si es True, reutiliza un túnel existente para el mismo puerto
        
    Returns:
        NgrokTunnel: Objeto del túnel ngrok o None si ya está iniciado
    """
    # Evitar iniciar ngrok en el proceso padre del reloader
    werkzeug_run_main = os.environ.get('WERKZEUG_RUN_MAIN')
    if werkzeug_run_main is not None and werkzeug_run_main != 'true':
        return None
    
    # Obtener token de ngrok desde variables de entorno
    ngrok_token = os.getenv('NGROK_AUTH_TOKEN')
    if ngrok_token:
        ngrok.set_auth_token(ngrok_token)
    
    # PRIMERO: Verificar si ya hay un proceso ngrok corriendo (antes de intentar crear uno)
    api_data = _check_ngrok_api()
    if api_data:
        tunnels = api_data.get('tunnels', [])
        for tunnel_info in tunnels:
            addr = tunnel_info.get('config', {}).get('addr', '')
            # Buscar túnel que apunta a nuestro puerto
            if f':{port}' in addr or f'localhost:{port}' in addr:
                public_url = tunnel_info.get('public_url', '')
                print(f"\n{'='*60}")
                print(f"🌐 Reutilizando túnel ngrok existente!")
                print(f"📍 URL pública: {public_url}")
                print(f"{'='*60}\n")
                # Intentar obtener el objeto del túnel usando pyngrok
                try:
                    pyngrok_tunnels = ngrok.get_tunnels()
                    for tunnel in pyngrok_tunnels:
                        tunnel_addr = str(tunnel.config.get('addr', ''))
                        if f':{port}' in tunnel_addr:
                            return tunnel
                except:
                    pass
                # Si no podemos obtener el objeto, retornar None (pero el túnel sigue activo)
                return None
    
    # SEGUNDO: Intentar obtener túneles usando pyngrok directamente
    if reuse_existing:
        try:
            pyngrok_tunnels = ngrok.get_tunnels()
            for tunnel in pyngrok_tunnels:
                tunnel_addr = str(tunnel.config.get('addr', ''))
                if f':{port}' in tunnel_addr:
                    tunnel_str = str(tunnel)
                    match = re.search(r'"https?://[^"]+"', tunnel_str)
                    public_url = match.group(0).strip('"') if match else tunnel_str
                    print(f"\n{'='*60}")
                    print(f"🌐 Reutilizando túnel ngrok existente!")
                    print(f"📍 URL pública: {public_url}")
                    print(f"{'='*60}\n")
                    return tunnel
        except:
            pass
    
    # TERCERO: Si no hay túnel existente, crear uno nuevo
    # Pero primero verificar que no haya un proceso ngrok corriendo
    # (para evitar el error de múltiples sesiones)
    if api_data:
        # Hay un proceso ngrok pero no tiene túnel para nuestro puerto
        # En este caso, podemos intentar crear un nuevo túnel en el proceso existente
        # o simplemente mostrar un mensaje
        print(f"\n{'='*60}")
        print(f"⚠️  Ya hay un proceso ngrok corriendo")
        print(f"    La cuenta gratuita solo permite 1 sesión simultánea")
        print(f"    Cerrando sesiones anteriores...")
        print(f"{'='*60}\n")
        try:
            ngrok.kill()
        except:
            pass
    
    # Iniciar túnel ngrok
    try:
        tunnel = ngrok.connect(port)
    except Exception as e:
        # Si falla, verificar la API una vez más para mostrar la URL si hay un túnel
        api_data = _check_ngrok_api()
        if api_data:
            tunnels = api_data.get('tunnels', [])
            if tunnels:
                public_url = tunnels[0].get('public_url', '')
                print(f"\n{'='*60}")
                print(f"⚠️  Error al crear túnel, pero hay uno activo:")
                print(f"📍 URL pública: {public_url}")
                print(f"{'='*60}\n")
                return None
        # Si no hay túnel activo, propagar el error
        raise
    
    # Obtener la URL pública del túnel
    # pyngrok puede devolver la URL de diferentes formas según la versión
    try:
        # Intentar obtener la URL directamente si es una cadena
        if isinstance(tunnel, str):
            public_url = tunnel
        # Si es un objeto, intentar acceder a la propiedad public_url o url
        elif hasattr(tunnel, 'public_url'):
            public_url = tunnel.public_url
        elif hasattr(tunnel, 'url'):
            public_url = tunnel.url
        else:
            # Extraer URL de la representación en cadena del objeto
            tunnel_str = str(tunnel)
            # El formato es: NgrokTunnel: "https://..." -> "http://localhost:port"
            match = re.search(r'"https?://[^"]+"', tunnel_str)
            if match:
                public_url = match.group(0).strip('"')
            else:
                public_url = tunnel_str
    except Exception as e:
        # Si hay algún error, usar la representación en cadena
        public_url = str(tunnel)
    
    print(f"\n{'='*60}")
    print(f"🌐 Ngrok túnel activo!")
    print(f"📍 URL pública: {public_url}")
    print(f"{'='*60}\n")
    
    return tunnel

def stop_ngrok():
    """Cierra todos los túneles ngrok activos"""
    ngrok.kill()
    print("Ngrok túnel cerrado")

