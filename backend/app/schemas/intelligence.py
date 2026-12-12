"""Typed API schemas for inspectable NEXUS intelligence plans."""
from typing import Literal
from pydantic import BaseModel, Field

class PlanStepRead(BaseModel):
    id: str
    title: str
    purpose: str
    depends_on: list[str] = Field(default_factory=list)

class IntelligencePlanRead(BaseModel):
    request_type: Literal["direct", "multi_step"]
    complexity: Literal["low", "medium", "high"]
    risk_level: Literal["low", "elevated", "high"]
    route: Literal["direct", "planned"]
    rationale: str
    steps: list[PlanStepRead] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    limits: dict[str, int] = Field(default_factory=dict)
