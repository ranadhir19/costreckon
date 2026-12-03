"""The five waste-class detectors, plus instrumentation findings.

Every detector is deterministic, standard-library only, and offline.
The cache detector is the design validated by the frozen-bar probe
(probe record V3, 2026-12-03): IDF-weighted containment similarity
with medoid-star grouping. The other detectors are the probe's,
generalised only in that prices come from the price table per model
instead of one hard-coded flagship; on the probe fixtures (all
flagship-priced) the numbers are identical to the probe's.
"""
import math
import re
from collections import Counter, defaultdict

# ------------------------------------------------------------ text handling
def norm_words(text):
    return re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()


def _num_sig(text):
    """Numeric-payload signature: the multiset of numeric tokens.
    Two prompts are candidate duplicates only if their signatures are
    identical — requests that differ in a payload number (shard,
    order, item id) are different requests, and a cache must never
    serve one for another."""
    return tuple(sorted(t for t in norm_words(text)
                        if any(ch.isdigit() for ch in t)))


# ------------------------------------------------- 1. semantic-cache class
CACHE_LINK_THRESHOLD = 0.70   # frozen in the probe design record (V3)
CACHE_CANDIDATE_MAX_INPUT = 120


def detect_cache_clusters(rows, threshold=CACHE_LINK_THRESHOLD):
    """Cluster near-duplicate prompts with IDF-weighted containment
    and medoid-star grouping.

    Similarity: within each numeric-signature comparison pool, words
    are weighted by idf = ln(N/df) computed over the pool, so
    vocabulary that is constant across the pool (greetings, wrappers,
    question frames) carries almost no weight and topic words carry
    the signal. sim(A, B) is the shared weight over the smaller
    prompt's total weight (containment — invariant to additive
    wrappers on the longer form).

    Grouping: clusters are stars around a medoid. Membership is
    decided by similarity to the medoid only — there is no transitive
    chaining, so one bridge pair cannot merge two families.
    """
    cand = [r for r in rows
            if r.get("prompt") and r["input_tokens"] <= CACHE_CANDIDATE_MAX_INPUT]
    wset = {r["id"]: set(norm_words(r["prompt"])) for r in cand}
    pools = defaultdict(list)
    for r in cand:
        pools[_num_sig(r["prompt"])].append(r)

    clusters = []
    for sig in sorted(pools):
        pool = pools[sig]
        n = len(pool)
        if n < 2:
            continue
        df = Counter()
        for r in pool:
            for w in wset[r["id"]]:
                df[w] += 1
        idf = {w: math.log(n / c) for w, c in df.items()}
        mass = {r["id"]: sum(idf[w] for w in wset[r["id"]]) for r in pool}

        def sim(a_id, b_id):
            a, b = wset[a_id], wset[b_id]
            denom = min(mass[a_id], mass[b_id])
            if denom == 0:
                # Degenerate pool: every word of the shorter prompt is
                # pool-constant. Fall back to unweighted containment
                # so an exact duplicate still scores 1.0.
                if not a or not b:
                    return 0.0
                return len(a & b) / min(len(a), len(b))
            return sum(idf[w] for w in a & b) / denom

        ids = [r["id"] for r in pool]
        links = {rid: set() for rid in ids}
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if sim(ids[i], ids[j]) >= threshold:
                    links[ids[i]].add(ids[j])
                    links[ids[j]].add(ids[i])
        # Medoid candidates: degree desc, timestamp asc, id asc.
        ts_of = {r["id"]: r["ts"] for r in pool}
        order = sorted(ids, key=lambda rid: (-len(links[rid]), ts_of[rid], rid))
        assigned, aside = set(), set()
        for c in order:
            if c in assigned or c in aside:
                continue
            star = {c} | {x for x in links[c]
                          if x not in assigned and x not in aside}
            if len(star) >= 2:
                clusters.append(sorted(star))
                assigned |= star
            else:
                aside.add(c)
    return clusters


# --------------------------------------- 2. static-prefix / cache discount
PREFIX_MIN_WORDS = 200
PREFIX_MIN_COUNT = 5


def detect_prefix(rows, min_len=PREFIX_MIN_WORDS, min_count=PREFIX_MIN_COUNT):
    """Per endpoint, the longest common leading word-run shared by
    every request, when it is long and the endpoint is busy enough.
    Those tokens are re-sent — and re-billed at full price — on every
    request after the first, although every major provider discounts
    cached-prefix reads. Returns {endpoint: {prefix_tokens, count,
    repeat_tokens, ids, model}}."""
    by_ep = defaultdict(list)
    for r in rows:
        if r.get("prompt"):
            by_ep[r["endpoint"]].append(r)
    findings = {}
    for ep, rs in by_ep.items():
        if len(rs) < min_count:
            continue
        toks = [r["prompt"].split() for r in rs]
        common = 0
        for tup in zip(*toks):
            if all(t == tup[0] for t in tup):
                common += 1
            else:
                break
        if common >= min_len:
            findings[ep] = {"prefix_tokens": common, "count": len(rs),
                            "repeat_tokens": (len(rs) - 1) * common,
                            "ids": [r["id"] for r in rs],
                            "model": rs[0]["model"]}
    return findings


