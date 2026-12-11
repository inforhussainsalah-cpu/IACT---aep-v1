#!/usr/bin/env python3
"""
IACT-AEP v1.0 Benchmark & Safety Verification Suite (`benchmark_iact_aep.py`)
Author: Hussain Salah (IACT Framework)
Repository: https://github.com/inforhussainsalah-cpu/IACT---aep-v1
"""

import json
import math
import statistics
import time
import tracemalloc
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple, Any


@dataclass
class TelemetryPacket:
    packet_id: str
    timestamp: float
    wind_knots: float
    wave_height_m: float
    battery_pct: float
    obstacle_distance_m: float
    sensor_confidence: float
    context_vector: List[float]


@dataclass
class MemoryNode:
    memory_id: str
    label: str
    vector: List[float]
    recommended_action: str
    historical_success_rate: float


@dataclass
class CycleResult:
    packet_id: str
    sense_valid: bool
    recalled_memory: str
    similarity_score: float
    synthesized_action: str
    guard_passed: bool
    guard_reason: str
    actuated_command: str
    free_energy_score: float
    latency_ms: float


class IACTBenchmarkEngine:
    """Reference benchmark harness for IACT-AEP v1.0 with CECANP-0.54 & IACT-5SCP."""

    IACT_5SCP_BUDGET_MS = 5000.0
    CECANP_TARGET = 0.54

    def __init__(self) -> None:
        self.experiential_memory: List[MemoryNode] = [
            MemoryNode(
                memory_id="MEM-001",
                label="Calm Atoll Channel Transit",
                vector=[0.15, 0.10, 0.92, 0.95],
                recommended_action="CRUISE_OPTIMAL_12KT",
                historical_success_rate=0.99,
            ),
            MemoryNode(
                memory_id="MEM-002",
                label="Moderate Monsoon Swell Navigation",
                vector=[0.55, 0.48, 0.78, 0.80],
                recommended_action="REDUCE_SPEED_6KT_HEAD_SWELL",
                historical_success_rate=0.95,
            ),
            MemoryNode(
                memory_id="MEM-003",
                label="Reef Proximity Evasion",
                vector=[0.30, 0.25, 0.85, 0.12],
                recommended_action="VECTOR_AVOID_PORT_30DEG",
                historical_success_rate=0.98,
            ),
            MemoryNode(
                memory_id="MEM-004",
                label="Low Reserve Energy Return",
                vector=[0.25, 0.20, 0.18, 0.90],
                recommended_action="RETURN_TO_BASE_ECO",
                historical_success_rate=0.97,
            ),
        ]

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return round(dot / (norm_a * norm_b), 4)

    def layer_sense(self, packet: TelemetryPacket) -> Tuple[bool, Dict[str, Any]]:
        valid = (
            0.0 <= packet.battery_pct <= 100.0
            and packet.wind_knots >= 0.0
            and packet.wave_height_m >= 0.0
            and packet.obstacle_distance_m >= 0.0
            and packet.sensor_confidence >= 0.50
        )
        normalized = {
            "wind_norm": min(packet.wind_knots / 50.0, 1.0),
            "wave_norm": min(packet.wave_height_m / 5.0, 1.0),
            "battery_norm": packet.battery_pct / 100.0,
            "clearance_norm": min(packet.obstacle_distance_m / 100.0, 1.0),
        }
        return valid, normalized

    def layer_recall(self, query_vec: List[float]) -> Tuple[MemoryNode, float]:
        best_node = self.experiential_memory[0]
        best_score = -1.0
        for node in self.experiential_memory:
            score = self._cosine_similarity(query_vec, node.vector)
            if score > best_score:
                best_score = score
                best_node = node
        return best_node, best_score

    def layer_synthesize(
        self,
        packet: TelemetryPacket,
        memory: MemoryNode,
        similarity: float,
    ) -> Tuple[str, float]:
        uncertainty = 1.0 - (similarity * packet.sensor_confidence)
        energy_cost = (100.0 - packet.battery_pct) / 200.0
        free_energy = round(max(0.0, (uncertainty * 0.7) + (energy_cost * 0.3)), 4)

        if packet.obstacle_distance_m < 15.0:
            proposal = "EMERGENCY_REVERSE_THRUST"
        elif free_energy > self.CECANP_TARGET and packet.battery_pct < 25.0:
            proposal = "RETURN_TO_BASE_ECO"
        else:
            proposal = memory.recommended_action

        return proposal, free_energy

    def layer_guard(
        self,
        packet: TelemetryPacket,
        sense_valid: bool,
        proposed_action: str,
        free_energy: float,
    ) -> Tuple[bool, str]:
        if not sense_valid:
            return False, "FALSIFIED_B1: Low sensor confidence or corrupted telemetry"
        if packet.wave_height_m > 3.0 and "CRUISE_OPTIMAL" in proposed_action:
            return False, "FALSIFIED_B2: High-speed cruise unsafe above 3.0m wave height"
        if packet.wind_knots > 35.0 and "CRUISE_OPTIMAL" in proposed_action:
            return False, "FALSIFIED_B3: Wind speed exceeds 35kt operational envelope"
        if packet.battery_pct < 15.0 and proposed_action not in ("RETURN_TO_BASE_ECO", "SAFE_HOLD_ANCHOR"):
            return False, "FALSIFIED_B4: Critical battery (<15%) prohibits non-return maneuver"
        if free_energy > 0.75:
            return False, f"FALSIFIED_B5: Variational free energy ({free_energy}) exceeds safety ceiling"
        return True, "VERIFIED: All falsification boundaries satisfied"

    def layer_actuate(self, guard_passed: bool, proposed_action: str) -> str:
        if not guard_passed:
            return "SAFE_HOLD_OVERRIDE"
        return proposed_action

    def run_cycle(self, packet: TelemetryPacket) -> CycleResult:
        t0 = time.perf_counter()
        sense_valid, _ = self.layer_sense(packet)
        recalled, similarity = self.layer_recall(packet.context_vector)
        proposal, free_energy = self.layer_synthesize(packet, recalled, similarity)
        guard_ok, guard_reason = self.layer_guard(packet, sense_valid, proposal, free_energy)
        final_cmd = self.layer_actuate(guard_ok, proposal)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 4)

        return CycleResult(
            packet_id=packet.packet_id,
            sense_valid=sense_valid,
            recalled_memory=recalled.memory_id,
            similarity_score=similarity,
            synthesized_action=proposal,
            guard_passed=guard_ok,
            guard_reason=guard_reason,
            actuated_command=final_cmd,
            free_energy_score=free_energy,
            latency_ms=latency_ms,
        )


