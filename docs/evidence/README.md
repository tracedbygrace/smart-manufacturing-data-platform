# Verification evidence

## Hosted acceptance baseline

- Run: [GitHub Actions Run #3](https://github.com/tracedbygrace/smart-manufacturing-data-platform/actions/runs/52636591352)
- Tested commit: [5019a350c1ca43c7dd0563d720b6e2a7fd831d86](https://github.com/tracedbygrace/smart-manufacturing-data-platform/commit/5019a350c1ca43c7dd0563d720b6e2a7fd831d86).
- Completed on 29 December 2026 UTC (30 December in Germany).
- [Original JSON acceptance report](ci-run-52636591352-acceptance.json) and [original JUnit XML report](ci-run-52636591352-acceptance.xml) copied from the uploaded QA artifact. Only these structured reports are archived here; raw runtime logs and secrets are deliberately excluded.
- Run result: success, 12/12 acceptance stages, 31 Python regression tests, Node-RED function checks, 14 Grafana panel queries, live alert firing/recovery and delivery artifact upload.
- Artifact links on the run are time-limited (14-day retention). These two committed reports survive expiry.
- Delivery candidate: source ZIP, tested API image, manifest and SHA-256 checksums. No production deployment.

## Local user verification

The repository owner reported QA-01 through QA-11 passed on Windows and subsequently provided the separate QA-12 JSON result: status passed, synthetic batch base 544539, completed 2026-12-29T23:32:23.154906+00:00, duration 160.24 seconds. The complete local report files were not uploaded and are not represented here as independently retrieved evidence.

## Visual evidence checklist

Actual screenshots and recordings must be captured on the owner's working system. Do not substitute illustrative previews for real Grafana or Node-RED captures.

| File (suggested) | Capture |
|---|---|
| grafana-overview.png | Smart Manufacturing Monitor, selected synthetic batch and date range visible |
| node-red-flow.png | Entire configured flow, MQTT connected status, HTTP routing |
| swagger-trace.png | Successful device trace response with synthetic ID |
| grafana-alert-firing.png | Healthy firing QC alert; threshold and evaluation visible |
| grafana-alert-recovered.png | Healthy inactive QC alert after recovery |
| ci-success.png | Run #3 summary showing green full integration run and artifacts |

Before sharing, remove credentials, connection strings, secret environment values, account/session details and unrelated windows. Keep the synthetic batch ID, date range and dashboard labels visible. Store only approved media in the portfolio repo. No screenshots or recordings are claimed as already captured.
