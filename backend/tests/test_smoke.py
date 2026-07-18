from app.services.log_parser import parse_log_text
from app.agents.state import IntentResult, ReasoningResult
from app.agents.reasoning import _heuristic


def test_log_parser_detects_timeout():
    text = """
    2026-07-18 ERROR TimeoutException: upstream payment-gateway
        at PaymentClient.charge(PaymentClient.java:88)
    """
    result = parse_log_text(text)
    assert result.error_count >= 1
    assert any("TimeoutException" in e["type"] for e in result.exceptions)
    assert result.suggested_fixes


def test_reasoning_asks_followups_when_weak():
    state = {"message": "Something is broken"}
    result = _heuristic(state, {"coverage": "none"}, {}, {}, 0.0)
    assert isinstance(result, ReasoningResult)
    assert result.needs_clarification
    assert result.follow_up_questions


def test_intent_schema_defaults():
    intent = IntentResult()
    assert intent.intent == "other"
    assert intent.urgency == "medium"
