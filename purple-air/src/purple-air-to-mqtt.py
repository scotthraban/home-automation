import os
import sys
import traceback
import json
import time
import datetime
from importlib.metadata import version
import requests
import aqi
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

CONNECTED = False
DEBUG = False

def onConnect(client, userdata, flags, reason_code, properties):
    global CONNECTED
    CONNECTED = reason_code == 0


def fetch(group_id):
    api_key = os.getenv("PURPLE_AIR_API_KEY")

    r = requests.get(
        "https://api.purpleair.com/v1/groups/{}/members".format(group_id),
        params = { "fields" : "name,pm2.5,temperature,humidity,last_seen" },
        headers = { "X-API-Key" : api_key },
        timeout = 5)

    r.raise_for_status()

    response = json.loads(r.text)
    fields = response["fields"]
    datas = response["data"]

    paData = []
    for data in datas:
        paId = data[fields.index("sensor_index")]
        paName = data[fields.index("name")]
        paLabel = data[fields.index("name")].replace(" ", "_").replace("/", "_").replace("-", "_").replace("(", "").replace(")", "")
        pm25 = data[fields.index("pm2.5")]
        paAqi = float(aqi.to_iaqi(aqi.POLLUTANT_PM25, pm25, algo=aqi.ALGO_EPA)) if pm25 is not None else None
        paTemp = float(data[fields.index("temperature")]) if data[fields.index("temperature")] is not None else None
        paHumidity = float(data[fields.index("humidity")]) if data[fields.index("humidity")] is not None else None
        paData.append((paId, paName, paLabel, paAqi, paTemp, paHumidity))
        if DEBUG or datetime.datetime.timestamp(datetime.datetime.now()) - data[fields.index("last_seen")] > 86400:
            print("Sensor id {} last seen at {}"
                .format(paId, datetime.datetime.fromtimestamp(data[fields.index("last_seen")])))

    return paData


def publishMeasurement(client, id, name, label, type, capitalizedType, unit, value):

    topic_id = label + "_" + type.capitalize()

    config_topic = "homeassistant/sensor/" + topic_id + "/config"

    state_topic = "openhab/in/" + topic_id + "/state"

    availability_topic = "openhab/in/" + topic_id + "/status"

    config = { "name": name + " " + capitalizedType,
               "state_topic": state_topic,
               "availability_topic": availability_topic,
               "unique_id": "pa_" + str(id) + "_" + type,
               "device_class": type,
               "expire_after" : 3600
             }
    if (unit):
        config["unit_of_measurement"] = unit

    if (DEBUG):
        print(id, label, "config", config_topic, json.dumps(config))
    else:
        info = client.publish(config_topic, json.dumps(config), retain = True)
        info.wait_for_publish()

    if (DEBUG):
        print(id, label, "status", availability_topic, "online")
    else:
        info = client.publish(availability_topic, "online")
        info.wait_for_publish()

    if (DEBUG):
        print(id, label, "state", state_topic, value)
    else:
        info = client.publish(state_topic, value)
        info.wait_for_publish()


def publish(client, data):
    paId, paName, paLabel, paAqi, paTemp, paHumidity = data

    if (paAqi):
        publishMeasurement(client, paId, paName, paLabel, "aqi", "AQI", None, paAqi)
    else:
        print("No aqi value from " + paName)

    if (paTemp):
        publishMeasurement(client, paId, paName, paLabel, "temperature", "Temperature", "°F", paTemp)
    else:
        print("No temperature value from " + paName)

    if (paHumidity):
        publishMeasurement(client, paId, paName, paLabel, "humidity", "Humidity", "%", paHumidity)
    else:
        print("No humidity value from " + paName)


def fetchAndPublish(client, group_id):
    try:
        try:
            datas = fetch(group_id)
        except requests.ConnectTimeout:
            # Retry, but after a pause, to give the server or network a chance to recover
            time.sleep(float(os.getenv("PURPLE_AIR_CONNECTION_RETRY_INTERVAL", "5.0")))
            print("Timeout error for group id " + group_id + ", retrying...")
            datas = fetch(group_id)

        for data in datas:
            publish(client, data)
    except:
        print("Error for group id " + group_id)
        raise


def fetchAndPublishAll(client):
    f = open("etc/ids.json", "r")
    group_ids = json.loads(f.read())
    f.close()

    for group_id in group_ids:
        fetchAndPublish(client, group_id)

try:
    print("Package versions:")
    print(f"requests: {version('requests')}")
    print(f"python-aqi: {version('python-aqi')}")
    print(f"paho-mqtt: {version('paho-mqtt')}")

    if (os.getenv("DEBUG")):
        DEBUG = True

    client = None
    if not DEBUG:
        client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id="purple-air-to-openhab",
        )
        client.username_pw_set(os.getenv("PURPLE_AIR_MQTT_USERNAME"), os.getenv("PURPLE_AIR_MQTT_PASSWORD"))

        client.on_connect = onConnect

        client.connect("mosquitto")

        client.loop_start()

        start = time.mktime(time.localtime())

        while not CONNECTED and (time.mktime(time.localtime()) - start) < 10.0:
            time.sleep(0.250)

    fetchAndPublishAll(client)

    if not DEBUG:
        client.loop_stop()
        client.disconnect()
except:
    traceback.print_exc()
    sys.exit(-1)

sys.exit(0)