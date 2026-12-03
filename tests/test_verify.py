"""Verify mode: realised savings are the drop in measurable waste
at the same price table; a class whose waste grew is flagged as a
regression; routing never enters realised savings."""
import json
import tempfile
import unittest
from pathlib import Path

from costreckon.verify import verify_files


def _write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def row(rid, prompt, tin=20, tout=10, model="gpt-4o", ep="support_qa",
        ts="2026-11-01T10:00:00Z", session="s1"):
    return {"id": rid, "ts": ts, "endpoint": ep, "model": model,
            "prompt": prompt, "input_tokens": tin, "output_tokens": tout,
            "session_id": session, "cached_tokens": 0}


class Verify(unittest.TestCase):
    def test_realised_savings_and_regression(self):
        before = [
            row("b1", "how do i reset my password for account access"),
            row("b2", "how do i reset my password for account access",
                ts="2026-11-01T10:01:00Z"),
            row("b3", "how do i reset my password for account access",
                ts="2026-11-01T10:02:00Z"),
        ]
        after = [
            row("a1", "how do i reset my password for account access"),
            # a NEW duplicate pair appears post-fix in another topic:
            row("a2", "where can i download my monthly invoice copy"),
            row("a3", "where can i download my monthly invoice copy",
                ts="2026-11-02T10:01:00Z"),
            row("a4", "where can i download my monthly invoice copy",
                ts="2026-11-02T10:02:00Z"),
            row("a5", "where can i download my monthly invoice copy",
                ts="2026-11-02T10:03:00Z"),
        ]
        with tempfile.TemporaryDirectory() as td:
            bp, ap = Path(td) / "b.jsonl", Path(td) / "a.jsonl"
            _write(bp, before)
            _write(ap, after)
            v = verify_files(bp, ap)
        # cache waste fell 2 repeats -> the password family is gone...
        # ...but the invoice family grew the class: 3 repeats after.
        self.assertEqual(v["classes"]["cache"]["mass_before"], 2)
        self.assertEqual(v["classes"]["cache"]["mass_after"], 3)
        self.assertTrue(any("cache" in r for r in v["regressions"]))
        self.assertLess(v["realised_savings"], 0)

    def test_clean_fix_realises(self):
        before = [row("b1", "how do i reset my password for account access"),
                  row("b2", "how do i reset my password for account access",
                      ts="2026-11-01T10:01:00Z")]
        after = [row("a1", "how do i reset my password for account access")]
        with tempfile.TemporaryDirectory() as td:
            bp, ap = Path(td) / "b.jsonl", Path(td) / "a.jsonl"
            _write(bp, before)
            _write(ap, after)
            v = verify_files(bp, ap)
        self.assertGreater(v["realised_savings"], 0)
        self.assertEqual(v["regressions"], [])


if __name__ == "__main__":
    unittest.main()
