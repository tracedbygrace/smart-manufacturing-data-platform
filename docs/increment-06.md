# Increment 06 — Technical documentation, demonstration and portfolio release

**DS-P01 | PDP-WP2**

## Delivered

- [Technical architecture](architecture.md), [data dictionary](data-dictionary.md), [requirements](requirements.md) and increment-specific runbooks.
- [Project case study](case-study.md), including verified metrics and explicit limitations.
- [Demonstration script, shot list and recording instructions](demo-guide.md).
- [Archived hosted CI acceptance report and evidence register](evidence/README.md).
- [Professional portfolio source repository](https://github.com/tracedbygrace/shidende-portfolio), with an interactive static preview generated from deterministic synthetic data; not a connected Grafana instance.

## Release checkpoints

| ID | Criterion | Evidence/status |
|---|---|---|
| I06-01 | Technical documentation updated and traceable | Repository documents |
| I06-02 | Verified report preserved beyond GitHub artifact expiry | Evidence JSON/XML pinned to tested commit |
| I06-03 | Public-facing case study and reproducible interactive fixture | Portfolio source |
| I06-04 | Actual screenshots captured and approved | Owner capture pending |
| I06-05 | Demonstration recorded and reviewed | Script ready; owner's recording pending |
| I06-06 | GitHub Pages enabled and deployed | [Live portfolio](https://tracedbygrace.github.io/shidende-portfolio/) · [successful deployment](https://github.com/tracedbygrace/shidende-portfolio/actions/runs/52640936547) |
| I06-07 | Portfolio content and links reviewed | Live links and filters checked; owner approval pending |

The validated software baseline is commit 5019a350c1ca43c7dd0563d720b6e2a7fd831d86; documentation-only additions do not change that verification claim. This is a portfolio MVP, not a formal version tag or production release. The source repository remains without an assigned license pending the owner's decision. See the [CI run](https://github.com/tracedbygrace/smart-manufacturing-data-platform/actions/runs/52636591352) for the actual delivery artifact and test run.

## Owner review

Pull the project, record the real interface following the demo guide, approve images and links, then add media to the portfolio. Preserve local artifacts/qa and artifacts/qa-alert separately. Public deployment verified: desktop page loaded, station/outcome filters returned the expected 7 failed and 13 passing QC devices, and a 390px mobile viewport had no horizontal overflow. Actual media and owner approval remain pending.
