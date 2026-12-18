"""
IACT-AEP v1.0 (Autonomous Engineering Interface Protocol)
Unified Reference Implementation — Powered by IACT Core Algorithm (v1.0)
Author / Architect: Hussain Salah
Framework: Integrative Associative Cognition Theory (IACT)
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from iact_algorithm import (
    EvidenceNode,
    GovernancePolicy,
    Hypothesis,
    IACTAlgorithm,
    IACTConfig,
)


class IACTAutonomousEngine:
    """
    Implements the 5-Layer Autonomous Engineering Control Stack unified with
    the formal deterministic IACTAlgorithm engine:
    1. SENSE (Sensory & Telemetry Ingestion)
    2. RECALL (Experiential Memory Indexing)
    3. SYNTHESIZE (Formal IACT Associative Synthesis & Scoring)
    4. GUARD (Physical Safety + Evidence-Governed Verification Gate)
    5. ACTUATE (Action & Execution Interface)
    """

    def __init__(
        self,
        system_id: str = "autonomous-node-01",
        domain: str = "autonomous-engineering",
        config: Optional[IACTConfig] = None,
        policy: Optional[GovernancePolicy] = None,
    ):
        self.architect = "Hussain Salah"
        self.protocol = "IACT-AEP"
        self.version = "1.0"
        self.system_id = system_id
        self.domain = domain
        self.core_algorithm = IACTAlgorithm(config=config, policy=policy)
        self.experiential_memory: List[Dict[str, Any]] = [
            {
                "source_domain": "marine-hydrodynamics",
                "historical_pattern": "Reduce thruster pitch by 15% and adjust heading +4 deg during cross-current surge",
                "tags": ["high_current", "drift", "marine", "navigation"],
                "safety_verified": True,
                "risk_level": 0.25,
            },
            {
                "source_domain": "aerodynamic-stability",
                "historical_pattern": "Counteract lateral wind shear using differential thrust stabilization",
                "tags": ["wind_shear", "turbulence", "aerial", "stability"],
                "safety_verified": True,
                "risk_level": 0.30,
            },
            {
                "source_domain": "structural-load-management",
                "historical_pattern": "Redistribute actuator load when thermal or mechanical stress exceeds 80%",
                "tags": ["overload", "thermal", "stress", "actuator"],
                "safety_verified": True,
                "risk_level": 0.35,
            },
        ]

    def layer_1_sense(
        self,
        concept: str,
        sensor_telemetry: Dict[str, Any],
        context_tags: List[str],
    ) -> Dict[str, Any]:
        return {
            "concept": concept,
            "sensor_telemetry": sensor_telemetry,
            "context_tags": context_tags,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def layer_2_recall(self, context_tags: List[str]) -> List[Dict[str, Any]]:
        links = []
        input_tags = {t.lower() for t in context_tags}
        for item in self.experiential_memory:
            item_tags = {t.lower() for t in item["tags"]}
            overlap = input_tags.intersection(item_tags)
            if overlap:
                score = round(min(0.99, 0.65 + 0.15 * len(overlap)), 2)
                links.append({
                    "source_domain": item["source_domain"],
                    "historical_pattern": item["historical_pattern"],
                    "relevance_score": score,
                    "tags": list(item["tags"]),
                    "safety_verified": item.get("safety_verified", True),
                    "risk_level": item.get("risk_level", 0.30),
                })
        return sorted(links, key=lambda x: x["relevance_score"], reverse=True)

    def layer_3_synthesize(
        self,
        primary_input: Dict[str, Any],
        memory_links: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        if not memory_links:
            return {
                "proposed_action": "HOLD_POSITION_AND_REQUEST_HUMAN_SUPERVISION",
                "rationale": "No high-confidence associative memory match found.",
                "confidence_index": 0.40,
                "validation_status": "REQUIRES_MANUAL_REVIEW",
                "algorithm_audit": None,
            }

        telemetry = primary_input.get("sensor_telemetry", {})
        context_tags = [str(t).lower() for t in primary_input.get("context_tags", [])]
        core_temp = telemetry.get("core_temp_c", 25)
        battery_pct = telemetry.get("battery_pct", 100)

        hypotheses: List[Hypothesis] = []
        evidence: List[EvidenceNode] = []
        link_by_id: Dict[str, Dict[str, Any]] = {}

        for idx, link in enumerate(memory_links):
            h_id = f"H_{idx:02d}"
            safety_verified = bool(link.get("safety_verified", True))
            risk_level = float(link.get("risk_level", 0.25 if safety_verified else 0.75))
            if not safety_verified:
                risk_level = max(risk_level, 0.75)

            hypotheses.append(
                Hypothesis(
                    id=h_id,
                    title=link["historical_pattern"],
                    prior_confidence=0.55 if safety_verified else 0.35,
                    risk_level=min(1.0, max(0.0, risk_level)),
                )
            )
            link_by_id[h_id] = link

            mem_tags = tuple(link.get("tags") or context_tags or [link["source_domain"]])

            # Evidence 1: Experiential memory match
            evidence.append(
                EvidenceNode(
                    id=f"E_MEM_{idx:02d}",
                    tags=mem_tags,
                    reliability=0.92 if safety_verified else 0.45,
                    relevance=min(1.0, max(0.0, float(link["relevance_score"]))),
                    age_days=0.0,
                    polarity=1,
                    target_hypothesis_id=h_id,
                    source_ref=link["source_domain"],
                )
            )

            # Evidence 2: Live thermal telemetry verification
            thermal_ok = core_temp <= 95
            evidence.append(
                EvidenceNode(
                    id=f"E_THERM_{idx:02d}",
                    tags=tuple(set(context_tags) | {"thermal", "safety"}),
                    reliability=0.90 if thermal_ok else 0.98,
                    relevance=0.80 if thermal_ok else 0.95,
                    age_days=0.0,
                    polarity=1 if thermal_ok else -1,
                    target_hypothesis_id=h_id,
                    source_ref="sensor:core_temp_c",
                )
            )

            # Evidence 3: Live power telemetry verification
            power_ok = battery_pct >= 10
            evidence.append(
                EvidenceNode(
                    id=f"E_PWR_{idx:02d}",
                    tags=tuple(set(context_tags) | {"power", "safety"}),
                    reliability=0.90 if power_ok else 0.98,
                    relevance=0.80 if power_ok else 0.95,
                    age_days=0.0,
                    polarity=1 if power_ok else -1,
                    target_hypothesis_id=h_id,
                    source_ref="sensor:battery_pct",
                )
            )

        # Execute formal deterministic IACT Core Algorithm
        result = self.core_algorithm.run(hypotheses, evidence)
        top_eval = result.ranked_hypotheses[0]
        selected_link = link_by_id[top_eval.hypothesis_id]

        confidence = round(top_eval.integrated_score, 4)
        validation_status = (
            "ALGORITHM_VERIFIED"
            if top_eval.governance_status == "APPROVED"
            else top_eval.governance_status
        )

        return {
            "proposed_action": f"EXECUTE_ADAPTIVE_CONTROL: {selected_link['historical_pattern']}",
            "rationale": (
                f"Synthesized from {selected_link['source_domain']} via IACTAlgorithm "
                f"({result.metrics.iterations_executed} iterations, {result.metrics.termination_reason}) "
                f"based on telemetry tags {primary_input['context_tags']}."
            ),
            "confidence_index": confidence,
            "validation_status": validation_status,
            "algorithm_audit": {
                "audit_hash": result.audit_hash,
                "governance_status": top_eval.governance_status,
                "governance_reasons": list(top_eval.governance_reasons),
                "support_strength": top_eval.support_strength,
                "contradiction_strength": top_eval.contradiction_strength,
                "contradiction_ratio": top_eval.contradiction_ratio,
                "iterations_executed": result.metrics.iterations_executed,
                "converged": result.metrics.converged,
                "termination_reason": result.metrics.termination_reason,
                "elapsed_ms": result.metrics.elapsed_ms,
            },
        }

    def layer_4_guard(
        self,
        hypothesis: Dict[str, Any],
        telemetry: Dict[str, Any],
    ) -> Dict[str, Any]:
        critical_temp = telemetry.get("core_temp_c", 25) > 95
        low_battery = telemetry.get("battery_pct", 100) < 10
        sufficient_confidence = hypothesis.get("confidence_index", 0) >= 0.75

        audit = hypothesis.get("algorithm_audit")
        algorithm_governance_passed = (
            audit is not None and audit.get("governance_status") == "APPROVED"
        )

        safety_gate_passed = (
            (not critical_temp)
            and (not low_battery)
            and sufficient_confidence
            and algorithm_governance_passed
        )
        return {
            "safety_gate_passed": safety_gate_passed,
            "checks": {
                "thermal_safe": not critical_temp,
                "power_safe": not low_battery,
                "confidence_threshold_met": sufficient_confidence,
                "algorithm_governance_passed": algorithm_governance_passed,
            },
            "status": "APPROVED_FOR_ACTUATION" if safety_gate_passed else "BLOCKED_BY_SAFETY_GATE",
        }

    def layer_5_actuate(
        self,
        hypothesis: Dict[str, Any],
        guard_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        if guard_result["safety_gate_passed"]:
            return {
                "execution_state": "ACTIVE",
                "command": hypothesis["proposed_action"],
            }
        return {
            "execution_state": "FAIL_SAFE_HALT",
            "command": "ENGAGE_SAFE_MODE_AND_ALERT_OPERATOR",
        }

    def run_cycle(
        self,
        concept: str,
        sensor_telemetry: Dict[str, Any],
        context_tags: List[str],
    ) -> Dict[str, Any]:
        sensed = self.layer_1_sense(concept, sensor_telemetry, context_tags)
        recalled = self.layer_2_recall(context_tags)
        synthesized = self.layer_3_synthesize(sensed, recalled)
        guarded = self.layer_4_guard(synthesized, sensor_telemetry)
        actuated = self.layer_5_actuate(synthesized, guarded)

        return {
            "protocol": self.protocol,
            "version": self.version,
            "architect": self.architect,
            "system_id": self.system_id,
            "packet_id": f"aep-{uuid.uuid4().hex[:8]}",
            "domain": self.domain,
            "cognitive_state": {
                "primary_input": sensed,
                "associative_memory_links": recalled,
                "synthesized_hypothesis": synthesized,
                "safety_guard": guarded,
                "actuation_output": actuated,
            },
        }


if __name__ == "__main__":
    engine = IACTAutonomousEngine(system_id="vessel-proto-01")
    packet = engine.run_cycle(
        concept="Cross-current drift detected during autonomous coastal transit",
        sensor_telemetry={"current_knots": 3.4, "battery_pct": 84, "core_temp_c": 41},
        context_tags=["high_current", "drift", "marine"],
    )
    print(json.dumps(packet, indent=2))
