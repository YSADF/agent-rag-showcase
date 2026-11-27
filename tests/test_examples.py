import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from examples.approval_gate import ApprovalGate
from examples.citation_guard import validate
from examples.langgraph_flow import route_after_operator
from examples.rrf import fuse


class Examples(unittest.TestCase):
    def test_shared_evidence_outranks_single_source(self):
        result = fuse([["a", "b"], ["b", "c"]])
        self.assertEqual(result[0]["source_id"], "b")

    def test_duplicate_does_not_boost_rank(self):
        result = fuse([["a", "a"]])
        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(result[0]["score"], 1 / 61)

    def test_unknown_and_missing_citations_rejected(self):
        for ids in ([], ["invented"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                validate(
                    {"answer_type": "grounded", "text": "12", "citation_ids": ids},
                    {"s1": {"text": "12"}},
                )

    def test_whitelist_is_not_a_semantic_judge(self):
        result = validate(
            {
                "answer_type": "grounded",
                "text": "Incorrect claim: 999",
                "citation_ids": ["s1"],
            },
            {"s1": {"text": "12"}},
        )
        self.assertIn("999", result["text"])

    def test_refusal_requires_consistent_flag(self):
        with self.assertRaises(ValueError):
            validate({"answer_type": "insufficient", "text": "Unknown"}, {})
        result = validate(
            {
                "answer_type": "insufficient",
                "text": "Unknown",
                "insufficient_evidence": True,
            },
            {},
        )
        self.assertEqual(result["sources"], [])

    def test_approval_persists_and_duplicate_write_is_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.sqlite"
            gate = ApprovalGate(path)
            gate.request("call1", {"quantity": 12})
            with self.assertRaises(PermissionError):
                gate.execute("call1")
            gate.decide("call1", True)
            self.assertEqual(gate.execute("call1"), {"quantity": 12})
            gate.close()

            gate = ApprovalGate(path)
            self.assertEqual(gate.execute("call1"), {"quantity": 12})
            count = gate.db.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
            self.assertEqual(count, 1)
            gate.close()

    def test_denied_call_and_changed_payload_rejected(self):
        gate = ApprovalGate(":memory:")
        gate.request("call1", {"quantity": 12})
        gate.decide("call1", False)
        with self.assertRaises(PermissionError):
            gate.execute("call1")
        with self.assertRaises(ValueError):
            gate.request("call1", {"quantity": 13})
        gate.close()

    def test_operator_route_gates_the_outer_quality_stage(self):
        self.assertEqual(route_after_operator({"status": "completed"}), "critic")
        self.assertEqual(route_after_operator({"status": "waiting_approval"}), "end")


if __name__ == "__main__":
    unittest.main()
