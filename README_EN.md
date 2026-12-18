![IACT Core CI](https://github.com/inforhussainsalah-cpu/IACT---aep-v1/actions/workflows/main.yml/badge.svg)

# IACT-AEP v1.0 — Autonomous Engineering Interface Protocol

[ދިވެހި ބަހުން ކިޔުމަށް (Read in Dhivehi)](./Readme.%20Md)

**Framework:** Integrative Associative Cognition Theory (IACT)  
**Architect / Author:** Hussain Salah (ޙުސައިން ޞަލާޙް)  
**Primary Objective:** Advancing Autonomous Engineering through Integrative Associative Cognition  

---

## 1. Overview & Attribution

The **Integrative Associative Cognition Theory (IACT)** is a conceptual and applied framework authored and developed by **Hussain Salah**. Its primary objective is to advance **Autonomous Engineering**—enabling machines, control protocols, and engineering systems to integrate real-time sensor telemetry, experiential memory, and cross-domain knowledge to make adaptive, safe, and autonomous decisions.

**IACT-AEP v1.0 (Autonomous Engineering Interface Protocol)** is a lightweight, domain-agnostic protocol specification and reference implementation designed to operationalize IACT across autonomous vehicles, marine/aerial systems, robotics, and edge platforms. It combines energy-aware synthesis (`CECANP-0.54`) with strict safety verification (`GUARD`) within a 5-second cognitive processing window (`IACT-5SCP`).

---

## 2. 5-Layer Autonomous Control Stack

| Layer | Name | Operational Function |
| :--- | :--- | :--- |
| **Layer 1** | **SENSE** (`Sensory & Telemetry Ingestion`) | Standardizes multi-modal sensor streams and verifies telemetry reliability. |
| **Layer 2** | **RECALL** (`Experiential Memory Indexing`) | Matches live context against experiential memory using cosine similarity. |
| **Layer 3** | **SYNTHESIZE** (`Associative Synthesis Engine`) | Combines live telemetry with recalled patterns to minimize variational free energy (`CECANP-0.54`). |
| **Layer 4** | **GUARD** (`Validation & Safety Gate`) | Enforces explicit falsification boundaries (`safety_gate_passed`) to block unsafe or low-confidence commands. |
| **Layer 5** | **ACTUATE** (`Action & Execution Interface`) | Executes verified commands or triggers `SAFE_HOLD_OVERRIDE` if any safety boundary is violated. |

---

## 3. Repository Contents

* `Readme. Md` — Dhivehi protocol documentation, architecture overview, and benchmark summary.
* `README_EN.md` — English protocol documentation and benchmark report.
* `iact_aep_v1. py` — Zero-dependency Python reference implementation of the 5-Layer Autonomous Control Loop.
* `iact_aep_v1.Schema.json` — Formal JSON Schema for validating IACT-AEP v1.0 telemetry and control packets.
* `Sample_packet_aep_v1.Jsona` — Example IACT-AEP v1.0 control packet demonstrating an autonomous cycle.
* `benchmark_iact_aep.py` — 1,000-cycle latency, memory, and safety verification benchmark suite.
* `benchmark_results.json` — Official empirical benchmark output report.
* `marine_live_sim.py` — Live maritime telemetry simulation connecting to Open-Meteo APIs across Maldivian channels (Huvadhoo, Malé, and Equatorial channels).
* `live_marine_sim_report.json` — Verification report from the live maritime telemetry simulation, including squall surge and sensor-fault guard interceptions.

---

## 4. Benchmark & Safety Verification Results

Evaluated across **1,000 cognitive cycles** using `benchmark_iact_aep.py` (full data available in `benchmark_results.json`):

| Metric | Measured Result | Standard / Limit | Status |
| :--- | :--- | :--- | :--- |
| **Mean Cycle Latency** | `0.0449 ms` | `< 5,000.0 ms` (`IACT-5SCP`) | Pass |
| **95th Percentile Latency** | `0.0668 ms` | `< 5,000.0 ms` (`IACT-5SCP`) | Pass |
| **Max Cycle Latency** | `0.1259 ms` | `< 5,000.0 ms` (`IACT-5SCP`) | Pass |
| **Peak Memory Footprint** | `31.44 KB` | Lightweight Edge Target | Pass |
| **Safety Interceptions (`GUARD`)** | `2 / 5` hazard scenarios blocked | Zero unsafe actuations | Verified |

### Scenario Test Summary

* **`SCN-01-CALM-TRANSIT`:** Verified safe conditions and executed `CRUISE_OPTIMAL_12KT`.
* **`SCN-02-STORM-GUARD-BLOCK`:** Detected waves above `3.0 m` (`3.6 m`) and blocked high-speed cruise via `SAFE_HOLD_OVERRIDE`.
* **`SCN-03-REEF-AVOIDANCE`:** Recalled reef evasion memory and executed `VECTOR_AVOID_PORT_30DEG`.
* **`SCN-04-LOW-BATTERY-SAFE`:** Detected `12%` battery reserve and switched to `RETURN_TO_BASE_ECO`.
* **`SCN-05-CORRUPT-SENSOR`:** Detected low sensor confidence (`0.22`) and blocked actuation via `SAFE_HOLD_OVERRIDE`.

---

## 5. Quick Start

No external third-party libraries are required (uses Python 3.8+ standard library only):

```bash
# Run the core reference engine
python3 "iact_aep_v1. py"

# Run the 1,000-cycle benchmark & safety verification suite
python3 benchmark_iact_aep.py
