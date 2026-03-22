"""
Signal Scout AI — Streamlit Frontend
Two-tab dashboard: Homeowner Intake + Contractor Directory + Escrow Tracker

Run with: streamlit run app.py
"""

from __future__ import annotations

import time
import requests
import streamlit as st
import pandas as pd
from datetime import datetime

API = "http://localhost:8000"

# ─────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="Signal Scout AI",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# Custom CSS — dark industrial theme
# ─────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
    background-color: #0d0f14;
    color: #e2e8f0;
}
.main { background-color: #0d0f14; }

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #111318;
    border-right: 1px solid #1e2330;
}

/* Cards */
.signal-card {
    background: linear-gradient(135deg, #141720 0%, #1a1e2e 100%);
    border: 1px solid #2a3050;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1rem;
}
.signal-card-title {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    color: #64748b;
    text-transform: uppercase;
    margin-bottom: 0.25rem;
}
.signal-card-value {
    font-size: 1.6rem;
    font-weight: 700;
    color: #38bdf8;
    font-family: 'JetBrains Mono', monospace;
}

/* Status pills */
.pill {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 99px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.05em;
}
.pill-pending   { background:#1e2a1e; color:#4ade80; border:1px solid #166534; }
.pill-matched   { background:#1e2440; color:#60a5fa; border:1px solid #1e40af; }
.pill-accepted  { background:#2a1e40; color:#c084fc; border:1px solid #6b21a8; }
.pill-funded    { background:#2a2010; color:#fbbf24; border:1px solid #92400e; }
.pill-completed { background:#0f2020; color:#34d399; border:1px solid #065f46; }
.pill-released  { background:#111820; color:#818cf8; border:1px solid #3730a3; }

/* Headings */
h1, h2, h3 { color: #f1f5f9; }

/* Inputs */
.stTextInput input, .stTextArea textarea, .stNumberInput input, .stSelectbox select {
    background-color: #141720 !important;
    border: 1px solid #2a3050 !important;
    color: #e2e8f0 !important;
    border-radius: 8px !important;
}
.stButton > button {
    background: linear-gradient(90deg, #0ea5e9, #6366f1);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    letter-spacing: 0.04em;
    padding: 0.5rem 1.5rem;
    transition: opacity 0.2s;
}
.stButton > button:hover { opacity: 0.85; }

/* Expander */
.streamlit-expanderHeader { background: #141720 !important; }

/* Divider */
hr { border-color: #1e2330; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def api_get(path: str) -> dict | None:
    try:
        r = requests.get(f"{API}{path}", timeout=6)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str, data: dict) -> dict | None:
    try:
        r = requests.post(f"{API}{path}", json=data, timeout=15)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text}")
        return None
    except Exception as e:
        st.error(f"Request failed: {e}")
        return None


def status_pill(status: str) -> str:
    return f'<span class="pill pill-{status}">{status.upper()}</span>'


def money(v: float | None) -> str:
    return f"${v:,.2f}" if v is not None else "—"


# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 📡 Signal Scout AI")
    st.markdown("*Local services, AI-powered*")
    st.divider()

    try:
        health = requests.get(f"{API}/health", timeout=3).json()
        st.success("API: Online")
    except Exception:
        st.error("API: Offline — start main.py")

    st.divider()
    st.caption("Navigation")
    page = st.radio("", [
        "🏠 Submit a Job",
        "🔧 Contractor Directory",
        "📋 Job Board",
        "💰 Escrow Manager",
    ], label_visibility="collapsed")


# ─────────────────────────────────────────────
# Page: Submit a Job
# ─────────────────────────────────────────────

if page == "🏠 Submit a Job":
    st.markdown("# 🏠 Homeowner Intake")
    st.caption("Describe your problem — our AI will parse it and dispatch local contractors instantly.")
    st.divider()

    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("Your Details")
        name    = st.text_input("Full Name", placeholder="Jane Smith")
        phone   = st.text_input("Phone Number", placeholder="+15550001234")
        address = st.text_input("Address", placeholder="123 Maple St, Beverly Hills")
        zip_code = st.text_input("ZIP Code", placeholder="90210", max_chars=5)

        st.subheader("The Problem")
        description = st.text_area(
            "Describe your issue",
            placeholder="My kitchen sink has a slow leak under the cabinet. Water is dripping from the P-trap and there's some water damage to the cabinet floor. Needs fixing ASAP.",
            height=150,
        )
        photo_url = st.text_input("Photo URL (optional)", placeholder="https://...")

        st.subheader("Budget Range")
        bcol1, bcol2 = st.columns(2)
        with bcol1:
            bmin = st.number_input("Minimum ($)", min_value=0, value=150, step=50)
        with bcol2:
            bmax = st.number_input("Maximum ($)", min_value=0, value=500, step=50)

    with col2:
        st.subheader("How it works")
        steps = [
            ("1️⃣", "You describe the problem"),
            ("2️⃣", "AI identifies job type & urgency"),
            ("3️⃣", "Top contractors receive SMS"),
            ("4️⃣", "Contractor accepts the job"),
            ("5️⃣", "Contract & escrow created"),
            ("6️⃣", "Funds released on completion"),
        ]
        for icon, text in steps:
            st.markdown(f"""
            <div class="signal-card" style="padding:0.75rem 1rem;margin-bottom:0.5rem">
                {icon} &nbsp; {text}
            </div>""", unsafe_allow_html=True)

    st.divider()
    if st.button("🚀 Submit Job & Dispatch Contractors", use_container_width=True):
        if not all([name, phone, address, zip_code, description]):
            st.warning("Please fill in all required fields.")
        elif bmax < bmin:
            st.warning("Max budget must be ≥ min budget.")
        else:
            with st.spinner("AI parsing your job and dispatching contractors…"):
                payload = {
                    "homeowner_name": name,
                    "homeowner_phone": phone,
                    "homeowner_address": address,
                    "homeowner_zip": zip_code,
                    "description": description,
                    "budget_min": bmin,
                    "budget_max": bmax,
                    "photo_url": photo_url or None,
                }
                result = api_post("/jobs", payload)

            if result:
                st.success("✅ Job submitted and contractors notified!")

                r1, r2, r3 = st.columns(3)
                r1.metric("Job ID", result["job_id"][:8] + "…")
                r2.metric("Status", result["status"].upper())
                r3.metric("Contractors Notified", len(result.get("contractors_notified", [])))

                if result.get("ai_parse"):
                    st.info(f"🤖 AI Summary: {result['ai_parse']}")

                if result.get("contractors_notified"):
                    st.subheader("Contractors Dispatched")
                    for c in result["contractors_notified"]:
                        cols = st.columns([3, 1, 1])
                        cols[0].write(f"📋 {c['contractor_name']}")
                        cols[1].write(f"Score: **{c['score']}**")
                        cols[2].write("✅ SMS Sent" if c["sms_sent"] else "⚠️ SMS Failed")


# ─────────────────────────────────────────────
# Page: Contractor Directory
# ─────────────────────────────────────────────

elif page == "🔧 Contractor Directory":
    st.markdown("# 🔧 Contractor Directory")
    st.caption("All verified and unverified contractors in the Signal Scout network.")
    st.divider()

    data = api_get("/contractors")
    if data:
        contractors = data["contractors"]

        # Metrics row
        m1, m2, m3, m4 = st.columns(4)
        m1.markdown(f"""<div class="signal-card"><div class="signal-card-title">Total Contractors</div>
        <div class="signal-card-value">{len(contractors)}</div></div>""", unsafe_allow_html=True)
        verified = sum(1 for c in contractors if c.get("is_verified"))
        m2.markdown(f"""<div class="signal-card"><div class="signal-card-title">Verified</div>
        <div class="signal-card-value">{verified}</div></div>""", unsafe_allow_html=True)
        avg_rating = sum(c.get("rating", 0) for c in contractors) / max(len(contractors), 1)
        m3.markdown(f"""<div class="signal-card"><div class="signal-card-title">Avg Rating</div>
        <div class="signal-card-value">{avg_rating:.1f} ★</div></div>""", unsafe_allow_html=True)
        total_jobs = sum(c.get("jobs_completed", 0) for c in contractors)
        m4.markdown(f"""<div class="signal-card"><div class="signal-card-title">Total Jobs Done</div>
        <div class="signal-card-value">{total_jobs:,}</div></div>""", unsafe_allow_html=True)

        # Filter
        specialties = sorted(set(c.get("specialty", "") for c in contractors))
        filt = st.selectbox("Filter by specialty", ["all"] + specialties)

        filtered = contractors if filt == "all" else [c for c in contractors if c.get("specialty") == filt]

        rows = []
        for c in filtered:
            rows.append({
                "Name": c["name"],
                "Business": c["business_name"],
                "Specialty": c["specialty"].title(),
                "Rating": f"{c.get('rating', 0):.1f} ★",
                "Jobs Done": c.get("jobs_completed", 0),
                "Verified": "✅" if c.get("is_verified") else "—",
                "Available": "🟢" if c.get("is_available") else "🔴",
                "Phone": c["phone"],
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
        )


# ─────────────────────────────────────────────
# Page: Job Board
# ─────────────────────────────────────────────

elif page == "📋 Job Board":
    st.markdown("# 📋 Job Board")
    st.caption("All submitted jobs and their current status.")
    st.divider()

    if st.button("🔄 Refresh"):
        st.rerun()

    data = api_get("/jobs")
    if data:
        jobs = data["jobs"]
        if not jobs:
            st.info("No jobs yet. Submit one from the Homeowner Intake page.")
        else:
            st.write(f"**{len(jobs)}** job(s) found")
            for job in jobs:
                status = job.get("status", "pending")
                with st.expander(
                    f"[{status.upper()}]  {job.get('homeowner_name', '?')} — "
                    f"{job.get('job_type', 'unknown').title()}  ·  "
                    f"ZIP {job.get('homeowner_zip', '?')}  ·  "
                    f"${job.get('budget_min', 0):.0f}–${job.get('budget_max', 0):.0f}"
                ):
                    c1, c2, c3 = st.columns(3)
                    c1.write(f"**Job ID:** `{job['id'][:8]}…`")
                    c2.write(f"**Urgency:** {job.get('urgency', '—').upper()}")
                    c3.write(f"**Status:** {status.upper()}")

                    st.write(f"**Description:** {job.get('description', '—')}")
                    if job.get("ai_summary"):
                        st.info(f"🤖 {job['ai_summary']}")
                    if job.get("estimated_materials"):
                        st.write(f"**Estimated Materials:** {job['estimated_materials']}")

                    # Create Contract shortcut
                    if status == "accepted" and job.get("assigned_contractor_id"):
                        st.divider()
                        st.write("**Create Contract**")
                        price = st.number_input(
                            "Agreed Price ($)", min_value=1.0, value=300.0, key=f"price_{job['id']}"
                        )
                        if st.button("📄 Generate Contract", key=f"contract_{job['id']}"):
                            res = api_post("/contracts", {
                                "job_id": job["id"],
                                "contractor_id": job["assigned_contractor_id"],
                                "agreed_price": price,
                            })
                            if res:
                                st.success(f"Contract created: `{res['contract_id'][:8]}…`")
                                st.write(f"Platform fee: {money(res['platform_fee'])} | "
                                         f"Contractor payout: {money(res['contractor_payout'])}")
                                with st.expander("View Contract Text"):
                                    st.text(res.get("contract_text", ""))


# ─────────────────────────────────────────────
# Page: Escrow Manager
# ─────────────────────────────────────────────

elif page == "💰 Escrow Manager":
    st.markdown("# 💰 Escrow Manager")
    st.caption("Track and advance the payment lifecycle for all contracts.")
    st.divider()

    ESCROW_FLOW = ["pending", "funded", "completed", "released"]
    STATUS_COLORS = {
        "pending": "#fbbf24", "funded": "#60a5fa",
        "completed": "#34d399", "released": "#818cf8", "refunded": "#f87171",
    }

    if st.button("🔄 Refresh Contracts"):
        st.rerun()

    data = api_get("/contracts")
    if data:
        contracts = data["contracts"]
        if not contracts:
            st.info("No contracts yet. Accept a job and generate a contract from the Job Board.")
        else:
            # Summary metrics
            m1, m2, m3 = st.columns(3)
            m1.markdown(f"""<div class="signal-card"><div class="signal-card-title">Total Contracts</div>
            <div class="signal-card-value">{len(contracts)}</div></div>""", unsafe_allow_html=True)
            total_val = sum(c.get("agreed_price", 0) for c in contracts)
            m2.markdown(f"""<div class="signal-card"><div class="signal-card-title">Total Value</div>
            <div class="signal-card-value">{money(total_val)}</div></div>""", unsafe_allow_html=True)
            released = sum(1 for c in contracts if c.get("escrow_status") == "released")
            m3.markdown(f"""<div class="signal-card"><div class="signal-card-title">Funds Released</div>
            <div class="signal-card-value">{released}</div></div>""", unsafe_allow_html=True)

            st.divider()

            for contract in contracts:
                escrow = contract.get("escrow_status", "pending")
                cid = contract["id"]

                with st.expander(
                    f"Contract `{cid[:8]}…`  ·  "
                    f"{contract.get('homeowner_name')} ↔ {contract.get('contractor_name')}  ·  "
                    f"{money(contract.get('agreed_price'))}  ·  [{escrow.upper()}]"
                ):
                    # Progress bar
                    step = ESCROW_FLOW.index(escrow) if escrow in ESCROW_FLOW else 0
                    prog_cols = st.columns(4)
                    labels = ["💳 Pending", "🔒 Funded", "🔨 Completed", "✅ Released"]
                    for i, (col, lbl) in enumerate(zip(prog_cols, labels)):
                        if i < step:
                            col.success(lbl)
                        elif i == step:
                            col.info(lbl)
                        else:
                            col.write(f"⬜ {lbl}")

                    st.divider()

                    r1, r2, r3 = st.columns(3)
                    r1.metric("Agreed Price", money(contract.get("agreed_price")))
                    fee = (contract.get("agreed_price", 0) * contract.get("platform_fee_pct", 0.05))
                    r2.metric("Platform Fee (5%)", money(fee))
                    r3.metric("Contractor Payout", money(contract.get("agreed_price", 0) - fee))

                    st.write(f"**Job ID:** `{contract.get('job_id', '—')[:8]}…`")

                    # Action buttons
                    btn_col1, btn_col2, btn_col3 = st.columns(3)

                    if escrow == "pending":
                        if btn_col1.button("🔒 Fund Escrow", key=f"fund_{cid}"):
                            res = api_post(f"/contracts/{cid}/fund", {})
                            if res:
                                st.success(res["message"])
                                time.sleep(0.5)
                                st.rerun()

                    if escrow == "funded":
                        if btn_col2.button("🔨 Mark Work Complete", key=f"complete_{cid}"):
                            res = api_post(f"/contracts/{cid}/complete", {})
                            if res:
                                st.success(res["message"])
                                time.sleep(0.5)
                                st.rerun()

                    if escrow == "completed":
                        if btn_col3.button("✅ Release Funds", key=f"release_{cid}"):
                            res = api_post(f"/contracts/{cid}/release", {})
                            if res:
                                st.success(res["message"])
                                time.sleep(0.5)
                                st.rerun()

                    with st.expander("📄 View Contract Text"):
                        st.text(contract.get("contract_text", "No contract text available."))
