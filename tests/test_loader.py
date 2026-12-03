"""Log loading: canonical schema, documented aliases, and honest
skipping of malformed lines (counted as load problems, never
silently dropped)."""
import json
import tempfile
import unittest
from pathlib import Path

from costreckon.audit import load_log


def _write(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        for l in lines:
            f.write(l + "\n")


BASE = {"id": "r1", "ts": "2026-11-01T10:00:00Z", "endpoint": "chat",
        "model": "gpt-4o", "prompt": "hello there",
        "input_tokens": 5, "output_tokens": 5, "session_id": "s",
        "cached_tokens": 0}


class Loader(unittest.TestCase):
    def test_canonical(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "log.jsonl"
            _write(p, [json.dumps(BASE)])
            rows, problems = load_log(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(problems, [])

    def test_aliases(self):
        alt = {"id": "r2", "timestamp": BASE["ts"], "feature": "chat",
               "model": "gpt-4o", "prompt": "hello there",
               "prompt_tokens": 5, "completion_tokens": 5}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "log.jsonl"
            _write(p, [json.dumps(alt)])
            rows, problems = load_log(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ts"], BASE["ts"])
        self.assertEqual(rows[0]["endpoint"], "chat")
        self.assertEqual(rows[0]["input_tokens"], 5)
        self.assertEqual(rows[0]["output_tokens"], 5)

    def test_bad_lines_reported(self):
        incomplete = dict(BASE)
        del incomplete["model"]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "log.jsonl"
            _write(p, [json.dumps(BASE), "{not json",
                       json.dumps(incomplete)])
            rows, problems = load_log(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(problems), 2)


if __name__ == "__main__":
    unittest.main()
