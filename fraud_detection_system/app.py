"""
Fraud Detection System - Streamlit Analytics & Monitoring Dashboard
Lovely Professional University (LPU) - Phagwara Edition

Interactive Web UI incorporating all 6 core modules:
1. Transaction Monitoring
2. User Behaviour Analysis
3. Fraud Detection Engine & Live Simulator
4. Risk Scoring & ML Analytics
5. Alert Management Workbench
6. Executive Analytics Dashboard
"""
import sys
import os
import json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import config
from database.db_manager import db_manager
from database.crud import (
    get_dashboard_kpis, get_recent_transactions, get_all_alerts, update_alert_status,
    get_risk_score_distribution, get_fraud_by_merchant_category, get_user_profile,
    get_user_behavior, get_risk_score_for_tx
)
from data.generator import generate_synthetic_data, MERCHANT_CATEGORIES
from models.ml_engine import ml_engine
from engine.fraud_engine import process_transaction

# Page Configuration
st.set_page_config(
    page_title="LPU Fraud Guard AI - Phagwara",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .badge-approved { background-color: #DCFCE7; color: #15803D; padding: 4px 10px; border-radius: 12px; font-weight: 600; }
    .badge-flagged { background-color: #FEF9C3; color: #A16207; padding: 4px 10px; border-radius: 12px; font-weight: 600; }
    .badge-blocked { background-color: #FEE2E2; color: #B91C1C; padding: 4px 10px; border-radius: 12px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# Helper function to ensure database & data ready
@st.cache_resource
def ensure_system_initialized():
    """Initializes DB schema and generates initial synthetic dataset if tables are empty."""
    db_manager.create_tables()
    with db_manager.engine.connect() as conn:
        try:
            df_test = pd.read_sql("SELECT COUNT(*) as count FROM transactions", conn)
            count = df_test.iloc[0]["count"]
        except Exception:
            count = 0

    if count == 0:
        generate_synthetic_data(num_users=250, num_transactions=5000, fraud_ratio=0.04)
        ml_engine.train_model(force_retrain=True)

ensure_system_initialized()

# --- Sidebar Navigation ---
st.sidebar.image("https://img.icons8.com/color/96/shield-turned-on.png", width=70)
st.sidebar.title("LPU Fraud Guard AI")
st.sidebar.caption("Lovely Professional University, Phagwara")
st.sidebar.caption(f"Database Mode: **{db_manager.db_type.upper()}** | Currency: **INR (₹)**")

st.sidebar.markdown("---")
navigation = st.sidebar.radio(
    "Navigation Modules",
    [
        "📊 Analytics Dashboard",
        "💳 Transaction Monitoring",
        "👤 User Behaviour Analysis",
        "⚙️ Fraud Engine & Live Simulator",
        "🎯 Risk Scoring & ML Metrics",
        "🚨 Alert Management Workbench"
    ]
)

st.sidebar.markdown("---")
st.sidebar.subheader("System Control")
if st.sidebar.button("🔄 Generate New Data"):
    with st.spinner("Generating synthetic INR transactions for LPU Phagwara & training ML model..."):
        generate_synthetic_data(num_users=250, num_transactions=5000, fraud_ratio=0.04)
        ml_engine.train_model(force_retrain=True)
    st.sidebar.success("Database re-populated with fresh INR data successfully!")
    st.rerun()

# ==============================================================================
# MODULE 1: ANALYTICS DASHBOARD
# ==============================================================================
if navigation == "📊 Analytics Dashboard":
    st.markdown('<div class="main-header">🛡️ Executive Analytics Dashboard (LPU Phagwara)</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">High-level KPIs, fraud rate metrics, risk score distributions, and merchant category analysis in INR (₹)</div>', unsafe_allow_html=True)

    kpis = get_dashboard_kpis()

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Transactions", f"{kpis['total_transactions']:,}")
    col2.metric("Total Fraud Cases", f"{kpis['total_fraud_count']:,}")
    col3.metric("Fraud Rate", f"{kpis['fraud_rate_pct']}%")
    col4.metric("Total Volume (₹)", f"₹{kpis['total_volume_usd']:,.2f}")
    col5.metric("Open Alerts", f"{kpis['open_alerts']} / {kpis['total_alerts']}")

    st.markdown("---")

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Risk Score Level Distribution")
        risk_dist = get_risk_score_distribution()
        if not risk_dist.empty:
            fig_risk = px.pie(
                risk_dist, values="count", names="risk_level",
                color="risk_level",
                color_discrete_map={"LOW": "#22C55E", "MEDIUM": "#EAB308", "HIGH": "#EF4444", "CRITICAL": "#7F1D1D"},
                hole=0.4
            )
            fig_risk.update_layout(margin=dict(t=20, b=20, l=20, r=20))
            st.plotly_chart(fig_risk, use_container_width=True)
        else:
            st.info("No risk score records available yet.")

    with col_right:
        st.subheader("Fraud Count by Merchant Category")
        merchant_df = get_fraud_by_merchant_category()
        if not merchant_df.empty:
            fig_merch = px.bar(
                merchant_df, x="fraud_count", y="merchant_category", orientation="h",
                color="fraud_count", color_continuous_scale="Reds",
                labels={"fraud_count": "Fraud Cases", "merchant_category": "Category"}
            )
            fig_merch.update_layout(margin=dict(t=20, b=20, l=20, r=20), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig_merch, use_container_width=True)

    st.subheader("Recent Flagged Transactions Ledger")
    recent_txs = get_recent_transactions(limit=10, status_filter="FLAGGED")
    if recent_txs.empty:
        recent_txs = get_recent_transactions(limit=10)
    st.dataframe(recent_txs, use_container_width=True)

# ==============================================================================
# MODULE 2: TRANSACTION MONITORING
# ==============================================================================
elif navigation == "💳 Transaction Monitoring":
    st.markdown('<div class="main-header">💳 Transaction Monitoring Ledger</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Real-time and historical transaction stream in INR (₹) with status filtering</div>', unsafe_allow_html=True)

    col_filter1, col_filter2, col_filter3 = st.columns(3)
    with col_filter1:
        status_filter = st.selectbox("Filter by Status", ["ALL", "APPROVED", "FLAGGED", "REJECTED"])
    with col_filter2:
        user_search = st.text_input("Filter by User ID", placeholder="e.g. LPU_USR_0012")
    with col_filter3:
        record_limit = st.slider("Record Limit", 10, 500, 50)

    selected_status = None if status_filter == "ALL" else status_filter
    selected_user = user_search.strip() if user_search.strip() else None

    tx_df = get_recent_transactions(limit=record_limit, user_id=selected_user, status_filter=selected_status)

    st.markdown(f"Displaying **{len(tx_df)}** transactions:")
    st.dataframe(tx_df, use_container_width=True)

    if not tx_df.empty:
        st.markdown("### 🔍 Transaction Inspector")
        selected_tx_id = st.selectbox("Select Transaction ID to inspect details & risk breakdown:", tx_df["tx_id"].tolist())
        if selected_tx_id:
            tx_row = tx_df[tx_df["tx_id"] == selected_tx_id].iloc[0].to_dict()
            score_row = get_risk_score_for_tx(selected_tx_id)

            c1, c2 = st.columns(2)
            with c1:
                st.write("**Transaction Metadata:**")
                st.json(tx_row)
            with c2:
                st.write("**Risk Scoring Breakdown:**")
                if score_row:
                    st.json(score_row)
                else:
                    st.info("No risk score record logged for this transaction.")

# ==============================================================================
# MODULE 3: USER BEHAVIOUR ANALYSIS
# ==============================================================================
elif navigation == "👤 User Behaviour Analysis":
    st.markdown('<div class="main-header">👤 User Behaviour Analysis & Profiling</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Inspect individual student / user baselines, spending deviations (₹), and geographical patterns</div>', unsafe_allow_html=True)

    with db_manager.engine.connect() as conn:
        all_users = pd.read_sql("SELECT user_id FROM users LIMIT 200", conn)["user_id"].tolist()

    selected_u_id = st.selectbox("Select User ID to inspect behavioral profile:", all_users if all_users else ["LPU_USR_0001"])

    if selected_u_id:
        u_profile = get_user_profile(selected_u_id) or {}
        u_behavior = get_user_behavior(selected_u_id) or {}
        user_txs = get_recent_transactions(limit=100, user_id=selected_u_id)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Home Campus / City", f"{u_profile.get('home_city', 'Phagwara (LPU Campus)')}, {u_profile.get('home_country', 'IN')}")
        col2.metric("Historical Avg Spend (₹)", f"₹{u_profile.get('avg_tx_amount', 0.0):,.2f}")
        col3.metric("Primary Device ID", u_profile.get('primary_device_id', 'DEV_LPU_001'))
        col4.metric("24h Transaction Count", u_behavior.get('tx_count_24h', 0))

        st.markdown("---")

        c_left, c_right = st.columns(2)
        with c_left:
            st.subheader("Transaction Amount History vs User Baseline")
            if not user_txs.empty:
                fig_user_tx = px.bar(
                    user_txs, x="timestamp", y="amount", color="status",
                    color_discrete_map={"APPROVED": "#22C55E", "FLAGGED": "#EAB308", "REJECTED": "#EF4444"},
                    title=f"User Spend vs Avg (₹{u_profile.get('avg_tx_amount', 0):.2f})"
                )
                fig_user_tx.add_hline(y=u_profile.get("avg_tx_amount", 0.0), line_dash="dash", line_color="blue", annotation_text="User Avg Baseline")
                st.plotly_chart(fig_user_tx, use_container_width=True)
            else:
                st.info("No transaction history for this user.")

        with c_right:
            st.subheader("Channel & Payment Method Breakdown")
            if not user_txs.empty:
                fig_channel = px.pie(user_txs, names="payment_method", title="Payment Method Split (UPI/Cards)")
                st.plotly_chart(fig_channel, use_container_width=True)

# ==============================================================================
# MODULE 4: FRAUD ENGINE & LIVE SIMULATOR
# ==============================================================================
elif navigation == "⚙️ Fraud Engine & Live Simulator":
    st.markdown('<div class="main-header">⚙️ Live Fraud Engine Simulator (LPU Phagwara)</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Simulate real-time UPI/Card transactions in INR (₹) and view instant rule + ML risk verdicts</div>', unsafe_allow_html=True)

    st.subheader("1. Choose a Preset Scenario or Custom Parameters")
    preset = st.radio(
        "Quick Test Templates:",
        [
            "Custom Input",
            "Normal Campus Purchase (LPU Canteen, Phagwara)",
            "Impossible Travel Fraud (LPU Phagwara to Dubai in 15 mins)",
            "Sudden Amount Spike (Jewelry Store in Jalandhar)",
            "Crypto / Offshore Transfer Fraud (Chandigarh)"
        ],
        horizontal=True
    )

    # Defaults for LPU Phagwara
    def_user = "LPU_USR_0001"
    def_amt = 350.00
    def_merchant = "LPU Campus Canteen & Dining"
    def_city = "Phagwara (LPU Campus)"
    def_country = "IN"
    def_device = "DEV_LPU_0001"
    def_pm = "UPI"
    def_ch = "MOBILE"

    if preset == "Impossible Travel Fraud (LPU Phagwara to Dubai in 15 mins)":
        def_user = "LPU_USR_0001"
        def_amt = 85000.00
        def_merchant = "Electronics & Computers"
        def_city = "Dubai"
        def_country = "AE"
        def_device = "DEV_FOREIGN_999"
        def_pm = "CREDIT_CARD"
        def_ch = "WEB"
    elif preset == "Sudden Amount Spike (Jewelry Store in Jalandhar)":
        def_user = "LPU_USR_0001"
        def_amt = 450000.00
        def_merchant = "Luxury Jewelry & Goods"
        def_city = "Jalandhar"
        def_country = "IN"
        def_pm = "CREDIT_CARD"
    elif preset == "Crypto / Offshore Transfer Fraud (Chandigarh)":
        def_user = "LPU_USR_0001"
        def_amt = 150000.00
        def_merchant = "Crypto Exchange"
        def_city = "Chandigarh"
        def_country = "IN"
        def_device = "DEV_UNKNOWN_123"
        def_pm = "NET_BANKING"

    with st.form("simulation_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            sim_user = st.text_input("User ID", value=def_user)
            sim_amt = st.number_input("Transaction Amount (₹)", value=float(def_amt), min_value=1.0, step=100.0)
            sim_merchant = st.selectbox("Merchant Category", MERCHANT_CATEGORIES, index=MERCHANT_CATEGORIES.index(def_merchant) if def_merchant in MERCHANT_CATEGORIES else 0)
        with col2:
            sim_city = st.text_input("Location City", value=def_city)
            sim_country = st.text_input("Location Country", value=def_country)
            sim_device = st.text_input("Device ID", value=def_device)
        with col3:
            sim_pm = st.selectbox("Payment Method", ["UPI", "DEBIT_CARD", "CREDIT_CARD", "NET_BANKING"], index=0 if def_pm == "UPI" else 2)
            sim_ch = st.selectbox("Channel", ["MOBILE", "WEB", "POS"])
            sim_ip = st.text_input("IP Address", value="106.210.45.12")

        submit_sim = st.form_submit_button("🚀 Evaluate Real-Time Transaction")

    if submit_sim:
        tx_input = {
            "user_id": sim_user,
            "amount": sim_amt,
            "currency": "INR",
            "merchant_category": sim_merchant,
            "merchant_name": f"{sim_merchant} Merchant",
            "location_city": sim_city,
            "location_country": sim_country,
            "device_id": sim_device,
            "ip_address": sim_ip,
            "payment_method": sim_pm,
            "channel": sim_ch
        }

        result = process_transaction(tx_input, save_to_db=True)

        st.markdown("---")
        st.subheader("2. Fraud Detection Engine Results")

        decision = result["decision"]
        risk_breakdown = result["risk_breakdown"]
        score = risk_breakdown["composite_risk_score"]

        res_col1, res_col2, res_col3 = st.columns(3)
        with res_col1:
            if decision == "APPROVED":
                st.markdown("<h2 class='badge-approved'>✅ APPROVED</h2>", unsafe_allow_html=True)
            elif decision == "FLAGGED_FOR_REVIEW":
                st.markdown("<h2 class='badge-flagged'>⚠️ FLAGGED FOR REVIEW</h2>", unsafe_allow_html=True)
            else:
                st.markdown("<h2 class='badge-blocked'>🚫 BLOCKED</h2>", unsafe_allow_html=True)
            st.metric("Composite Risk Score", f"{score} / 100", delta=risk_breakdown["risk_level"])

        with res_col2:
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=score,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Composite Risk Gauge"},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "#1E293B"},
                    'steps': [
                        {'range': [0, 35], 'color': "#DCFCE7"},
                        {'range': [35, 70], 'color': "#FEF9C3"},
                        {'range': [70, 100], 'color': "#FEE2E2"}
                    ]
                }
            ))
            fig_gauge.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=200)
            st.plotly_chart(fig_gauge, use_container_width=True)

        with res_col3:
            st.write("**Score Components Breakdown:**")
            st.write(f"- ML Probability Score: **{risk_breakdown['ml_score']} / 100** ({result['ml_probability']*100:.1f}%)")
            st.write(f"- Rule Severity Score: **{risk_breakdown['rule_score']} / 100**")
            st.write(f"- Behavioral Anomaly Score: **{risk_breakdown['behavior_score']} / 100**")

        st.markdown("### Triggered Deterministic Fraud Rules")
        if result["triggered_rules"]:
            for r in result["triggered_rules"]:
                st.error(f"🚨 **{r['rule_name']}** (Severity: {r['severity']}): {r['reason']}")
        else:
            st.success("Clean evaluation: No deterministic fraud rules were triggered.")

# ==============================================================================
# MODULE 5: RISK SCORING & ML METRICS
# ==============================================================================
elif navigation == "🎯 Risk Scoring & ML Metrics":
    st.markdown('<div class="main-header">🎯 Risk Scoring & ML Model Performance</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Evaluate machine learning classifier accuracy, ROC metrics, and feature importances</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Feature Importance Ranking")
        imp_df = ml_engine.get_feature_importances()
        if not imp_df.empty:
            fig_imp = px.bar(
                imp_df.head(10), x="importance", y="feature", orientation="h",
                title="Top 10 Fraud Feature Weights",
                color="importance", color_continuous_scale="Blues"
            )
            fig_imp.update_layout(yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig_imp, use_container_width=True)
        else:
            st.info("Model not yet trained.")

    with col2:
        st.subheader("Model Retraining & Calibration")
        if st.button("⚙️ Retrain ML Model Now"):
            with st.spinner("Training Random Forest Classifier on LPU Dataset..."):
                success, metrics = ml_engine.train_model(force_retrain=True)
            if success:
                st.success(f"Model retrained successfully! ROC-AUC: {metrics.get('roc_auc', 'N/A')}")
                st.json(metrics)

# ==============================================================================
# MODULE 6: ALERT MANAGEMENT WORKBENCH
# ==============================================================================
elif navigation == "🚨 Alert Management Workbench":
    st.markdown('<div class="main-header">🚨 Alert Management Workbench</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Fraud analyst queue for triaging, investigating, and resolving flagged alerts</div>', unsafe_allow_html=True)

    alert_status_filter = st.selectbox("Alert Status Queue", ["ALL", "NEW", "UNDER_INVESTIGATION", "CONFIRMED_FRAUD", "RESOLVED_LEGITIMATE", "DISMISSED"])
    alerts_df = get_all_alerts(status_filter=alert_status_filter)

    st.markdown(f"Found **{len(alerts_df)}** alerts in selected queue:")
    st.dataframe(alerts_df, use_container_width=True)

    if not alerts_df.empty:
        st.markdown("---")
        st.subheader("🛠️ Take Action on Alert")
        selected_alert_id = st.selectbox("Select Alert ID to investigate:", alerts_df["alert_id"].tolist())
        
        if selected_alert_id:
            alert_row = alerts_df[alerts_df["alert_id"] == selected_alert_id].iloc[0].to_dict()
            
            c1, c2 = st.columns(2)
            with c1:
                st.info(f"**Alert Details ({alert_row['alert_id']})**")
                st.write(f"- **User ID:** {alert_row['user_id']}")
                st.write(f"- **Transaction ID:** {alert_row['tx_id']}")
                st.write(f"- **Risk Score:** {alert_row['risk_score']} ({alert_row['risk_level']})")
                st.write(f"- **Trigger Reasons:** {alert_row['trigger_reason']}")
                st.write(f"- **Current Status:** `{alert_row['status']}`")

            with c2:
                st.write("**Update Resolution & Analyst Notes:**")
                new_status = st.selectbox("Update Status to:", ["UNDER_INVESTIGATION", "CONFIRMED_FRAUD", "RESOLVED_LEGITIMATE", "DISMISSED"])
                assigned = st.text_input("Assigned Analyst", value=alert_row.get("assigned_to", "LPU_Analyst_1"))
                investigation_notes = st.text_area("Investigation Notes", value=alert_row.get("notes", ""))

                if st.button("💾 Submit Alert Action"):
                    update_alert_status(selected_alert_id, new_status, notes=investigation_notes, assigned_to=assigned)
                    st.success(f"Alert {selected_alert_id} updated to '{new_status}' successfully!")
                    st.rerun()
