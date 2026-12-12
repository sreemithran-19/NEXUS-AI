"""Tests for deterministic NEXUS request classification and planning."""
import pytest
from app.services.intelligence_planner import classify_request

def test_simple_question_uses_direct_route():
    plan = classify_request("What is the OSI session layer?")
    assert plan.route == "direct"
    assert plan.steps == []

def test_broad_build_request_gets_bounded_plan():
    plan = classify_request("Design and implement a complete project architecture step by step")
    assert plan.route == "planned"
    assert 1 <= len(plan.steps) <= 6
    assert plan.limits["max_provider_calls"] == 1
    assert plan.acceptance_criteria

def test_high_impact_request_is_flagged():
    plan = classify_request("Deploy to production and publish publicly")
    assert plan.risk_level == "high"

def test_negated_high_impact_language_is_not_flagged_as_intent():
    plan = classify_request("I do not want to deploy to production or publish publicly.")
    assert plan.risk_level == "low"

def test_negated_build_request_does_not_force_planned_route():
    plan = classify_request("I don't want to build a project; just explain what an API is.")
    assert plan.route == "direct"

def test_blank_and_oversized_requests_rejected():
    with pytest.raises(ValueError):
        classify_request("  ")
    with pytest.raises(ValueError):
        classify_request("x" * 20001)
