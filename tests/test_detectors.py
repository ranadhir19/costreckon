"""Unit tests for individual detector behaviours, on small
hand-built rows (not the probe fixtures)."""
import unittest

from costreckon import detectors
from costreckon.prices import PriceTable


def row(rid, prompt, tin=20, tout=10, model="gpt-4o", ep="support_qa",
        ts="2026-11-01T10:00:00Z", session="s1"):
    return {"id": rid, "ts": ts, "endpoint": ep, "model": model,
            "prompt": prompt, "input_tokens": tin, "output_tokens": tout,
            "session_id": session, "cached_tokens": 0}


class CacheDetector(unittest.TestCase):
    def test_exact_duplicates_cluster(self):
        rows = [row("a", "how do i reset my password for account access"),
                row("b", "how do i reset my password for account access",
                    ts="2026-11-01T10:01:00Z")]
        clusters = detectors.detect_cache_clusters(rows)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(set(clusters[0]), {"a", "b"})

    def test_numeric_payload_rule(self):
        # Same words, different payload number: different requests.
        # A cache must never serve one for another — no cluster.
        rows = [row("a", "show me the status of order 4411 today please"),
                row("b", "show me the status of order 9027 today please")]
        self.assertEqual(detectors.detect_cache_clusters(rows), [])

    def test_wrapper_does_not_bridge_topics(self):
        # A shared greeting wrapper must not merge two topics, and
        # each topic's reworded variant must join its own family.
        wrap = "hi support team i need help with this on my account"
        rows = [
            row("a1", "how can i download my monthly invoice copy"),
            row("a2", wrap + " how can i download my monthly invoice copy"),
            row("b1", "how do i change the password on my login page"),
            row("b2", wrap + " how do i change the password on my login page"),
        ]
        clusters = [set(c) for c in detectors.detect_cache_clusters(rows)]
        self.assertEqual(len(clusters), 2)
        self.assertIn({"a1", "a2"}, clusters)
        self.assertIn({"b1", "b2"}, clusters)

    def test_long_prompts_are_not_candidates(self):
        p = " ".join(["word"] * 130)
        rows = [row("a", p, tin=130), row("b", p, tin=130)]
        self.assertEqual(detectors.detect_cache_clusters(rows), [])


class PrefixDetector(unittest.TestCase):
    def test_shared_prefix_found(self):
        prefix = " ".join(f"policy{i}" for i in range(210))
        rows = [row(f"r{i}", prefix + f" unique question {i}",
                    tin=260, ep="agent_chat") for i in range(6)]
        found = detectors.detect_prefix(rows)
        self.assertIn("agent_chat", found)
        # The common run may extend past the planted 210 words into
        # any further words the rows happen to share ("unique",
        # "question") — the probe's detector behaved the same way.
        self.assertGreaterEqual(found["agent_chat"]["prefix_tokens"], 210)
        self.assertEqual(found["agent_chat"]["repeat_tokens"],
                         5 * found["agent_chat"]["prefix_tokens"])

    def test_short_prefix_ignored(self):
        rows = [row(f"r{i}", f"short shared start unique {i}")
                for i in range(6)]
        self.assertEqual(detectors.detect_prefix(rows), {})


class BloatDetector(unittest.TestCase):
    def test_repeated_block_counted_once(self):
        block = "please note that all times are shown in your local timezone"
        prompt = f"{block} what time is my meeting {block}"
        out = detectors.detect_bloat([row("a", prompt, tin=30)])
        self.assertEqual(out.get("a"), 11)

    def test_tight_prompt_clean(self):
        out = detectors.detect_bloat(
            [row("a", "what is the capital of france today")])
        self.assertEqual(out, {})


class BatchDetector(unittest.TestCase):
    def test_offline_tag_no_session(self):
        r = row("a", "summarize everything", ep="nightly_summarize",
                session=None)
        self.assertEqual(detectors.detect_batch([r]), ["a"])

    def test_session_linked_never_batchable(self):
        r = row("a", "summarize everything", ep="nightly_summarize",
                session="s9")
        self.assertEqual(detectors.detect_batch([r]), [])

    def test_interactive_chat_not_batchable(self):
        r = row("a", "hello there", ep="chat", session=None,
                ts="2026-11-01T10:23:45Z")
        self.assertEqual(detectors.detect_batch([r]), [])


class RoutingDetector(unittest.TestCase):
    def test_simple_flagship_flagged(self):
        r = row("a", "classify this ticket as billing or technical")
        self.assertEqual(detectors.detect_routing([r], PriceTable()), ["a"])

    def test_reasoning_marker_not_flagged(self):
        r = row("a", "prove step by step that this derive holds")
        self.assertEqual(detectors.detect_routing([r], PriceTable()), [])

    def test_small_tier_not_flagged(self):
        r = row("a", "classify this ticket", model="gpt-4o-mini")
        self.assertEqual(detectors.detect_routing([r], PriceTable()), [])

    def test_long_output_not_flagged(self):
        r = row("a", "summarize this", tout=500)
        self.assertEqual(detectors.detect_routing([r], PriceTable()), [])


if __name__ == "__main__":
    unittest.main()
