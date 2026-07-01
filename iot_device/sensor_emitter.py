import requests
import time
import random

# CONFIGURACIÓN
API_URL = "http://localhost:8000/lecturas"
ESTACION_ID = 1 
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJob2xhIiwiZXhwIjoxNzc5OTAxNjM5fQ.Mb4iMIFscULWGzQ-0Gxcs9yEl4yy3mYzUv9zDFIE8WE" 

def leer_sensor_emulado():
    return round(random.uniform(10.5, 85.0), 2)

def enviar_telemetria():
    print(f"--- Iniciando Emisor IoT Inteligente para Estación {ESTACION_ID} ---")
    
    while True:
        valor = leer_sensor_emulado()
        payload = {
            "valor": valor,
            "estacion_id": ESTACION_ID
        }
        headers = {
            "Authorization": f"Bearer {TOKEN}"
        }

        es_alerta = valor > 70.0
        if es_alerta:
            print(f"\n[ALERTA] Umbral de inundación superado: {valor} cm!")
        else:
            print(f"\n[INFO] Estado del río normal: {valor} cm.")

        # Envio de los datos al backend de FastAPI
        try:
            response = requests.post(API_URL, json=payload, headers=headers)
            if response.status_code == 201:
                print(f"[OK] Lectura registrada en el servidor.")
            else:
                print(f"[ERROR] Servidor rechazó el dato. Código: {response.status_code}")
        except Exception as e:
            print(f"[CRÍTICO] Error de comunicación con la API: {e}")

        if es_alerta:
            print("[MODO DE EMERGENCIA] Próxima lectura en 2 segundos...")
            time.sleep(2)
        else:
            print("[MODO ESTÁNDAR] Próxima lectura en 10 segundos...")
            time.sleep(10)

if __name__ == "__main__":
    enviar_telemetria()