# Input schema

costreckon reads JSONL request logs — one JSON object per line —
in the shapes apps already emit. No instrumentation is required
beyond what your app already logs; the more fields you have, the
more classes can run (the report states its coverage honestly).

## Canonical fields

| Field | Type | Required | Used by |
|---|---|---|---|
| `id` | string | yes | all classes (findings cite request ids) |
| `ts` | string (ISO 8601) | yes | cache ordering, batch timing shape |
| `endpoint` | string | yes | prefix (per endpoint), batch (offline tags) |
| `model` | string | yes | pricing, routing |
| `prompt` | string | no | cache, prefix, bloat, routing markers |
| `input_tokens` | int | yes | pricing, candidate caps |
| `output_tokens` | int | yes | pricing, routing profile |
| `session_id` | string or null | no | batch (session linkage) |
| `cached_tokens` | int | no | instrumentation findings |
| `latency_ms` | number | no | instrumentation findings |

## Accepted aliases

`timestamp` → `ts`, `feature` → `endpoint`,
`prompt_tokens` → `input_tokens`, `completion_tokens` →
`output_tokens`. (OpenAI/Anthropic-style exports and most gateway
exports map onto the schema with at most these renames.)

## Reduced-coverage rules

- Rows without `prompt` are excluded from the prompt-dependent
  detectors (cache, prefix, bloat, routing markers) and counted in
  the instrumentation findings — never silently treated as clean.
- Lines that are not valid JSON, or that lack a required field,
  are skipped and listed under "Load problems" in the report.
- Models absent from the price table are reported as **unpriced**:
  their requests are counted, and no savings figure is invented
  for them. Supply your own table with `--prices` (shape:
  `{"name", "date", "models": {model: {"provider",
  "input_per_mtok", "output_per_mtok", "cached_read_discount",
  "batch_discount", "cheaper_alternative"}}}`).

Token convention: prompt lengths in the prefix and bloat detectors
are whitespace-separated words, matching the convention the
detectors were validated under; dollar figures always come from
the log's own `input_tokens`/`output_tokens` counts, never from
re-tokenisation.
