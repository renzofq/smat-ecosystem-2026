import paho.mqtt.client as mqtt
import requests
import json
import sys
import time
import os

# CONFIGURACIÓN DEL ENTORNO SMAT
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC = "fisi/smat/estaciones/+/lecturas"
# Extrae la url del entorno, sino usa el localhost
API_URL = os.environ.get("API_URL", "http://localhost:8000/lecturas")
JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbl9zbWF0IiwiZXhwIjoxNzgxMTA3MjAxfQ.EDMu1isGYLlQvCsCGKg6adnisrbe2GwiCLh048qG98A"

DEADBAND_PORCENTAJE = 0.05   # 5% de variación mínima para disparar POST
HEARTBEAT_SEGUNDOS  = 60     # Reporte mínimo de vida: forzar POST cada 60s

# Caché local: { estacion_id: { "ultimo_valor": float, "ultimo_envio": timestamp } }
cache_estaciones = {}


def debe_enviar(estacion_id: int, nuevo_valor: float) -> tuple[bool, str]:
    ahora = time.time()

    # Primera lectura de esta estación
    if estacion_id not in cache_estaciones:
        return True, "PRIMERA_LECTURA"

    estado = cache_estaciones[estacion_id]
    ultimo_valor = estado["ultimo_valor"]
    tiempo_desde_ultimo_envio = ahora - estado["ultimo_envio"]

    # Heartbeat
    if tiempo_desde_ultimo_envio >= HEARTBEAT_SEGUNDOS:
        return True, f"HEARTBEAT ({tiempo_desde_ultimo_envio:.1f}s sin reporte)"
    
    # Cambio supera el umbral del 5%
    if ultimo_valor != 0:
        variacion = abs(nuevo_valor - ultimo_valor) / abs(ultimo_valor)
    else:
        variacion = abs(nuevo_valor)

    if variacion > DEADBAND_PORCENTAJE:
        return True, f"CAMBIO_SIGNIFICATIVO ({variacion * 100:.2f}% > {DEADBAND_PORCENTAJE * 100:.0f}%)"

    # Filtrado — el dato es redundante
    return False, f"FILTRADO (Δ={variacion * 100:.2f}%, {tiempo_desde_ultimo_envio:.1f}s desde último envío)"

def actualizar_cache(estacion_id: int, valor: float):
    """Actualiza la caché local tras un envío exitoso."""
    cache_estaciones[estacion_id] = {
        "ultimo_valor": valor,
        "ultimo_envio": time.time()
    }

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("🟢 Conectado exitosamente al Broker MQTT")
        client.subscribe(MQTT_TOPIC)
        print(f"📡 Escuchando transmisiones en el tópico: {MQTT_TOPIC}")
        print(f"⚙️  Deadband Filter activo → Umbral: {DEADBAND_PORCENTAJE*100:.0f}% | Heartbeat: {HEARTBEAT_SEGUNDOS}s\n")
    else:
        print(f"🔴 Error de conexión al Broker. Código de retorno: {rc}")
        sys.exit(1)

def on_message(client, userdata, msg):
    try:
        # Decodificar payload MQTT
        payload_raw = msg.payload.decode("utf-8")
        data_json = json.loads(payload_raw)

        # Extraer estacion_id
        topic_parts = msg.topic.split('/')
        estacion_id = int(topic_parts[3])
        nuevo_valor = float(data_json["valor"])

        print(f"📩 [Estación {estacion_id}] Telemetría recibida → valor={nuevo_valor} cm")

        # Evaluar el Deadband Filter
        enviar, motivo = debe_enviar(estacion_id, nuevo_valor)

        if not enviar:
            print(f"   🚫 POST bloqueado — {motivo}\n")
            return
        print(f"   ✅ POST autorizado — {motivo}")

        api_payload = {
            "valor": nuevo_valor,
            "estacion_id": estacion_id
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {JWT_TOKEN}"
        }

        response = requests.post(API_URL, json=api_payload, headers=headers)

        if response.status_code in (200, 201):
            # Actualizar caché
            actualizar_cache(estacion_id, nuevo_valor)
            print(f"   💾 [DB Sincronizada] {nuevo_valor} cm guardado para Estación {estacion_id}.\n")
        else:
            print(f"   ⚠️  [Fallo de Ingesta] Código: {response.status_code} - {response.text}\n")

    except KeyError as e:
        print(f"❌ Error de esquema: Falta la llave {e} en el payload MQTT.")
    except ValueError:
        print("❌ Error de casteo: El valor o el ID de la estación no son numéricos.")
    except Exception as e:
        print(f"❌ Error crítico en el Bridge: {e}")

bridge_client = mqtt.Client()
bridge_client.on_connect = on_connect
bridge_client.on_message = on_message

try:
    print("🚀 Inicializando el Bridge de Acoplamiento SMAT...")
    bridge_client.connect(MQTT_BROKER, MQTT_PORT, 60)
    bridge_client.loop_forever()
except KeyboardInterrupt:
    print("\n🛑 Bridge detenido por el administrador.")