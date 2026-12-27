"""MQTT QoS 1 publisher; PUBACK confirms broker receipt, not database commit."""
import json
from threading import Event

INPUT_PREFIX = "smdp/production"
OUTCOME_TOPIC = "smdp/ingestion/status"
STATIONS = {"ST-01", "ST-02", "ST-03"}


def topic_for(event):
    station = event.get("station_id")
    if station not in STATIONS:
        raise ValueError("Invalid MQTT station")
    return f"{INPUT_PREFIX}/{station}/events"


def encode_event(event):
    return json.dumps(event, allow_nan=False, separators=(",", ":"))


class MqttPublisher:
    def __init__(self, host="127.0.0.1", port=1883, timeout=10):
        self.host, self.port, self.timeout = host, port, timeout
        self.connected = Event()
        self.connect_error = None
        self.client = None

    def __enter__(self):
        try:
            import paho.mqtt.client as mqtt
        except ModuleNotFoundError as exc:
            raise RuntimeError("paho-mqtt missing; run publisher in the API container or install requirements") from exc
        self.mqtt = mqtt
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)

        def on_connect(client, userdata, flags, reason_code, properties):
            self.connect_error = str(reason_code) if reason_code.is_failure else None
            self.connected.set()

        self.client.on_connect = on_connect
        try:
            self.client.connect(self.host, self.port, keepalive=30)
            self.client.loop_start()
            if not self.connected.wait(self.timeout):
                raise RuntimeError("MQTT CONNACK timeout")
            if self.connect_error:
                raise RuntimeError(f"MQTT connection refused: {self.connect_error}")
        except Exception:
            self.__exit__(None, None, None)
            raise
        return self

    def publish_raw(self, topic, payload):
        info = self.client.publish(topic, payload, qos=1, retain=False)
        if info.rc != self.mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish failed: {info.rc}")
        info.wait_for_publish(timeout=self.timeout)
        if not info.is_published():
            raise RuntimeError("MQTT PUBACK timeout")

    def publish_event(self, event):
        self.publish_raw(topic_for(event), encode_event(event))

    def __exit__(self, *exc):
        if self.client is not None:
            self.client.disconnect()
            self.client.loop_stop()
