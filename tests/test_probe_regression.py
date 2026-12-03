"""Probe regression: the production tool must reproduce the frozen
probe's verdicts on the probe fixtures.

The fixtures and manifest in tests/fixtures/ are byte-identical
copies of the probe artefacts (SHA-256 recorded in COMPLIANCE.md;
manifest e2dce0a8…). The 12 checks below are the probe's frozen bar,
unchanged: cache recall >= 0.85, precision >= 0.90, prefix mass
within 10%, routing flag >= 80% / false <= 15%, bloat per-prompt
within 15% with zero tight prompts flagged, batch catch >= 85% /
misclass <= 10%, total measurable savings within 20%, no class off
by more than 30%, clean log zero findings.
"""
import json
import unittest
from pathlib import Path

from costreckon.audit import audit_file

FIX = Path(__file__).parent / "fixtures"
MAN = json.loads((FIX / "manifest.json").read_text())
GT = MAN["ground_truth"]


def pct_err(est, truth):
    return abs(est - truth) / truth if truth else (0.0 if est == 0 else float("inf"))


def member_correctness(clusters):
    """A detected member is correct iff its detected cluster shares
    >= 2 members with its true cluster (the probe's rule)."""
    true_of = {}
    for cid, members in MAN["cluster_members"].items():
        for rid in members:
            true_of[rid] = cid
    correct = set()
    for cl in clusters:
        counts = {}
        for rid in cl:
            if rid in true_of:
                counts[true_of[rid]] = counts.get(true_of[rid], 0) + 1
        for rid in cl:
            if rid in true_of and counts.get(true_of[rid], 0) >= 2:
                correct.add(rid)
    return correct


class ProbeRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = audit_file(FIX / "waste_log.jsonl")
        cls.c = audit_file(FIX / "clean_log.jsonl")

    def test_cache_recall(self):
        correct = member_correctness(self.w["classes"]["cache"]["clusters"])
        true_members = {r for m in MAN["cluster_members"].values() for r in m}
        self.assertGreaterEqual(len(correct) / len(true_members), 0.85)

    def test_cache_precision(self):
        correct = member_correctness(self.w["classes"]["cache"]["clusters"])
        det = {r for cl in self.w["classes"]["cache"]["clusters"] for r in cl}
        self.assertGreaterEqual(len(correct) / len(det), 0.90)

    def test_cache_cluster_count_exact(self):
        # The V3 design's signature result: 40 detected for 40 true.
        self.assertEqual(self.w["classes"]["cache"]["cluster_count"], 40)
        self.assertEqual(self.w["classes"]["cache"]["repeat_requests"], 120)

    def test_prefix_mass_within_10(self):
        det = self.w["classes"]["prefix"]["repeat_tokens"]
        self.assertLessEqual(pct_err(det, GT["prefix_repeat_tokens"]), 0.10)

    def test_routing_rates(self):
        flagged = set(self.w["speculative"]["routing"]["request_ids"])
        simple = set(MAN["routing_simple_ids"])
        complex_ = set(MAN["routing_complex_ids"])
        self.assertGreaterEqual(len(flagged & simple) / len(simple), 0.80)
        self.assertLessEqual(len(flagged & complex_) / len(complex_), 0.15)

    def test_bloat(self):
        bloat = self.w["classes"]["bloat"]["prompts"]
        for rid, info in GT["bloat_per_prompt"].items():
            self.assertLessEqual(
                pct_err(bloat.get(rid, 0), info["removable_tokens"]), 0.15,
                f"bloat estimate off for {rid}")
        for rid in MAN["tight_ids"]:
            self.assertNotIn(rid, bloat)

    def test_batch_rates(self):
        flagged = set(self.w["classes"]["batch"]["request_ids"])
        self.assertGreaterEqual(
            len(flagged & set(MAN["batchable_ids"])) / len(MAN["batchable_ids"]),
            0.85)
        self.assertLessEqual(
            len(flagged & set(MAN["interactive_ids"])) / len(MAN["interactive_ids"]),
            0.10)

    def test_savings_accuracy(self):
        est = {"cache": self.w["classes"]["cache"]["savings"],
               "prefix": self.w["classes"]["prefix"]["savings"],
               "bloat": self.w["classes"]["bloat"]["savings"],
               "batch": self.w["classes"]["batch"]["savings"]}
        truth = {"cache": GT["cache_cluster_savings"],
                 "prefix": GT["prefix_savings"],
                 "bloat": GT["bloat_savings"],
                 "batch": GT["batch_savings"]}
        for k in est:
            self.assertLessEqual(pct_err(est[k], truth[k]), 0.30,
                                 f"class {k} off by more than 30%")
        self.assertLessEqual(
            pct_err(self.w["measurable_total"], GT["measurable_total"]), 0.20)

    def test_cache_savings_exact(self):
        # V3's headline result: the cache class priced to the cent.
        self.assertAlmostEqual(self.w["classes"]["cache"]["savings"],
                               GT["cache_cluster_savings"], places=9)

    def test_clean_log_zero_findings(self):
        c = self.c
        self.assertEqual(c["classes"]["cache"]["cluster_count"], 0)
        self.assertEqual(c["classes"]["prefix"]["endpoints"], {})
        self.assertEqual(c["speculative"]["routing"]["request_count"], 0)
        self.assertEqual(c["classes"]["bloat"]["prompt_count"], 0)
        self.assertEqual(c["classes"]["batch"]["request_count"], 0)
        self.assertEqual(c["measurable_total"], 0.0)


if __name__ == "__main__":
    unittest.main()
