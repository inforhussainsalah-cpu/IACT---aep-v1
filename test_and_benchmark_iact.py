"""
Verification & Benchmark Suite for IACT Core Algorithm (v1.0)
Verifies all 5 Computer Science criteria:
1. Input Validation
2. Output Contract & Determinism (identical SHA-256 audit hash across permutations)
3. Definiteness (exact score reproducibility)
4. Finiteness (convergence & hard iteration cap)
5. Effectiveness (runtime & memory scalability benchmarks across N = 10..200)
"""

import random
import tracemalloc
import unittest
from iact_algorithm import (
    EvidenceNode,
    GovernancePolicy,
    Hypothesis,
    IACTAlgorithm,
    IACTConfig,
)


class TestIACTFiveCriteria(unittest.TestCase):
    def setUp(self):
        self.engine = IACTAlgorithm()
        self.hyps = [
            Hypothesis("H1", "Option Alpha", prior_confidence=0.5, risk_level=0.2),
            Hypothesis("H2", "Option Beta", prior_confidence=0.5, risk_level=0.85),
        ]
        self.evs = [
            EvidenceNode("E1", ("temp", "pressure", "safety"), 0.9, 0.9, 1.0, +1, "H1"),
            EvidenceNode("E2", ("temp", "safety", "log"), 0.85, 0.8, 3.0, +1, "H1"),
            EvidenceNode("E3", ("cost", "speed"), 0.9, 0.85, 1.0, +1, "H2"),
        ]

    def test_1_input_validation(self):
        with self.assertRaises(ValueError):
            EvidenceNode("BAD", ("x",), 1.5, 0.5, 1.0, +1, "H1").validate()
        with self.assertRaises(ValueError):
            IACTConfig(alpha=1.0).validate()  # alpha=1 violates contraction guarantee
        with self.assertRaises(ValueError):
            IACTConfig(weight_reliability=0.5, weight_relevance=0.5, weight_recency=0.5).validate()

    def test_2_determinism_and_order_invariance(self):
        res1 = self.engine.run(self.hyps, self.evs)
        res2 = self.engine.run(list(reversed(self.hyps)), list(reversed(self.evs)))
        self.assertEqual(res1.audit_hash, res2.audit_hash)
        self.assertEqual(res1.final_node_scores, res2.final_node_scores)
        self.assertEqual(res1.selected_hypothesis_id, "H1")

    def test_3_governance_high_risk_escalation(self):
        res = self.engine.run(self.hyps, self.evs)
        by_id = {e.hypothesis_id: e for e in res.ranked_hypotheses}
        self.assertEqual(by_id["H1"].governance_status, "APPROVED")
        self.assertEqual(by_id["H2"].governance_status, "HUMAN_REVIEW_REQUIRED")

    def test_4_finiteness_convergence_and_hard_cap(self):
        res = self.engine.run(self.hyps, self.evs)
        self.assertTrue(res.metrics.converged)
        self.assertEqual(res.metrics.termination_reason, "CONVERGED")

        capped_engine = IACTAlgorithm(config=IACTConfig(max_iterations=2, epsilon=1e-12))
        res_cap = capped_engine.run(self.hyps, self.evs)
        self.assertLessEqual(res_cap.metrics.iterations_executed, 2)
        self.assertIn(res_cap.metrics.termination_reason, ("CONVERGED", "MAX_ITERATIONS"))

    def test_5_contradiction_governance_trigger(self):
        conflicting = [
            EvidenceNode("C1", ("a", "b"), 0.8, 0.8, 0.0, +1, "H1"),
            EvidenceNode("C2", ("a", "b"), 0.8, 0.8, 0.0, -1, "H1"),
        ]
        res = self.engine.run([Hypothesis("H1", "Conflicted", 0.5, 0.1)], conflicting)
        self.assertEqual(res.ranked_hypotheses[0].governance_status, "HUMAN_REVIEW_REQUIRED")


def run_scalability_benchmark():
    rng = random.Random(42)
    tag_pool = [f"tag_{k}" for k in range(25)]
    engine = IACTAlgorithm()

    print("\n=== IACT Core Algorithm Scalability Benchmark ===")
    print(f"{'N (Nodes)':<12} {'Iterations':<12} {'Status':<12} {'Time (ms)':<12} {'Peak Mem (KB)':<15}")
    print("-" * 65)

    for n in (10, 50, 100, 200):
        hyps = [Hypothesis(f"H{j}", f"Hypothesis {j}", 0.5, 0.25) for j in range(5)]
        evs = [
            EvidenceNode(
                id=f"E{i:04d}",
                tags=tuple(rng.sample(tag_pool, 3)),
                reliability=rng.uniform(0.4, 1.0),
                relevance=rng.uniform(0.4, 1.0),
                age_days=rng.uniform(0.0, 30.0),
                polarity=rng.choice([-1, 1]),
                target_hypothesis_id=f"H{i % 5}",
            )
            for i in range(n)
        ]

        tracemalloc.start()
        res = engine.run(hyps, evs)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            f"{n:<12} {res.metrics.iterations_executed:<12} "
            f"{res.metrics.termination_reason:<12} {res.metrics.elapsed_ms:<12.2f} "
            f"{peak_bytes / 1024.0:<15.2f}"
        )


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestIACTFiveCriteria)
    runner = unittest.TextTestRunner(verbosity=2)
    test_result = runner.run(suite)
    run_scalability_benchmark()
    if not test_result.wasSuccessful():
        raise SystemExit(1)
