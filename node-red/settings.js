// Local development only; editor is mapped to loopback by Compose.
module.exports = {
    uiPort: 1880,
    flowFile: "flows.json",
    flowFilePretty: true,
    credentialSecret: false,
    httpRequestTimeout: 10000,
    logging: { console: { level: "info", metrics: false, audit: false } }
};
