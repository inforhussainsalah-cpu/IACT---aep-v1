"""
IACT-AEP v1.0 FastAPI Web Service (Render-Ready)
Exposes both:
- IACT Core Algorithm endpoints (/iact/demo, POST /iact/evaluate)
- Unified 5-Layer IACT-AEP endpoints (/aep/demo, POST /aep/cycle)
Includes Pydantic validation, optional X-API-Key auth, sliding-window rate limiting, and CORS.
"""

from __future__ import annotations

import os
import secrets
import time
from collections import defaultdict, deque
from typing import Any, Deque, Dict, List, Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from iact_aep_v1 import IACTAutonomousEngine
from iact_algorithm import (
    EvidenceNode,
    GovernancePolicy,
    Hypothesis,
    IACTAlgorithm,
    IACTConfig,
)

# ==============================================================================
# 1. ENVIRONMENT CONFIGURATION (SET IN RENDER ENVIRONMENT VARIABLES)
# ==============================================================================

API_KEY = os.getenv("IACT_API_KEY", "").strip()
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))
RAW_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").strip()
ALLOWED_ORIGINS = (
    ["*"]
    if RAW_ORIGINS == "*"
    else [origin.strip() for origin in RAW_ORIGINS.split(",") if origin.strip()]
)

app = FastAPI(
    title="IACT-AEP v1.0 Core Algorithm API",
    description="Deterministic, evidence-governed Integrative Associative Cognition engine and 5-layer AEP stack.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


# ==============================================================================
# 2. SECURITY: RATE LIMITER & API KEY VERIFICATION
# ==============================================================================

_request_log: Dict[str, Deque[float]] = defaultdict(deque)
_WINDOW_SECONDS = 60.0


def enforce_rate_limit(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for")
    client_ip = (
        forwarded.split(",")[0].strip()
        if forwarded
        else (request.client.host if request.client else "unknown")
    )
    now = time.monotonic()
    timestamps = _request_log[client_ip]

    while timestamps and (now - timestamps[0]) > _WINDOW_SECONDS:
        timestamps.popleft()

    if len(timestamps) >= RATE_LIMIT_PER_MIN:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded ({RATE_LIMIT_PER_MIN} requests/minute). Try again shortly.",
        )

    timestamps.append(now)


def verify_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    """If IACT_API_KEY is set on Render, require matching X-API-Key header."""
    if not API_KEY:
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )


# ==============================================================================
# 3. REQUEST SCHEMAS
# ==============================================================================

class EvidenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)
    reliability: float = Field(..., ge=0.0, le=1.0)
    relevance: float = Field(..., ge=0.0, le=1.0)
    age_days: float = Field(..., ge=0.0)
    polarity: Literal[-1, 1]
    target_hypothesis_id: str = Field(..., min_length=1)
    source_ref: str = ""


class HypothesisInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    prior_confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    risk_level: float = Field(default=0.2, ge=0.0, le=1.0)


class ConfigInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    weight_reliability: float = Field(default=0.45, ge=0.0, le=1.0)
    weight_relevance: float = Field(default=0.35, ge=0.0, le=1.0)
    weight_recency: float = Field(default=0.20, ge=0.0, le=1.0)
    recency_decay_lambda: float = Field(default=0.01, ge=0.0)
    alpha: float = Field(default=0.50, ge=0.0, lt=1.0)
    epsilon: float = Field(default=1e-6, gt=0.0)
    max_iterations: int = Field(default=100, ge=1, le=1000)
    timeout_ms: float = Field(default=5000.0, gt=0.0, le=30000.0)


class PolicyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_approval_score: float = Field(default=0.65, ge=0.0, le=1.0)
    max_contradiction_ratio: float = Field(default=0.35, ge=0.0, le=1.0)
    high_risk_human_review_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    min_evidence_count: int = Field(default=1, ge=0)


class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hypotheses: List[HypothesisInput] = Field(..., min_length=1, max_length=100)
    evidence: List[EvidenceInput] = Field(default_factory=list, max_length=500)
    config: Optional[ConfigInput] = None
    policy: Optional[PolicyInput] = None


class AEPCycleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    system_id: str = Field(default="autonomous-node-01", min_length=1)
    domain: str = Field(default="autonomous-engineering", min_length=1)
    concept: str = Field(..., min_length=1)
    sensor_telemetry: Dict[str, Any] = Field(default_factory=dict)
    context_tags: List[str] = Field(default_factory=list, max_length=50)
    config: Optional[ConfigInput] = None
    policy: Optional[PolicyInput] = None


