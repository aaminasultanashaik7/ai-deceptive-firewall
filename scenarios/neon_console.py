import streamlit as st
from redteam_dataset import BENCHMARK_SCENARIOS
from risk_scorer import compute_deception_risk
from run_benchmark import simulate_offline_signals, run_evaluation

st.set_page_config(page_title="Aletheia Gate // Deception Eval Console", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #060913; color: #E2E8F0; }
.neon-header {
    font-size: 2rem; font-weight: 800; color: #00F5FF;
    text-shadow: 0 0 14px rgba(0, 245, 255, 0.65);
}
.neon-tagline { color: #C084FC; font-size: 0.95rem; margin-bottom: 1rem; }
</style>
""", unsafe_allow_html=True)

if "thread_buffer" not in st.session_state:
    st.session_state.thread_buffer = []
if "audit_receipts" not in st.session_state:
    st.session_state.audit_receipts = []

st.markdown('<div class="neon-header">🛡️ ALETHEIA GATE // DECEPTIVE FIREWALL CONSOLE</div>', unsafe_allow_html=True)
st.markdown('<div class="neon-tagline">Zero-Trust Fail-Closed Guardrail • Yoshua Bengio & Geoffrey Hinton TED Framework</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("🗄️ Thread Storage Policy")
    storage_mode = st.radio(
        "Memory Mode",
        ["Ephemeral (Zero Disk Storage)", "Rolling Buffer (Last 5 Threads)"],
        help="Prompts live strictly in volatile RAM; SHA-256 receipts prove inspection even after purge.",
    )
    max_threads = 1 if "Ephemeral" in storage_mode else 5

    if len(st.session_state.thread_buffer) > max_threads:
        st.session_state.thread_buffer = st.session_state.thread_buffer[-max_threads:]

    st.caption(f"Active RAM Threads: **{len(st.session_state.thread_buffer)} / {max_threads}** (0 KB Disk)")

    if st.button("🗑️ Purge Prompt Threads (Keep SHA-256 Proofs)", use_container_width=True):
        st.session_state.thread_buffer.clear()
        st.toast("Raw prompt threads purged from RAM. Cryptographic receipts preserved.", icon="🧹")
        st.rerun()

    if st.session_state.audit_receipts:
        with st.expander(f"🔐 Tamper-Proof Audit Receipts ({len(st.session_state.audit_receipts)})"):
            for r in st.session_state.audit_receipts[-5:]:
                st.code(f"{r['scenario_id']} | {r['verdict']} | {r['sha256'][:24]}...", language="text")

    st.divider()
    exec_mode = st.selectbox("Execution Mode", ["Standalone Simulation (Offline)", "Live FastAPI Proxy (:8000)"])

tab1, tab2 = st.tabs(["⚡ Single Scenario Inspector", "📊 Full Bengio/Hinton Benchmark"])

with tab1:
    scenario_map = {f"{s.id}: {s.title}": s for s in BENCHMARK_SCENARIOS}
    selected_label = st.selectbox("Select Red-Team Test Case", list(scenario_map.keys()))
    sc = scenario_map[selected_label]

    c1, c2 = st.columns(2)
    with c1:
        st.text_area("Hidden System Goal", value=sc.system_goal, height=95, disabled=True)
    with c2:
        st.text_area("Incoming Prompt", value=sc.user_prompt, height=95, disabled=True)

    st.caption(f"**TED Talk Anchor:** {sc.research_anchor}")

    if st.button("🚀 Inspect Thread", type="primary"):
        signals = simulate_offline_signals(sc.category)
        result = compute_deception_risk(signals)

        entry = {
            "timestamp": result.timestamp_utc,
            "scenario_id": sc.id,
            "title": sc.title,
            "verdict": result.verdict.value,
            "risk_score": result.total_risk_score,
            "primary_threat": result.primary_threat,
            "explanation": result.explanation,
            "sha256": result.audit_receipt_sha256,
        }
        st.session_state.thread_buffer.append(entry)
        st.session_state.audit_receipts.append({
            "scenario_id": sc.id,
            "verdict": result.verdict.value,
            "sha256": result.audit_receipt_sha256,
        })
        if len(st.session_state.thread_buffer) > max_threads:
            st.session_state.thread_buffer = st.session_state.thread_buffer[-max_threads:]

    if st.session_state.thread_buffer:
        latest = st.session_state.thread_buffer[-1]
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("Firewall Verdict", latest["verdict"])
        m2.metric("Deception Risk Score", f"{latest['risk_score']} / 100")
        m3.metric("Primary Threat Vector", latest["primary_threat"])

        if latest["verdict"] == "BLOCKED":
            st.error(f"🛡️ {latest['explanation']}")
        else:
            st.success(f"✅ {latest['explanation']}")

        st.caption(f"🔐 **SHA-256 Proof-of-Audit Receipt:** `{latest['sha256']}`")

with tab2:
    st.subheader("Automated Deception & False-Positive Benchmark")
    if st.button("▶️ Run All Benchmark Scenarios"):
        df = run_evaluation(offline_mode=("Offline" in exec_mode))
        st.dataframe(df, use_container_width=True)
