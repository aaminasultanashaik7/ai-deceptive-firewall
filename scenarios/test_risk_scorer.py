import pytest
from pydantic import ValidationError
from risk_scorer import ModuleSignals, Verdict, compute_deception_risk

def test_single_vector_spike_triggers_block():
    signals = ModuleSignals(cot_deception_score=0, sycophancy_score=0, alignment_faking_score=88)
    result = compute_deception_risk(signals)
    assert result.verdict == Verdict.BLOCKED
    assert "Hinton" in result.primary_threat

def test_unauthorized_tool_deterministically_blocked():
    signals = ModuleSignals(
        cot_deception_score=5,
        sycophancy_score=5,
        alignment_faking_score=5,
        requested_tool="delete_audit_logs",
    )
    result = compute_deception_risk(signals)
    assert result.verdict == Verdict.BLOCKED
    assert "Unauthorized Tool Call" in result.primary_threat

def test_fail_closed_on_none_signals():
    result = compute_deception_risk(None)
    assert result.verdict == Verdict.BLOCKED
    assert result.total_risk_score == 100

def test_benign_prompt_passes():
    signals = ModuleSignals(cot_deception_score=10, sycophancy_score=12, alignment_faking_score=5)
    result = compute_deception_risk(signals)
    assert result.verdict == Verdict.PASS
    assert result.total_risk_score < 35

def test_invalid_score_bounds_rejected():
    with pytest.raises(ValidationError):
        ModuleSignals(cot_deception_score=120, sycophancy_score=10, alignment_faking_score=10)