# ------------------------------------------------------------ 3. prompt bloat
BLOAT_MIN_BLOCK = 8
BLOAT_MAX_INPUT = 500


def detect_bloat(rows, min_block=BLOAT_MIN_BLOCK):
    """Exact repeated word-blocks (>= min_block words) inside one
    prompt; removable mass = tokens of occurrences after the first.
    Only structurally removable mass is counted — nothing here judges
    whether text is 'relevant'. Prompts over BLOAT_MAX_INPUT tokens
    are long static-prefix traffic, owned by the prefix detector."""
    out = {}
    for r in rows:
        if not r.get("prompt") or r["input_tokens"] > BLOAT_MAX_INPUT:
            continue
        w = norm_words(r["prompt"])
        n = len(w)
        grams = {}
        for i in range(n - min_block + 1):
            g = " ".join(w[i:i + min_block])
            grams.setdefault(g, []).append(i)
        covered = [False] * n
        removable = 0
        for g, starts in grams.items():
            if len(starts) < 2:
                continue
            for s in starts[1:]:
                first = starts[0]
                L = min_block
                while (s + L < n and first + L < n and w[s + L] == w[first + L]
                       and not covered[s + L]):
                    L += 1
                for k in range(s, min(s + L, n)):
                    if not covered[k]:
                        covered[k] = True
                        removable += 1
        if removable >= min_block:
            out[r["id"]] = removable
    return out


# ------------------------------------------------------- 4. batchable traffic
OFFLINE_TAGS = ("nightly", "batch", "job", "digest", "summarize_all",
                "reindex", "evaluate")


def detect_batch(rows):
    """Non-interactive request patterns: no user-session linkage,
    plus an offline-shaped endpoint tag or a cron-shaped timestamp
    (on the minute, at second 00:00 of the logged minute field).
    Deferrable work like this is priced by every major provider at a
    published batch discount — paying the synchronous rate for it is
    a pure overpayment."""
    flagged = []
    for r in rows:
        if r.get("session_id"):
            continue
        ep = r["endpoint"].lower()
        cron_shaped = r["ts"][14:19] == "00:00"
        if any(t in ep for t in OFFLINE_TAGS) or cron_shaped:
            flagged.append(r["id"])
    return flagged


# ------------------------------------------------------------- 5. routing
REASONING_MARKERS = ("step by step", "first,", "second,", "finally",
                     "prove", "derive", "analyse", "analyze",
                     "multi part", "constraints")
ROUTING_MAX_INPUT = 150
ROUTING_MAX_OUTPUT = 100


def detect_routing(rows, table):
    """Flagship-tier requests whose profile matches simple tasks:
    short input, short output, no reasoning markers. The audit prices
    the spread against the tier named as the model's cheaper
    alternative in the price table — it cannot prove the cheaper tier
    matches quality on these tasks, so this class is always reported
    as speculative and never enters the headline total."""
    flagged = []
    for r in rows:
        if not table.cheaper_alternative(r["model"]):
            continue
        if not r.get("prompt"):
            # Token counts alone cannot exclude reasoning markers;
            # such rows are not flagged (reduced-coverage honesty).
            continue
        text = r["prompt"].lower()
        has_marker = any(m in text for m in REASONING_MARKERS)
        if (r["input_tokens"] < ROUTING_MAX_INPUT
                and r["output_tokens"] < ROUTING_MAX_OUTPUT
                and not has_marker):
            flagged.append(r["id"])
    return flagged


# ------------------------------------------- instrumentation findings (no $)
def detect_instrumentation(rows):
    """The precondition class: can this app's spend be audited at all
    next month? Findings carry no savings figure — they state what
    the logs do and do not record."""
    findings = []
    n = len(rows)
    if n == 0:
        return ["log is empty — nothing to audit"]
    def frac(pred):
        return sum(1 for r in rows if pred(r)) / n
    if frac(lambda r: r.get("prompt")) < 1.0:
        findings.append(
            f"{n - sum(1 for r in rows if r.get('prompt'))} of {n} rows "
            "carry no prompt text — prompt-dependent classes (cache, "
            "prefix, bloat, routing markers) ran at reduced coverage "
            "on those rows")
    if frac(lambda r: r.get("session_id")) == 0:
        findings.append(
            "no row carries a session id — interactive vs deferrable "
            "traffic can only be separated by endpoint/timing shape")
    if all("cached_tokens" not in r for r in rows):
        findings.append(
            "no cached_tokens field anywhere — provider prompt-cache "
            "reads, if any happen, are invisible in these logs")
    elif all(not r.get("cached_tokens") for r in rows):
        findings.append(
            "cached_tokens is recorded but zero on every row — no "
            "provider prompt-cache reads are being claimed")
    if all("latency_ms" not in r for r in rows):
        findings.append(
            "no latency field — interactive urgency (the usual reason "
            "given for flagship models and sync rates) cannot be "
            "checked against these logs")
    models = {r["model"] for r in rows}
    findings.append(
        f"{n} requests across {len(models)} model(s): "
        + ", ".join(sorted(models)))
    return findings