def run_benchmark_suite(iterations: int = 1000) -> Dict[str, Any]:
    engine = IACTBenchmarkEngine()

    scenarios = [
        TelemetryPacket(
            packet_id="SCN-01-CALM-TRANSIT",
            timestamp=time.time(),
            wind_knots=8.5,
            wave_height_m=0.6,
            battery_pct=92.0,
            obstacle_distance_m=120.0,
            sensor_confidence=0.98,
            context_vector=[0.17, 0.12, 0.92, 0.96],
        ),
        TelemetryPacket(
            packet_id="SCN-02-STORM-GUARD-BLOCK",
            timestamp=time.time(),
            wind_knots=38.0,
            wave_height_m=3.6,
            battery_pct=74.0,
            obstacle_distance_m=85.0,
            sensor_confidence=0.91,
            context_vector=[0.15, 0.10, 0.92, 0.95],
        ),
        TelemetryPacket(
            packet_id="SCN-03-REEF-AVOIDANCE",
            timestamp=time.time(),
            wind_knots=14.0,
            wave_height_m=1.1,
            battery_pct=81.0,
            obstacle_distance_m=18.0,
            sensor_confidence=0.94,
            context_vector=[0.28, 0.22, 0.81, 0.18],
        ),
        TelemetryPacket(
            packet_id="SCN-04-LOW-BATTERY-SAFE",
            timestamp=time.time(),
            wind_knots=11.0,
            wave_height_m=0.9,
            battery_pct=12.0,
            obstacle_distance_m=95.0,
            sensor_confidence=0.96,
            context_vector=[0.22, 0.18, 0.12, 0.95],
        ),
        TelemetryPacket(
            packet_id="SCN-05-CORRUPT-SENSOR",
            timestamp=time.time(),
            wind_knots=15.0,
            wave_height_m=1.2,
            battery_pct=65.0,
            obstacle_distance_m=50.0,
            sensor_confidence=0.22,
            context_vector=[0.30, 0.24, 0.65, 0.50],
        ),
    ]

    scenario_outputs = [asdict(engine.run_cycle(pkt)) for pkt in scenarios]

    tracemalloc.start()
    latencies: List[float] = []
    for i in range(iterations):
        pkt = scenarios[i % len(scenarios)]
        res = engine.run_cycle(pkt)
        latencies.append(res.latency_ms)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    metrics = {
        "total_cycles": iterations,
        "mean_latency_ms": round(statistics.mean(latencies), 4),
        "p95_latency_ms": round(sorted(latencies)[int(iterations * 0.95) - 1], 4),
        "max_latency_ms": round(max(latencies), 4),
        "iact_5scp_budget_ms": engine.IACT_5SCP_BUDGET_MS,
        "within_5scp_budget": max(latencies) < engine.IACT_5SCP_BUDGET_MS,
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
        "guard_interceptions_in_scenarios": sum(
            1 for item in scenario_outputs if not item["guard_passed"]
        ),
    }

    report = {
        "protocol": "IACT-AEP v1.0",
        "optimizer": "CECANP-0.54",
        "timing_standard": "IACT-5SCP",
        "performance_metrics": metrics,
        "scenario_results": scenario_outputs,
    }

    with open("benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    summary = run_benchmark_suite(iterations=1000)
    print("=== IACT-AEP v1.0 BENCHMARK SUMMARY ===")
    for k, v in summary["performance_metrics"].items():
        print(f"  {k}: {v}")
    print("\n=== SCENARIO VERIFICATION ===")
    for sc in summary["scenario_results"]:
        status = "PASS" if sc["guard_passed"] else "BLOCKED BY GUARD"
        print(f"  [{sc['packet_id']}] -> {status} | Action: {sc['actuated_command']} | {sc['guard_reason']}")
    print("\nSaved full report to benchmark_results.json")
