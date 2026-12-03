"""Report rendering. The text layout is part of the honesty
contract: the headline is the measurable total only, and the
speculative routing figure appears in its own fenced-off section,
labelled, with its caveat — it is never added to the headline.
"""
import json


def _money(x):
    return f"${x:,.4f}" if x < 10 else f"${x:,.2f}"


def render_text(rep):
    L = []
    L.append(f"costreckon audit — {rep.get('source', '(in-memory)')}")
    L.append(f"requests: {rep['requests']} | models: "
             f"{', '.join(rep['models']) or 'none'}")
    L.append(f"price table: {rep['price_table']}")
    if rep["unpriced_models"]:
        L.append("UNPRICED models (counted, no savings invented): "
                 + ", ".join(rep["unpriced_models"]))
    L.append("")
    L.append("=" * 66)
    L.append(f"HEADLINE — measurable savings identified: "
             f"{_money(rep['measurable_total'])}")
    L.append("Arithmetic on observed traffic at published prices only.")
    L.append("=" * 66)

    c = rep["classes"]["cache"]
    L.append(f"\n1. Semantic-cache candidates — {_money(c['savings'])}")
    L.append(f"   {c['cluster_count']} near-duplicate clusters, "
             f"{c['member_requests']} requests, "
             f"{c['repeat_requests']} repeats a cache would absorb.")
    L.append(f"   Assumption: {c['assumption']}")

    p = rep["classes"]["prefix"]
    L.append(f"\n2. Static prefix / prompt-cache discount — "
             f"{_money(p['savings'])}")
    for ep, v in p["endpoints"].items():
        L.append(f"   {ep}: {v['prefix_tokens']}-word shared prefix x "
                 f"{v['count']} requests = {v['repeat_tokens']} "
                 f"re-billed tokens.")
    if not p["endpoints"]:
        L.append("   none found")
    L.append(f"   Assumption: {p['assumption']}")

    b = rep["classes"]["bloat"]
    L.append(f"\n3. Prompt bloat (exact duplicate blocks) — "
             f"{_money(b['savings'])}")
    L.append(f"   {b['prompt_count']} prompts carry "
             f"{b['removable_tokens']} exactly-duplicated tokens.")
    L.append(f"   Assumption: {b['assumption']}")

    t = rep["classes"]["batch"]
    L.append(f"\n4. Batchable traffic at real-time prices — "
             f"{_money(t['savings'])}")
    L.append(f"   {t['request_count']} deferrable requests billed at "
             f"the synchronous rate.")
    L.append(f"   Assumption: {t['assumption']}")

    r = rep["speculative"]["routing"]
    L.append("\n" + "-" * 66)
    L.append("SPECULATIVE — NOT included in the headline")
    L.append("-" * 66)
    L.append(f"5. Routing — estimated {_money(r['speculative_savings'])} "
             f"IF the cheaper tier matches quality")
    L.append(f"   {r['request_count']} simple-profile requests on "
             f"flagship tiers.")
    L.append(f"   Assumption: {r['assumption']}")

    L.append("\nInstrumentation findings (no savings attached):")
    for f_ in rep["instrumentation"]:
        L.append(f"   - {f_}")
    if rep.get("load_problems"):
        L.append("\nLoad problems:")
        for pr in rep["load_problems"]:
            L.append(f"   - {pr}")
    L.append("\nMethod note: verify mode (`costreckon verify BEFORE "
             "AFTER`) re-audits post-fix logs at the same price table "
             "and reports realised savings per class.")
    return "\n".join(L) + "\n"


def to_json(rep):
    return json.dumps(rep, indent=1, sort_keys=True)