# ==============================================================================
# 4. ENDPOINTS
# ==============================================================================

@app.get("/")
def root():
    return {
        "service": "IACT-AEP v1.0 Core Algorithm API",
        "status": "online",
        "auth_enabled": bool(API_KEY),
        "rate_limit_per_min": RATE_LIMIT_PER_MIN,
        "endpoints": {
            "health": "/health",
            "iact_demo": "/iact/demo",
            "iact_evaluate": "POST /iact/evaluate",
            "aep_demo": "/aep/demo",
            "aep_cycle": "POST /aep/cycle",
            "interactive_docs": "/docs",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok", "engine": "IACTAlgorithm+IACT-AEP-v1.0"}


@app.get("/iact/demo", dependencies=[Depends(enforce_rate_limit)])
def run_iact_demo():
    demo_hyps = [
        Hypothesis("H1", "Deploy Maritime Route A", prior_confidence=0.55, risk_level=0.30),
        Hypothesis("H2", "Deploy Maritime Route B", prior_confidence=0.50, risk_level=0.80),
    ]
    demo_ev = [
        EvidenceNode("E1", ("weather", "wind", "safety"), 0.90, 0.85, 1.0, +1, "H1", "MET-Report-01"),
        EvidenceNode("E2", ("weather", "visibility", "fuel"), 0.80, 0.75, 2.0, +1, "H1", "Sensor-04"),
        EvidenceNode("E3", ("wind", "wave", "safety"), 0.65, 0.70, 0.5, -1, "H1", "Buoy-09"),
        EvidenceNode("E4", ("fuel", "speed", "cost"), 0.85, 0.90, 1.0, +1, "H2", "Telemetry-12"),
    ]
    result = IACTAlgorithm().run(demo_hyps, demo_ev)
    return result.to_dict()


@app.post(
    "/iact/evaluate",
    dependencies=[Depends(enforce_rate_limit), Depends(verify_api_key)],
)
def evaluate_iact(payload: EvaluationRequest):
    try:
        cfg = IACTConfig(**payload.config.model_dump()) if payload.config else IACTConfig()
        pol = GovernancePolicy(**payload.policy.model_dump()) if payload.policy else GovernancePolicy()

        hyps = [Hypothesis(**h.model_dump()) for h in payload.hypotheses]
        evs = [
            EvidenceNode(
                id=e.id,
                tags=tuple(e.tags),
                reliability=e.reliability,
                relevance=e.relevance,
                age_days=e.age_days,
                polarity=e.polarity,
                target_hypothesis_id=e.target_hypothesis_id,
                source_ref=e.source_ref,
            )
            for e in payload.evidence
        ]

        result = IACTAlgorithm(config=cfg, policy=pol).run(hyps, evs)
        return result.to_dict()
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/aep/demo", dependencies=[Depends(enforce_rate_limit)])
def run_aep_demo():
    engine = IACTAutonomousEngine(system_id="vessel-proto-01")
    return engine.run_cycle(
        concept="Cross-current drift detected during autonomous coastal transit",
        sensor_telemetry={"current_knots": 3.4, "battery_pct": 84, "core_temp_c": 41},
        context_tags=["high_current", "drift", "marine"],
    )


@app.post(
    "/aep/cycle",
    dependencies=[Depends(enforce_rate_limit), Depends(verify_api_key)],
)
def run_aep_cycle(payload: AEPCycleRequest):
    try:
        for key in ("core_temp_c", "battery_pct"):
            if key in payload.sensor_telemetry and (
                not isinstance(payload.sensor_telemetry[key], (int, float))
                or isinstance(payload.sensor_telemetry[key], bool)
            ):
                raise ValueError(f"sensor_telemetry.{key} must be a number.")

        cfg = IACTConfig(**payload.config.model_dump()) if payload.config else None
        pol = GovernancePolicy(**payload.policy.model_dump()) if payload.policy else None

        engine = IACTAutonomousEngine(
            system_id=payload.system_id,
            domain=payload.domain,
            config=cfg,
            policy=pol,
        )
        return engine.run_cycle(
            concept=payload.concept,
            sensor_telemetry=payload.sensor_telemetry,
            context_tags=payload.context_tags,
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
