"""
IACT Core Algorithm (v1.0)
Integrative Associative Cognition Theory — Formal Standalone Engine
Author: Hussain Salah (IACT / IACT-AEP v1.0)

Satisfies the 5 Formal Computer Science Criteria for an Algorithm:
1. Input: Strictly validated typed structures (EvidenceNode, Hypothesis, GovernancePolicy, IACTConfig).
2. Output: Deterministic IACTResult with ranked scores, governance verdict, and cryptographic audit hash.
3. Definiteness: Explicit mathematical formulas for Evidence Scoring, Associative Integration, and Governance.
4. Finiteness: Guaranteed termination via Banach contraction (alpha < 1), epsilon convergence, max_iterations, and timeout_ms.
5. Effectiveness: Pure Python standard library, zero external dependencies, runs offline without any external LLM.

Worst-Case Complexity:
- Time Complexity:  O(K * N^2 + N * M + M log M)
  where N = number of evidence nodes, M = number of hypotheses, K <= max_iterations.
- Space Complexity: O(N^2 + N * M)
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple


# ==============================================================================
# 1. INPUT & OUTPUT DATA STRUCTURES (STRICT CONTRACT)
# ==============================================================================

@dataclass(frozen=True)
class EvidenceNode:
    """A single verifiable unit of evidence entering the IACT cognitive graph."""
    id: str
    tags: Tuple[str, ...]
    reliability: float          # r_i in [0.0, 1.0]: source credibility
    relevance: float            # v_i in [0.0, 1.0]: topical alignment
    age_days: float             # delta_t >= 0: age of evidence in days
    polarity: int               # +1 (supporting) or -1 (contradicting)
    target_hypothesis_id: str   # ID of the hypothesis this evidence addresses
    source_ref: str = ""

    def validate(self) -> None:
        if not self.id or not isinstance(self.id, str):
            raise ValueError("EvidenceNode.id must be a non-empty string.")
        if not (0.0 <= self.reliability <= 1.0):
            raise ValueError(f"Evidence {self.id}: reliability must be in [0.0, 1.0].")
        if not (0.0 <= self.relevance <= 1.0):
            raise ValueError(f"Evidence {self.id}: relevance must be in [0.0, 1.0].")
        if self.age_days < 0.0:
            raise ValueError(f"Evidence {self.id}: age_days must be >= 0.")
        if self.polarity not in (-1, 1):
            raise ValueError(f"Evidence {self.id}: polarity must be +1 or -1.")
        if not self.target_hypothesis_id:
            raise ValueError(f"Evidence {self.id}: target_hypothesis_id is required.")


@dataclass(frozen=True)
class Hypothesis:
    """A candidate decision, diagnosis, or action to be evaluated by IACT."""
    id: str
    title: str
    prior_confidence: float = 0.5   # P_0 in [0.0, 1.0]
    risk_level: float = 0.2         # R_j in [0.0, 1.0]

    def validate(self) -> None:
        if not self.id or not isinstance(self.id, str):
            raise ValueError("Hypothesis.id must be a non-empty string.")
        if not (0.0 <= self.prior_confidence <= 1.0):
            raise ValueError(f"Hypothesis {self.id}: prior_confidence must be in [0.0, 1.0].")
        if not (0.0 <= self.risk_level <= 1.0):
            raise ValueError(f"Hypothesis {self.id}: risk_level must be in [0.0, 1.0].")


@dataclass(frozen=True)
class GovernancePolicy:
    """Evidence-governed safety and human-supervision thresholds."""
    min_approval_score: float = 0.65
    max_contradiction_ratio: float = 0.35
    high_risk_human_review_threshold: float = 0.70
    min_evidence_count: int = 1

    def validate(self) -> None:
        if not (0.0 <= self.min_approval_score <= 1.0):
            raise ValueError("min_approval_score must be in [0.0, 1.0].")
        if not (0.0 <= self.max_contradiction_ratio <= 1.0):
            raise ValueError("max_contradiction_ratio must be in [0.0, 1.0].")
        if not (0.0 <= self.high_risk_human_review_threshold <= 1.0):
            raise ValueError("high_risk_human_review_threshold must be in [0.0, 1.0].")
        if self.min_evidence_count < 0:
            raise ValueError("min_evidence_count must be >= 0.")


@dataclass(frozen=True)
class IACTConfig:
    """
    Mathematical hyperparameters and hard termination guards.
    Notice: alpha < 1.0 guarantees Banach fixed-point contraction (convergence).
    """
    weight_reliability: float = 0.45
    weight_relevance: float = 0.35
    weight_recency: float = 0.20
    recency_decay_lambda: float = 0.01  # exponential decay per day
    alpha: float = 0.50                 # associative integration damping in [0.0, 0.95]
    epsilon: float = 1e-6               # convergence tolerance
    max_iterations: int = 100           # hard finiteness ceiling
    timeout_ms: float = 5000.0          # hard wall-clock ceiling

    def validate(self) -> None:
        w_sum = self.weight_reliability + self.weight_relevance + self.weight_recency
        if not math.isclose(w_sum, 1.0, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError(f"Weights must sum to 1.0 (got {w_sum}).")
        if not (0.0 <= self.alpha < 1.0):
            raise ValueError("alpha must satisfy 0.0 <= alpha < 1.0 to guarantee convergence.")
        if self.epsilon <= 0.0:
            raise ValueError("epsilon must be > 0.")
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be >= 1.")
        if self.timeout_ms <= 0.0:
            raise ValueError("timeout_ms must be > 0.")


@dataclass(frozen=True)
class HypothesisEvaluation:
    hypothesis_id: str
    title: str
    integrated_score: float       # Final normalized score in [0.0, 1.0]
    support_strength: float
    contradiction_strength: float
    contradiction_ratio: float
    evidence_count: int
    governance_status: str        # APPROVED | HUMAN_REVIEW_REQUIRED | REJECTED
    governance_reasons: Tuple[str, ...]


@dataclass(frozen=True)
class ExecutionMetrics:
    iterations_executed: int
    converged: bool
    termination_reason: str       # CONVERGED | MAX_ITERATIONS | TIMEOUT | TRIVIAL_EMPTY
    final_delta: float
    elapsed_ms: float
    evidence_count: int
    hypothesis_count: int


@dataclass(frozen=True)
class IACTResult:
    ranked_hypotheses: Tuple[HypothesisEvaluation, ...]
    selected_hypothesis_id: Optional[str]
    final_node_scores: Dict[str, float]
    metrics: ExecutionMetrics
    audit_hash: str

    def to_dict(self) -> Dict:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)


# ==============================================================================
# 2. CORE MATHEMATICAL FUNCTIONS (DEFINITENESS)
# ==============================================================================

def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def compute_base_evidence_score(node: EvidenceNode, cfg: IACTConfig) -> float:
    """
    Formula 1 — Base Evidence Score S_i^(0) in [-1.0, +1.0]:
        recency_i = exp(-lambda * age_days_i)
        magnitude_i = w_r * reliability_i + w_v * relevance_i + w_t * recency_i
        S_i^(0) = polarity_i * magnitude_i
    """
    recency = math.exp(-cfg.recency_decay_lambda * node.age_days)
    magnitude = (
        cfg.weight_reliability * node.reliability
        + cfg.weight_relevance * node.relevance
        + cfg.weight_recency * recency
    )
    return float(node.polarity) * _clip(magnitude, 0.0, 1.0)


def jaccard_tag_similarity(tags_a: Tuple[str, ...], tags_b: Tuple[str, ...]) -> float:
    """Deterministic Jaccard similarity in [0.0, 1.0] over normalized lowercase tags."""
    set_a = {t.strip().lower() for t in tags_a if t.strip()}
    set_b = {t.strip().lower() for t in tags_b if t.strip()}
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return intersection / union if union > 0 else 0.0


def build_associative_matrix(nodes: List[EvidenceNode]) -> List[List[float]]:
    """
    Formula 2 — Row-Normalized Associative Matrix A_tilde (N x N):
        For i != j:
            sim(i, j) = Jaccard(tags_i, tags_j)
            coherence(i, j) = +1 if same target & same polarity
                              -1 if same target & opposite polarity
                              +0.5 if cross-hypothesis shared context
            A[i][j] = sim(i, j) * coherence(i, j)
        Row-normalize by L1 norm so that sum_j |A_tilde[i][j]| <= 1.0.
        This enforces ||A_tilde||_inf <= 1.0, strictly guaranteeing contraction.
    """
    n = len(nodes)
    matrix = [[0.0] * n for _ in range(n)]

    for i in range(n):
        row_abs_sum = 0.0
        for j in range(n):
            if i == j:
                continue
            sim = jaccard_tag_similarity(nodes[i].tags, nodes[j].tags)
            if sim == 0.0:
                continue
            if nodes[i].target_hypothesis_id == nodes[j].target_hypothesis_id:
                coherence = 1.0 if nodes[i].polarity == nodes[j].polarity else -1.0
            else:
                coherence = 0.5
            weight = sim * coherence
            matrix[i][j] = weight
            row_abs_sum += abs(weight)

        if row_abs_sum > 1.0:
            inv = 1.0 / row_abs_sum
            for j in range(n):
                matrix[i][j] *= inv

    return matrix


# ==============================================================================
# 3. IACT ENGINE (FINITENESS + GOVERNANCE + AUDITABILITY)
# ==============================================================================

class IACTAlgorithm:
    """
    Deterministic, evidence-governed Integrative Associative Cognition engine.
    """

    def __init__(
        self,
        config: Optional[IACTConfig] = None,
        policy: Optional[GovernancePolicy] = None,
    ) -> None:
        self.config = config or IACTConfig()
        self.policy = policy or GovernancePolicy()
        self.config.validate()
        self.policy.validate()

    def run(
        self,
        hypotheses: List[Hypothesis],
        evidence: List[EvidenceNode],
    ) -> IACTResult:
        t_start = time.perf_counter()

        # Step 1: Strict Input Validation
        if not hypotheses:
            raise ValueError("At least one Hypothesis is required.")
        hyp_ids = set()
        for h in hypotheses:
            h.validate()
            if h.id in hyp_ids:
                raise ValueError(f"Duplicate Hypothesis ID: {h.id}")
            hyp_ids.add(h.id)

        ev_ids = set()
        for e in evidence:
            e.validate()
            if e.id in ev_ids:
                raise ValueError(f"Duplicate EvidenceNode ID: {e.id}")
            if e.target_hypothesis_id not in hyp_ids:
                raise ValueError(
                    f"Evidence {e.id} references unknown hypothesis '{e.target_hypothesis_id}'."
                )
            ev_ids.add(e.id)

        # Deterministic ordering independent of caller list order
        sorted_hyps = sorted(hypotheses, key=lambda h: h.id)
        sorted_ev = sorted(evidence, key=lambda e: e.id)

        # Step 2: Base Scores & Associative Matrix
        n = len(sorted_ev)
        s0 = [compute_base_evidence_score(node, self.config) for node in sorted_ev]
        s_curr = list(s0)

        iterations = 0
        converged = True
        termination_reason = "TRIVIAL_EMPTY"
        max_delta = 0.0

        # Step 3: Bounded Associative Feedback Propagation (Finiteness Guaranteed)
        if n > 0:
            a_tilde = build_associative_matrix(sorted_ev)
            alpha = self.config.alpha
            one_minus_alpha = 1.0 - alpha
            converged = False
            termination_reason = "MAX_ITERATIONS"

            for step in range(1, self.config.max_iterations + 1):
                elapsed_ms = (time.perf_counter() - t_start) * 1000.0
                if elapsed_ms > self.config.timeout_ms:
                    termination_reason = "TIMEOUT"
                    break

                s_next = [0.0] * n
                max_delta = 0.0
                for i in range(n):
                    assoc_sum = 0.0
                    row = a_tilde[i]
                    for j in range(n):
                        w = row[j]
                        if w != 0.0:
                            assoc_sum += w * s_curr[j]
                    val = one_minus_alpha * s0[i] + alpha * _clip(assoc_sum, -1.0, 1.0)
                    val = _clip(val, -1.0, 1.0)
                    s_next[i] = val
                    delta = abs(val - s_curr[i])
                    if delta > max_delta:
                        max_delta = delta

                s_curr = s_next
                iterations = step

                if max_delta < self.config.epsilon:
                    converged = True
                    termination_reason = "CONVERGED"
                    break

        node_score_map = {sorted_ev[i].id: round(s_curr[i], 6) for i in range(n)}

        # Step 4: Hypothesis Aggregation & Governance Verification
        evaluations: List[HypothesisEvaluation] = []
        for h in sorted_hyps:
            support = 0.0
            contradiction = 0.0
            count = 0
            for idx, node in enumerate(sorted_ev):
                if node.target_hypothesis_id != h.id:
                    continue
                count += 1
                sc = s_curr[idx]
                if sc >= 0.0:
                    support += sc
                else:
                    contradiction += abs(sc)

            total_mag = support + contradiction
            contradiction_ratio = (contradiction / total_mag) if total_mag > 0.0 else 0.0

            # Formula 3 — Integrated Confidence Score in [0.0, 1.0]
            # Smooth Bayesian-inspired logistic integration of prior + net evidence
            prior_logit = math.log(
                _clip(h.prior_confidence, 1e-4, 1.0 - 1e-4)
                / (1.0 - _clip(h.prior_confidence, 1e-4, 1.0 - 1e-4))
            )
            net_evidence = support - contradiction
            integrated_score = 1.0 / (1.0 + math.exp(-(prior_logit + net_evidence)))

            # Governance Decision Rules (Deterministic)
            reasons: List[str] = []
            if count < self.policy.min_evidence_count:
                status = "REJECTED"
                reasons.append(
                    f"Insufficient evidence count ({count} < {self.policy.min_evidence_count})."
                )
            elif contradiction_ratio > self.policy.max_contradiction_ratio:
                status = "HUMAN_REVIEW_REQUIRED"
                reasons.append(
                    f"Contradiction ratio {contradiction_ratio:.3f} exceeds max {self.policy.max_contradiction_ratio:.3f}."
                )
            elif h.risk_level >= self.policy.high_risk_human_review_threshold:
                status = "HUMAN_REVIEW_REQUIRED"
                reasons.append(
                    f"High risk_level ({h.risk_level:.2f} >= {self.policy.high_risk_human_review_threshold:.2f}) requires human supervision."
                )
            elif integrated_score >= self.policy.min_approval_score:
                status = "APPROVED"
                reasons.append("Meets evidence, contradiction, and confidence thresholds.")
            else:
                status = "REJECTED"
                reasons.append(
                    f"Integrated score {integrated_score:.4f} below min_approval_score {self.policy.min_approval_score:.4f}."
                )

            evaluations.append(
                HypothesisEvaluation(
                    hypothesis_id=h.id,
                    title=h.title,
                    integrated_score=round(integrated_score, 6),
                    support_strength=round(support, 6),
                    contradiction_strength=round(contradiction, 6),
                    contradiction_ratio=round(contradiction_ratio, 6),
                    evidence_count=count,
                    governance_status=status,
                    governance_reasons=tuple(reasons),
                )
            )

        # Deterministic ranking: highest integrated_score, tie-break by hypothesis_id
        evaluations.sort(key=lambda ev: (-ev.integrated_score, ev.hypothesis_id))

        selected_id = None
        for ev in evaluations:
            if ev.governance_status == "APPROVED":
                selected_id = ev.hypothesis_id
                break

        elapsed_total_ms = round((time.perf_counter() - t_start) * 1000.0, 4)
        metrics = ExecutionMetrics(
            iterations_executed=iterations,
            converged=converged,
            termination_reason=termination_reason,
            final_delta=round(max_delta, 10),
            elapsed_ms=elapsed_total_ms,
            evidence_count=n,
            hypothesis_count=len(sorted_hyps),
        )

        # Cryptographic SHA-256 audit hash (excluding timing so hash is 100% deterministic)
        deterministic_payload = json.dumps(
            {
                "ranked_hypotheses": [asdict(e) for e in evaluations],
                "selected_hypothesis_id": selected_id,
                "final_node_scores": node_score_map,
                "iterations_executed": iterations,
                "termination_reason": termination_reason,
            },
            sort_keys=True,
        ).encode("utf-8")
        audit_hash = hashlib.sha256(deterministic_payload).hexdigest()

        return IACTResult(
            ranked_hypotheses=tuple(evaluations),
            selected_hypothesis_id=selected_id,
            final_node_scores=node_score_map,
            metrics=metrics,
            audit_hash=audit_hash,
        )


# ==============================================================================
# 4. STANDALONE CLI DEMO
# ==============================================================================

if __name__ == "__main__":
    demo_hypotheses = [
        Hypothesis(id="H1", title="Deploy Maritime Route A", prior_confidence=0.55, risk_level=0.30),
        Hypothesis(id="H2", title="Deploy Maritime Route B", prior_confidence=0.50, risk_level=0.80),
    ]
    demo_evidence = [
        EvidenceNode("E1", ("weather", "wind", "safety"), 0.90, 0.85, 1.0, +1, "H1", "MET-Report-01"),
        EvidenceNode("E2", ("weather", "visibility", "fuel"), 0.80, 0.75, 2.0, +1, "H1", "Sensor-04"),
        EvidenceNode("E3", ("wind", "wave", "safety"), 0.65, 0.70, 0.5, -1, "H1", "Buoy-09"),
        EvidenceNode("E4", ("fuel", "speed", "cost"), 0.85, 0.90, 1.0, +1, "H2", "Telemetry-12"),
    ]
    engine = IACTAlgorithm()
    result = engine.run(demo_hypotheses, demo_evidence)
    print(result.to_json())
