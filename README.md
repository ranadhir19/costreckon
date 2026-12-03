# costreckon

**An offline auditor for LLM application spend.** Hand costreckon
the request logs your app already produces, and it tells you — per
waste class, in dollars, with the evidence and the assumption behind
every figure — how much of the bill was avoidable:

1. **Semantic-cache candidates** — near-duplicate requests a cache
   would have absorbed, clustered by an embedding-free detector
   (IDF-weighted containment + medoid-star grouping; no API calls).
2. **Static-prefix waste** — long shared system prompts re-sent and
   re-billed at full price instead of the provider's published
   cached-read discount.
3. **Prompt bloat** — exactly duplicated blocks inside prompts,
   counted token for token.
4. **Batchable traffic** — deferrable, non-interactive work billed
   at real-time rates instead of the published batch rate (50% at
   every major provider).
5. **Routing waste** — simple-profile tasks billed on flagship
   tiers. Reported as a **speculative** estimate, fenced off from
   the headline (see the honesty contract below).

Plus instrumentation findings: what your logs fail to record, which
is why the waste was invisible.

Why this exists: LLM spend is metered per token and set by code
decisions made by people who rarely see the bill. Menlo Ventures'
*2026 State of Enterprise AI* reports average enterprise AI spend
grew 4.7× year over year against a 1.9× plan; McKinsey's Enterprise
AI FinOps survey reports 93% of organisations over budget. Gateways
and dashboards meter traffic *going forward*; costreckon is the
missing retrospective: it audits the traffic that already happened,
prices each fix, and — in verify mode — re-audits after you fix it
and reports the savings you actually realised.

## The honesty contract

Every figure in a costreckon report is one of two kinds, and the
report never mixes them:

- **Measurable** — arithmetic on observed traffic at published
  prices: cache-cluster mass × model price; static-prefix tokens ×
  the published cached-read discount; exact-duplicate tokens ×
  input price; batchable requests × the published batch rate.
  **The headline is the sum of measurable figures only.**
- **Speculative** — routing savings depend on the cheaper tier
  actually matching quality on your tasks; the audit can price the
  spread but cannot prove parity. Routing is reported separately,
  labelled, with its caveat — production-realistic routing gains in
  the literature run 20–32% (LLMRouterBench), far below the 85%+
  benchmark claims. It is never summed into the headline.

Models missing from the price table are counted and reported as
unpriced; no figure is invented for them. Every finding states the
requests counted, the price table used (provider list prices,
dated), and the assumption that converts detection into dollars.

## Install

No dependencies — Python 3.9+ standard library only. No network
access at audit time; your logs never leave your machine.

```bash
git clone https://github.com/ranadhir19/costreckon.git
cd costreckon
python3 -m costreckon audit your_log.jsonl
```

Or install the package to get the `costreckon` command:

```bash
pip install .
costreckon audit your_log.jsonl
```

## Usage

Audit one log (JSONL, one request per line — schema in
[docs/INPUT_SCHEMA.md](docs/INPUT_SCHEMA.md)):

```bash
python3 -m costreckon audit examples/sample_log.jsonl
```

```
costreckon audit — examples/sample_log.jsonl
requests: 10 | models: gpt-4o, gpt-4o-mini
price table: OpenAI published list prices, dated 2026-12-03

==================================================================
HEADLINE — measurable savings identified: $0.0053
Arithmetic on observed traffic at published prices only.
==================================================================

1. Semantic-cache candidates — $0.0031
   3 near-duplicate clusters, 7 requests, 4 repeats a cache would absorb.
...
------------------------------------------------------------------
SPECULATIVE — NOT included in the headline
------------------------------------------------------------------
5. Routing — estimated $0.0018 IF the cheaper tier matches quality
```

Machine-readable output: `--format json`. A different price table:
`--prices my_prices.json` (same shape as the built-in one — see
`costreckon/prices.py`).

Verify a fix — audit before/after logs at the same price table and
diff them, per class, with regression flags:

```bash
python3 -m costreckon verify before.jsonl after.jsonl
```

## Validation

The detectors were not tuned until they looked right; they were
scored once each against a **frozen bar** on synthetic fixtures with
planted waste and known ground-truth savings (900-request waste log,
200-request clean control; fixtures and manifest ship in
`tests/fixtures/`). Two cache-detector designs failed the bar in
opposite directions — plain shingle similarity under-merged
paraphrases (recall 0.644 vs the 0.85 bar); unweighted containment
over-merged them through a shared greeting wrapper (savings error
+31.9% vs the ±30% cap). The shipped design — IDF-weighted
containment with medoid-star grouping — passed all 12 checks:
recall 1.000, precision 1.000, 40 clusters detected for 40 planted,
cache savings exact to the cent, total measurable-savings error
0.06%, zero findings on the clean log. The other four classes
passed at the same bar in all three probes. `tests/
test_probe_regression.py` re-scores the production tool against
the fixtures at the unchanged bar, so the claim stays tested.

Honest limit: the planted families are template-generated variants
of canonical bases — the shape the medoid model assumes. Real
support traffic is messier; treat the fixture result as evidence
about the method, not a guarantee about your log.

## Development

```bash
python3 validate.py   # tests + CLI smoke + honesty invariants +
                      # publication-artefact and reference scans
```

## License

MIT — see [LICENSE](LICENSE). Compliance record:
[COMPLIANCE.md](COMPLIANCE.md). Name check:
[NAME_CHECK.md](NAME_CHECK.md).
