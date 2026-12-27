# Eclipse Mosquitto

Local development MQTT broker. It accepts anonymous connections on port 1883 inside the Docker network and is mapped only to host loopback. Persistence and TLS are intentionally disabled for the synthetic demo. Do not deploy publicly.

| Topic | QoS | Purpose |
| --- | --- | --- |
| smdp/production/ST-01/events | 1 | Assembly events |
| smdp/production/ST-02/events | 1 | Functional testing events |
| smdp/production/ST-03/events | 1 | Quality control events |
| smdp/ingestion/status | 1 | Structured Node-RED ingestion outcomes |
| smdp/health | 1 | Broker healthcheck (not manufacturing data) |

Event and status messages are not retained. PUBACK confirms broker receipt only, not a database write.
