"""Verification mode: audit a before log and an after log at the
same price table and diff the two audits — per-class waste before
and after, realised savings, and regression flags (a class whose
waste grew, or whose clusters moved rather than shrank).
"""
from .audit import audit_rows, load_log

_CLASSES = ("cache", "prefix", "bloat", "batch")


def _class_mass(rep, cls):
    c = rep["classes"][cls]
    if cls == "cache":
        return c["repeat_requests"]
    if cls == "prefix":
        return c["repeat_tokens"]
    if cls == "bloat":
        return c["removable_tokens"]
    return c["request_count"]


def verify_files(before_path, after_path, table=None):
    brows, bp = load_log(before_path)
    arows, ap = load_log(after_path)
    before = audit_rows(brows, table)
    after = audit_rows(arows, table)
    classes = {}
    regressions = []
    for cls in _CLASSES:
        bm, am = _class_mass(before, cls), _class_mass(after, cls)
        bs = before["classes"][cls]["savings"]
        asv = after["classes"][cls]["savings"]
        classes[cls] = {"mass_before": bm, "mass_after": am,
                        "savings_before": bs, "savings_after": asv,
                        "realised": bs - asv}
        if am > bm:
            regressions.append(
                f"{cls}: waste mass grew ({bm} -> {am}) after the fix")
    realised = before["measurable_total"] - after["measurable_total"]
    return {
        "tool": "costreckon verify",
        "price_table": before["price_table"],
        "before": {"source": str(before_path),
                   "requests": before["requests"],
                   "measurable_total": before["measurable_total"]},
        "after": {"source": str(after_path),
                  "requests": after["requests"],
                  "measurable_total": after["measurable_total"]},
        "classes": classes,
        "realised_savings": realised,
        "regressions": regressions,
        "routing_speculative_before":
            before["speculative"]["routing"]["speculative_savings"],
        "routing_speculative_after":
            after["speculative"]["routing"]["speculative_savings"],
        "load_problems": bp + ap,
    }


def render_verify_text(v):
    L = [f"costreckon verify — {v['before']['source']} -> "
         f"{v['after']['source']}",
         f"price table: {v['price_table']}",
         f"measurable waste: ${v['before']['measurable_total']:,.4f} "
         f"-> ${v['after']['measurable_total']:,.4f}",
         f"REALISED savings: ${v['realised_savings']:,.4f}"]
    for cls, d in v["classes"].items():
        L.append(f"  {cls}: mass {d['mass_before']} -> {d['mass_after']}"
                 f" | waste ${d['savings_before']:,.4f} -> "
                 f"${d['savings_after']:,.4f}")
    if v["regressions"]:
        L.append("REGRESSIONS:")
        for r in v["regressions"]:
            L.append(f"  - {r}")
    else:
        L.append("no class regressed")
    L.append("(routing remains speculative in both audits and is "
             "excluded from realised savings)")
    return "\n".join(L) + "\n"
