"""The honesty contract, tested as structure: the headline is the
sum of the four measurable classes only; routing is fenced off as
speculative in both the data and the rendered text; unpriced models
are counted, never priced."""
import unittest

from costreckon.audit import audit_rows
from costreckon.report import render_text


def row(rid, prompt, tin=20, tout=10, model="gpt-4o", ep="support_qa",
        ts="2026-11-01T10:00:00Z", session="s1"):
    return {"id": rid, "ts": ts, "endpoint": ep, "model": model,
            "prompt": prompt, "input_tokens": tin, "output_tokens": tout,
            "session_id": session, "cached_tokens": 0}


class HeadlineComposition(unittest.TestCase):
    def setUp(self):
        rows = [
            # a simple flagship request (routing-speculative material)
            row("a", "classify this ticket as billing or technical"),
            # an exact-duplicate pair (measurable cache material)
            row("b", "how do i reset my password for account access"),
            row("c", "how do i reset my password for account access",
                ts="2026-11-01T10:02:00Z"),
        ]
        self.rep = audit_rows(rows)

    def test_headline_is_measurable_sum_only(self):
        cl = self.rep["classes"]
        expect = (cl["cache"]["savings"] + cl["prefix"]["savings"]
                  + cl["bloat"]["savings"] + cl["batch"]["savings"])
        self.assertAlmostEqual(self.rep["measurable_total"], expect)
        routing = self.rep["speculative"]["routing"]["speculative_savings"]
        self.assertGreater(routing, 0)  # there IS speculative material
        self.assertNotAlmostEqual(self.rep["measurable_total"],
                                  expect + routing)

    def test_text_report_fences_routing(self):
        text = render_text(self.rep)
        self.assertIn("SPECULATIVE — NOT included in the headline", text)
        headline_line = [l for l in text.splitlines()
                         if l.startswith("HEADLINE")][0]
        self.assertIn(f"${self.rep['measurable_total']:,.4f}", headline_line)

    def test_unpriced_model_counted_not_priced(self):
        rows = [row("x", "classify this ticket", model="mystery-9")]
        rep = audit_rows(rows)
        self.assertEqual(rep["unpriced_models"], ["mystery-9"])
        self.assertEqual(rep["measurable_total"], 0.0)
        self.assertEqual(
            rep["speculative"]["routing"]["speculative_savings"], 0.0)
        self.assertIn("UNPRICED", render_text(rep))


if __name__ == "__main__":
    unittest.main()
