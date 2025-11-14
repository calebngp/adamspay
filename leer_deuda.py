import http.client
import json
import pprint
import datetime
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

apiKey = os.getenv('API_KEY')
idDeuda = os.getenv('DEFAULT_DEBT_ID')
host = os.getenv('API_HOST')
api_path = os.getenv('API_PATH')
path = f"{api_path}/{idDeuda}"
headers = {"apikey": apiKey}
 
conn = http.client.HTTPSConnection(host)
conn.request("GET", path , "", headers)
data = conn.getresponse().read().decode("utf-8")
 
response = json.JSONDecoder().decode(data)
 
pp = pprint.PrettyPrinter(indent=2)
if "debt" in response:
    debt=response["debt"]
    payUrl = debt["payUrl"]
    label = debt["label"]
    objStatus = debt["objStatus"]["status"]
    payStatus = debt["payStatus"]["status"]
    isPaid = payStatus == "paid"
    isActive = objStatus == "active" or objStatus == "alert" or objStatus == "success"
 
    print("Deuda encontrada, URL=" + payUrl)
    print("Concepto: " + label)
    print("Activa: " + ("Si" if isActive else "No"))
    if isPaid:
        date = datetime.datetime.fromisoformat(debt["payStatus"]["time"])
        payText = "Si, en fecha " + date.ctime()
    else:
        payText = "No"
    print("Pagada: " + payText)
 
 
else:
    print("# Error")
    if "meta" in response:
        pp.pprint(response["meta"])