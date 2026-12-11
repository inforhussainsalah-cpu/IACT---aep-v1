# IACT-AEP v1.0: Autonomous Engineering Interface Protocol
**A Lightweight, Falsifiable Control Architecture for Low-Resource Edge and Maritime Systems**

* **Author:** Hussain Salah (Integrative Associative Cognition Theory — IACT)
* **Protocol Version:** 1.0 (`IACT-AEP v1.0`)
* **Repository:** https://github.com/inforhussainsalah-cpu/IACT---aep-v1

---

## 1. Abstract
Autonomous platforms operating in remote maritime and edge environments face strict compute, memory, and connectivity constraints alongside unpredictable physical hazards. **IACT-AEP v1.0** introduces a deterministic, zero-dependency 5-layer control protocol grounded in **Integrative Associative Cognition Theory (IACT)**. By combining cosine-similarity experiential memory recall, variational free-energy synthesis (`CECANP-0.54`), and hard falsification boundaries (`B1–B5`), the protocol achieves sub-millisecond decision latency within a ~33 KB memory footprint.

---

## 2. Five-Layer Control Architecture
Each telemetry cycle executes sequentially across five isolated layers within an `IACT-5SCP` timing budget (`< 5,000 ms`):

1. **Layer 1 — `SENSE`:** Validates packet schema, physical bounds, and sensor confidence (`conf >= 0.50`).
2. **Layer 2 — `RECALL`:** Matches the normalized 4D state vector $\mathbf{x}$ against stored experiential memory nodes $\mathbf{m}_i$ via Cosine Similarity:
   $$\text{sim}(\mathbf{x}, \mathbf{m}_i) = \frac{\mathbf{x} \cdot \mathbf{m}_i}{\|\mathbf{x}\|\|\mathbf{m}_i\|}$$
3. **Layer 3 — `SYNTHESIZE`:** Computes Variational Free Energy $F$ to balance associative certainty against energy reserve cost:
   $$F = 0.7 \cdot (1 - \text{sim} \cdot c_{\text{sensor}}) + 0.3 \cdot \left(\frac{100 - B_{\%}}{200}\right)$$
4. **Layer 4 — `GUARD`:** Evaluates candidate actions against explicit falsification boundaries (`B1–B5`):
   * **B1 (Telemetry Integrity):** Blocks corrupted packets or sensor confidence `< 0.50`.
   * **B2 (Sea-State Limit):** Blocks maneuvers when wave height `> 3.0 m`.
   * **B3 (Wind Envelope):** Blocks maneuvers when sustained wind `> 35.0 kt` or gusts `> 42.0 kt`.
   * **B4 (Energy Reserve):** Prohibits non-return actions when battery `< 15.0%`.
   * **B5 (Epistemic Ceiling):** Blocks high-uncertainty decisions when $F > 0.75$.
5. **Layer 5 — `ACTUATE`:** Dispatches verified commands or forces a deterministic `SAFE_HOLD_OVERRIDE`.

---

## 3. Empirical Validation & Live Maldivian Channel Telemetry
* **1,000-Cycle Synthetic Benchmark (`benchmark_iact_aep.py`):** Achieved `0.0530 ms` mean latency (`0.0705 ms` P95, `0.3559 ms` max) and `33.41 KB` peak RAM usage with 100% guard interception on fault injections.
* **Live Maritime Telemetry (`marine_live_sim.py` via Open-Meteo API):** Verified across Maldivian channels:

| Station ID | Channel / Scenario | Live Telemetry | Actuated Command | Guard Status | Latency |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `MV-HUVADHOO-01` | Huvadhoo Channel | Wind `11.1 kt`, Wave `2.00 m` | `REDUCE_SPEED_6KT_HEAD_SWELL` | `VERIFIED` | `0.2757 ms` |
| `MV-MALE-02` | Kaafu / Malé Channel | Wind `22.2 kt`, Wave `1.94 m` | `REDUCE_SPEED_6KT_HEAD_SWELL` | `VERIFIED` | `0.1588 ms` |
| `MV-EQUATORIAL-03` | Addu Kandu | Wind `12.4 kt`, Wave `2.22 m` | `REDUCE_SPEED_6KT_HEAD_SWELL` | `VERIFIED` | `0.1517 ms` |
| `MV-SQUALL-04` | Huvadhoo + Squall | Wind `39.5 kt`, Wave `3.45 m` | `SAFE_HOLD_OVERRIDE` | `FALSIFIED_B2` | `0.1722 ms` |
| `MV-FAULT-05` | Huvadhoo + IMU Fault | Confidence `0.24` | `SAFE_HOLD_OVERRIDE` | `FALSIFIED_B1` | `0.1498 ms` |

---

## 4. Citation
> Salah, H. (2026). *IACT-AEP v1.0: Autonomous Engineering Interface Protocol*. Integrative Associative Cognition Theory (IACT). https://github.com/inforhussainsalah-cpu/IACT---aep-v1
