import http.client
import json
import pprint
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

apiKey = os.getenv('API_KEY')
idDeuda = os.getenv('DEFAULT_DEBT_ID')
notificarAlWebhook = os.getenv('DEFAULT_NOTIFY_WEBHOOK')
host = os.getenv('API_HOST')
api_path = os.getenv('API_PATH')
path = f"{api_path}/{idDeuda}"
headers = {"apikey": apiKey, "x-should-notify": notificarAlWebhook}
 
conn = http.client.HTTPSConnection(host)
conn.request("DELETE", path , "", headers)
data = conn.getresponse().read().decode("utf-8")
 
response = json.JSONDecoder().decode(data)
 
pp = pprint.PrettyPrinter(indent=2)
if "debt" in response:
    debt=response["debt"]
    print("Deuda borrada")
    print("Detalles:")
    pp.pprint(response["debt"])
else:
    print("# Error")
    if "meta" in response:
        pp.pprint(response["meta"])