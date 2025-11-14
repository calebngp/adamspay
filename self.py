import http.client
import json
import pprint
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

apiKey = os.getenv('API_KEY')
host = os.getenv('API_HOST')
path = "/api/v1/self"
headers = {"apikey": apiKey}
 
conn = http.client.HTTPSConnection(host)
conn.request("GET", path , "", headers)
data = conn.getresponse().read().decode("utf-8")
 
response = json.JSONDecoder().decode(data)
 
pp = pprint.PrettyPrinter(indent=2)
if "app" in response:
	print("Informacion de la APP")
	pp.pprint(response["app"])
else:
	print("# Error")
	if "meta" in response:
		pp.pprint(response["meta"])