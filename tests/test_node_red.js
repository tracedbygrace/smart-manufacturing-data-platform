// Test the actual exported Function nodes without running Node-RED.
// Runtime MQTT/HTTP wiring still requires live Compose smoke test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const flow = JSON.parse(fs.readFileSync(process.env.SMDP_FLOW_PATH || path.join(__dirname, "../node-red/flows.json"), "utf8"));
const node = name => flow.find(x => x.name === name);
const invoke = (name, msg) => new Function("msg", "Buffer", node(name).func)(msg, Buffer);
const parse = x => JSON.parse(x.payload);
const topic = "smdp/production/ST-01/events";
const event = {event_id:"EVT-20200011", station_id:"ST-01", result:"PASS"};
const good = invoke("Parse JSON & route checks", {topic, payload: JSON.stringify(event)});
assert.equal(good[1], null);
assert.equal(good[0].event_id, event.event_id);
assert.equal(good[0].source_topic, topic);
assert.deepEqual(JSON.parse(good[0].payload), event);
assert.equal(good[0].headers["Content-Type"], "application/json");
const goodBuffer = invoke("Parse JSON & route checks", {topic, payload: Buffer.from(JSON.stringify(event))});
assert.equal(goodBuffer[1], null);
const cases = [
    [topic, "{not-json", "invalid_json"],
    [topic, "[]", "invalid_object"],
    [topic, "{}", "invalid_event_id"],
    [topic, JSON.stringify({...event, station_id:"ST-02"}), "topic_station_mismatch"],
    ["smdp/production/ST-99/events", JSON.stringify(event), "invalid_topic"],
    [topic, "x".repeat(16385), "invalid_payload_size_or_type"]
];
for (const [t,p,reason] of cases) {
    const [forward, rejected] = invoke("Parse JSON & route checks", {topic:t,payload:p});
    assert.equal(forward, null);
    assert.equal(parse(rejected).reason, reason);
    assert.equal(parse(rejected).outcome, "rejected");
}
for (const [status,outcome] of [[201,"created"],[200,"duplicate"],[409,"conflict"],[422,"rejected"],[503,"failed"],["ECONNREFUSED","failed"]]) {
    const result = parse(invoke("Classify API response", {event_id:event.event_id,source_topic:topic,statusCode:status}));
    assert.equal(result.outcome, outcome);
    assert.equal(result.event_id, event.event_id);
}
const failure = parse(invoke("Report transport failure", {event_id:event.event_id,source_topic:topic}));
assert.equal(failure.outcome, "failed");
assert.equal(failure.reason, "http_request_error");
// Validate all wires and configuration references refer to exported nodes.
const ids = new Set(flow.map(x => x.id));
assert.equal(ids.size, flow.length);
for (const n of flow) {
    for (const id of (n.wires || []).flat()) assert.ok(ids.has(id));
    if (n.type === "mqtt in" || n.type === "mqtt out") assert.ok(ids.has(n.broker));
    for (const id of n.scope || []) assert.ok(ids.has(id));
}
assert.equal(node("POST /events").url,"http://api:8000/events");
console.log("PASS: Node-RED function routing, six rejection cases, six HTTP outcomes, transport failure, and flow references.");
