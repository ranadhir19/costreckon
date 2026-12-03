# Probe fixtures — provenance

`waste_log.jsonl`, `clean_log.jsonl` and `manifest.json` are
byte-identical copies of the validation probe's frozen artefacts
(generated 2026-12-03 to a written manifest before any detector ran;
the manifest carries the planted ground truth: 40 near-duplicate
clusters, routing simple/complex sets, bloat mass, batchable and
interactive sets, and ground-truth savings at the frozen price
table).

SHA-256:
- waste_log.jsonl — 6d9dffebf36cd5f98f58b4bca3141436c3770568ccd9158adc5d952673b6c63b
- clean_log.jsonl — 68ffa133f4497e7e666474193e8f719d61c616e420c3c58c4dab40bb3eb3d075
- manifest.json — e2dce0a8bd6dbe4267a060e977ba04071e72aac80248d38c8338b34fe3a2611f

`tests/test_probe_regression.py` scores the production tool against
the manifest at the probe's frozen bar. Do not edit these files: a
changed fixture invalidates the regression claim. The token
convention is whitespace-separated words (manifest:
`token_convention`).
