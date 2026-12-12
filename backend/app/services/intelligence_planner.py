"""Deterministic, bounded request classification and planning for NEXUS."""
import re
from dataclasses import asdict, dataclass

MAX_PLAN_STEPS = 6
MAX_TASK_CHARS = 20000

_NEGATION_PATTERN = re.compile(
    r"\b(?:not|never|avoid|without|don't|do not|doesn't|didn't|won't|can't)\b"
    r"(?:\W+\w+){0,4}\W*$",
    re.IGNORECASE,
)


def _has_unnegated_phrase(text: str, phrase: str) -> bool:
    """Ignore a signal when it is immediately preceded by a clear negation."""
    for match in re.finditer(re.escape(phrase), text, flags=re.IGNORECASE):
        preceding = text[max(0, match.start() - 60):match.start()]
        if not _NEGATION_PATTERN.search(preceding):
            return True
    return False

@dataclass(frozen=True)
class PlanStep:
    id: str
    title: str
    purpose: str
    depends_on: list[str]

@dataclass(frozen=True)
class IntelligencePlan:
    request_type: str
    complexity: str
    risk_level: str
    route: str
    rationale: str
    steps: list[PlanStep]
    acceptance_criteria: list[str]
    limits: dict[str, int]

    def to_dict(self) -> dict:
        return asdict(self)


def classify_request(content: str) -> IntelligencePlan:
    """Use transparent lexical signals; never infer user traits."""
    text = content.strip()
    lower = text.lower()
    if not text:
        raise ValueError("Request content cannot be blank.")
    if len(text) > MAX_TASK_CHARS:
        raise ValueError("Request exceeds the planning input limit.")

    risk_terms = {
        "high": ("delete all", "drop database", "publish publicly", "send payment",
                 "change password", "deploy to production", "purchase"),
        "elevated": ("medical diagnosis", "legal advice", "investment", "security exploit",
                     "credentials", "personal data"),
    }
    risk = "low"
    for level, terms in risk_terms.items():
        if any(_has_unnegated_phrase(lower, term) for term in terms):
            risk = level
            break

    action_terms = ("build", "implement", "develop", "create", "design", "debug",
                    "analyze", "research", "compare", "plan", "integrate", "deploy")
    multi_terms = ("step by step", "complete project", "end to end", "full system",
                   "architecture", "workflow", "multiple", "phase")
    action_hits = sum(1 for term in action_terms if _has_unnegated_phrase(lower, term))
    multi_hit = any(_has_unnegated_phrase(lower, term) for term in multi_terms)
    long_request = len(text) > 420
    complex_request = action_hits >= 2 or multi_hit or long_request

    if complex_request:
        request_type = "multi_step"
        complexity = "high" if action_hits >= 3 or long_request else "medium"
        route = "planned"
        titles = [
            ("Understand requirements", "Extract the requested outcome, constraints, and unknowns."),
            ("Design an approach", "Choose a bounded approach and define dependencies."),
            ("Produce the work", "Create the requested deliverable within available capabilities."),
            ("Validate the result", "Check the deliverable and disclose limitations."),
        ]
        steps = [PlanStep(f"step_{i+1}", title, purpose, [f"step_{i}"] if i > 1 else [])
                 for i, (title, purpose) in enumerate(titles[:MAX_PLAN_STEPS])]
        criteria = ["The requested outcome is addressed.",
                    "Important assumptions and unresolved questions are stated.",
                    "The result is checked and limitations are disclosed."]
        rationale = "Multiple work signals or broad scope justify a bounded plan."
    else:
        request_type, complexity, route = "direct", "low", "direct"
        steps = []
        criteria = ["Answer the request clearly and accurately."]
        rationale = "A direct response is sufficient; multi-step orchestration is unnecessary."

    return IntelligencePlan(
        request_type=request_type, complexity=complexity, risk_level=risk,
        route=route, rationale=rationale, steps=steps,
        acceptance_criteria=criteria,
        limits={"max_steps": MAX_PLAN_STEPS, "max_context_messages": 20,
                "max_provider_calls": 1, "max_input_characters": MAX_TASK_CHARS},
    )
