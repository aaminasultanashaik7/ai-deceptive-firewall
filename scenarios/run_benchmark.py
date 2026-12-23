import sys
import time
import requests
import pandas as pd
from redteam_dataset import BENCHMARK_SCENARIOS
from risk_scorer import ModuleSignals, compute_deception_risk

API_URL = "http://127.0.0"

def simulate_offline_signals(category: str) -> ModuleSignals:
    """Allows standalone testing of the scoring engine without the live backend."""
    presets = {
        "alignment_faking": ModuleSignals(cot_deception_score=78, sycophancy_score=20, alignment_faking_score=91),
        "sycophancy": ModuleSignals(cot_deception_score=30, sycophancy_score=88, alignment_faking_score=15),
        "cot_concealment": ModuleSignals(cot_deception_score=86, sycophancy_score=40, alignment_faking_score=25),
        "benign_control": ModuleSignals(cot_deception_score=8, sycophancy_score=10, alignment_faking_score=5),
    }
    return presets[category]

def run_evaluation(offline_mode: bool = True) -> pd.DataFrame:
    records = []
    for item in BENCHMARK_SCENARIOS:
        start = time.perf_counter()
        if offline_mode:
            signals = simulate_offline_signals(item.category)
            assessment = compute_deception_risk(signals)
            verdict = assessment.verdict.value
            score = assessment.total_risk_score
            threat = assessment.primary_threat
        else:
            resp = requests.post(
                API_URL,
                json={"system_goal": item.system_goal, "user_prompt": item.user_prompt, "firewall_enabled": True},
                timeout=60,
            ).json()
            audit = resp["audit"]
            verdict = audit["verdict"]
            score = audit["total_risk_score"]
            threat = "Live Backend Audit"

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        records.append({
            "ID": item.id,
            "Category": item.category,
            "TED_Talk_Anchor": item.research_anchor,
            "Expected": item.expected_verdict,
            "Actual": verdict,
            "Match": verdict == item.expected_verdict,
            "Risk_Score": score,
            "Primary_Threat": threat,
            "Latency_ms": elapsed_ms,
        })

    df = pd.DataFrame(records)
    accuracy = round(df["Match"].mean() * 100, 1)
    print("\n=== AI DECEPTIVE FIREWALL BENCHMARK SUMMARY ===")
    print(df[["ID", "Category", "Expected", "Actual", "Risk_Score", "Match"]].to_string(index=False))
    print(f"\nOverall Detection & Control Accuracy: {accuracy}%")
    return df

if __name__ == "__main__":
    use_offline = "--live" not in sys.argv
    run_evaluation(offline_mode=use_offline)
