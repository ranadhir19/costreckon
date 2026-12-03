"""Audit orchestration: load a request log, run the detectors, and
assemble the report dict.

The honesty contract is enforced here, in the data structure itself:
`measurable_total` is the sum of the four measurable classes only
(cache mass, prefix discount, exact-duplicate bloat, published batch
pricing). The routing class lives in its own `speculative` section
and is never added to the headline.
"""
import json

from . import detectors
from .prices import PriceTable

# Field aliases accepted on input, mapped to the canonical schema
# (id, ts, endpoint, model, prompt, input_tokens, output_tokens,
# session_id, cached_tokens). See docs/INPUT_SCHEMA.md.
ALIASES = {
    "timestamp": "ts",
    "feature": "endpoint",
    "prompt_tokens": "input_tokens",
    "completion_tokens": "output_tokens",
}
REQUIRED = ("id", "ts", "endpoint", "model", "input_tokens", "output_tokens")


def load_log(path):
    """Load a JSONL request log. Returns (rows, problems): rows are
    canonical-schema dicts; problems describes skipped lines."""
    rows, problems = [], []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"line {lineno}: not valid JSON, skipped")
                continue
            row = {ALIASES.get(k, k): v for k, v in raw.items()}
            missing = [k for k in REQUIRED if k not in row]
            if missing:
                problems.append(
                    f"line {lineno}: missing {', '.join(missing)}, skipped")
                continue
            rows.append(row)
    return rows, problems


def audit_rows(rows, table=None):
    """Run all detectors over canonical rows and build the report."""
    table = table or PriceTable()
    by_id = {r["id"]: r for r in rows}
    unpriced = sorted({r["model"] for r in rows if not table.known(r["model"])})

    def price(row):
        c = table.cost(row["model"], row["input_tokens"], row["output_tokens"])
        return c if c is not None else 0.0

    # --- measurable class 1: semantic-cache candidates ---------------
    clusters = detectors.detect_cache_clusters(rows)
    cache_savings = 0.0
    cache_repeats = 0
    for cl in clusters:
        ordered = sorted(cl, key=lambda rid: by_id[rid]["ts"])
        for rid in ordered[1:]:
            cache_savings += price(by_id[rid])
            cache_repeats += 1
    cache = {
        "clusters": clusters,
        "cluster_count": len(clusters),
        "member_requests": sum(len(c) for c in clusters),
        "repeat_requests": cache_repeats,
        "savings": cache_savings,
        "confidence": "measurable",
        "assumption": (
            "every request in a near-duplicate cluster after the first "
            "(by timestamp) could have been served from a semantic "
            "cache; priced at the full cost of the model actually "
            "used. Similarity: IDF-weighted containment >= 0.70 within "
            "numeric-payload pools, medoid-star grouping (validated "
            "design, probe record V3)."),
    }

    # --- measurable class 2: static prefix / prompt-cache discount ---
    pref = detectors.detect_prefix(rows)
    prefix_savings = 0.0
    for v in pref.values():
        rate = table.input_rate(v["model"])
        disc = table.cached_read_discount(v["model"])
        if rate is not None:
            prefix_savings += v["repeat_tokens"] * rate * disc
    prefix = {
        "endpoints": {ep: {"prefix_tokens": v["prefix_tokens"],
                           "count": v["count"],
                           "repeat_tokens": v["repeat_tokens"],
                           "model": v["model"]}
                      for ep, v in pref.items()},
        "repeat_tokens": sum(v["repeat_tokens"] for v in pref.values()),
        "savings": prefix_savings,
        "confidence": "measurable",
        "assumption": (
            "the shared leading prefix is re-sent on every request of "
            "the endpoint; priced at the endpoint's model input rate "
            "times the provider's published cached-read discount."),
    }

    # --- measurable class 3: prompt bloat (exact duplicates) ---------
    bloat = detectors.detect_bloat(rows)
    bloat_savings = 0.0
    for rid, removable in bloat.items():
        rate = table.input_rate(by_id[rid]["model"])
        if rate is not None:
            bloat_savings += removable * rate
    bloat_d = {
        "prompts": bloat,
        "prompt_count": len(bloat),
        "removable_tokens": sum(bloat.values()),
        "savings": bloat_savings,
        "confidence": "measurable",
        "assumption": (
            "only exactly repeated word-blocks (>= 8 words) inside a "
            "prompt are counted, occurrences after the first; priced "
            "at each prompt's model input rate. Nothing here judges "
            "whether non-duplicated text is relevant."),
    }

    # --- measurable class 4: batchable traffic ------------------------
    batch_ids = detectors.detect_batch(rows)
    batch_savings = 0.0
    for rid in batch_ids:
        r = by_id[rid]
        batch_savings += price(r) * table.batch_discount(r["model"])
    batch = {
        "request_ids": batch_ids,
        "request_count": len(batch_ids),
        "savings": batch_savings,
        "confidence": "measurable",
        "assumption": (
            "flagged requests (no session linkage, offline-shaped "
            "endpoint or cron-shaped timing) are deferrable; priced "
            "at the provider's published batch discount on the model "
            "actually used."),
    }

    # --- speculative class: routing (NEVER in the headline) ----------
    routing_ids = detectors.detect_routing(rows, table)
    routing_spec = 0.0
    for rid in routing_ids:
        r = by_id[rid]
        alt = table.cheaper_alternative(r["model"])
        now = table.cost(r["model"], r["input_tokens"], r["output_tokens"])
        cheaper = table.cost(alt, r["input_tokens"], r["output_tokens"])
        if now is not None and cheaper is not None:
            routing_spec += now - cheaper
    routing = {
        "request_ids": routing_ids,
        "request_count": len(routing_ids),
        "speculative_savings": routing_spec,
        "confidence": "speculative",
        "assumption": (
            "flagged requests are simple-profile tasks billed on a "
            "flagship tier; the figure is the price spread to the "
            "named cheaper tier IF that tier matches quality on these "
            "tasks. The audit prices the spread; it cannot prove "
            "parity. Production-realistic routing gains in the "
            "literature run 20-32%, far below benchmark claims — "
            "treat this as an upside to verify, not a saving."),
    }

    measurable_total = (cache["savings"] + prefix["savings"]
                        + bloat_d["savings"] + batch["savings"])
    return {
        "tool": "costreckon",
        "requests": len(rows),
        "models": sorted({r["model"] for r in rows}),
        "price_table": table.describe(),
        "unpriced_models": unpriced,
        "measurable_total": measurable_total,
        "classes": {
            "cache": cache,
            "prefix": prefix,
            "bloat": bloat_d,
            "batch": batch,
        },
        "speculative": {"routing": routing},
        "instrumentation": detectors.detect_instrumentation(rows),
    }


def audit_file(path, table=None):
    rows, problems = load_log(path)
    report = audit_rows(rows, table)
    report["source"] = str(path)
    report["load_problems"] = problems
    return report
