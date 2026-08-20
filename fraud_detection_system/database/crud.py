"""
CRUD operations for Fraud Detection System.
Provides helper functions for reading/writing transactions, user profiles, behavior, risk scores, alerts, and analytics.
"""
import sys
import os
import json
import logging
import pandas as pd
from datetime import datetime
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_manager import db_manager

logger = logging.getLogger(__name__)

# --- Transactions (Attribute 1: Transaction Monitoring) ---

def insert_transaction(tx_data: dict):
    """Inserts a single transaction record."""
    query = text("""
        INSERT INTO transactions (
            tx_id, user_id, amount, currency, timestamp, merchant_category, merchant_name,
            location_city, location_country, device_id, ip_address, payment_method, channel, status, is_fraud
        ) VALUES (
            :tx_id, :user_id, :amount, :currency, :timestamp, :merchant_category, :merchant_name,
            :location_city, :location_country, :device_id, :ip_address, :payment_method, :channel, :status, :is_fraud
        )
    """)
    with db_manager.engine.connect() as conn:
        conn.execute(query, tx_data)
        conn.commit()

def bulk_insert_transactions(df: pd.DataFrame):
    """Bulk inserts transactions dataframe into database."""
    with db_manager.engine.connect() as conn:
        df.to_sql("transactions", con=conn, if_exists="append", index=False)
        conn.commit()

def get_recent_transactions(limit=100, user_id=None, status_filter=None):
    """Retrieves recent transactions with optional filtering."""
    query_str = "SELECT * FROM transactions WHERE 1=1"
    params = {}
    if user_id:
        query_str += " AND user_id = :user_id"
        params["user_id"] = user_id
    if status_filter:
        query_str += " AND status = :status"
        params["status"] = status_filter
    query_str += " ORDER BY timestamp DESC LIMIT :limit"
    params["limit"] = limit

    with db_manager.engine.connect() as conn:
        return pd.read_sql(text(query_str), conn, params=params)

def update_transaction_status(tx_id: str, new_status: str):
    """Updates transaction status (APPROVED, FLAGGED, BLOCKED)."""
    with db_manager.engine.connect() as conn:
        conn.execute(text("UPDATE transactions SET status = :status WHERE tx_id = :tx_id"), {"status": new_status, "tx_id": tx_id})
        conn.commit()

# --- Users & Behavior (Attribute 2: User Behaviour Analysis) ---

def bulk_insert_users(df: pd.DataFrame):
    """Bulk inserts user profiles."""
    with db_manager.engine.connect() as conn:
        df.to_sql("users", con=conn, if_exists="append", index=False)
        conn.commit()

def bulk_insert_user_behavior(df: pd.DataFrame):
    """Bulk inserts user behavior metrics."""
    with db_manager.engine.connect() as conn:
        df.to_sql("user_behavior", con=conn, if_exists="append", index=False)
        conn.commit()

def get_user_profile(user_id: str):
    """Gets user profile information."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("SELECT * FROM users WHERE user_id = :user_id"), conn, params={"user_id": user_id})
        return df.iloc[0].to_dict() if not df.empty else None

def get_user_behavior(user_id: str):
    """Gets latest behavioral metrics for user."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("SELECT * FROM user_behavior WHERE user_id = :user_id ORDER BY updated_at DESC LIMIT 1"), conn, params={"user_id": user_id})
        return df.iloc[0].to_dict() if not df.empty else None

def get_user_last_transaction(user_id: str):
    """Gets most recent transaction for user."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("SELECT * FROM transactions WHERE user_id = :user_id ORDER BY timestamp DESC LIMIT 1"), conn, params={"user_id": user_id})
        return df.iloc[0].to_dict() if not df.empty else None

# --- Risk Scores (Attribute 4: Risk Scoring) ---

def insert_risk_score(score_data: dict):
    """Inserts a risk score breakdown for a transaction."""
    triggered_json = json.dumps(score_data.get("triggered_rules", []))
    query = text("""
        INSERT INTO risk_scores (
            tx_id, user_id, ml_probability, rule_severity_score, behavior_anomaly_score,
            composite_risk_score, risk_level, triggered_rules, decision
        ) VALUES (
            :tx_id, :user_id, :ml_probability, :rule_severity_score, :behavior_anomaly_score,
            :composite_risk_score, :risk_level, :triggered_rules, :decision
        )
    """)
    params = {**score_data, "triggered_rules": triggered_json}
    with db_manager.engine.connect() as conn:
        conn.execute(query, params)
        conn.commit()

def get_risk_score_for_tx(tx_id: str):
    """Retrieves risk score details for specific transaction."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("SELECT * FROM risk_scores WHERE tx_id = :tx_id"), conn, params={"tx_id": tx_id})
        return df.iloc[0].to_dict() if not df.empty else None

# --- Alert Management (Attribute 5: Alert Management) ---

def insert_alert(alert_data: dict):
    """Inserts a new fraud alert."""
    query = text("""
        INSERT INTO alerts (
            alert_id, tx_id, user_id, risk_score, risk_level, status, assigned_to, trigger_reason, notes
        ) VALUES (
            :alert_id, :tx_id, :user_id, :risk_score, :risk_level, :status, :assigned_to, :trigger_reason, :notes
        )
    """)
    with db_manager.engine.connect() as conn:
        conn.execute(query, alert_data)
        conn.commit()

def get_all_alerts(status_filter=None):
    """Retrieves all alerts with optional status filter."""
    query_str = "SELECT * FROM alerts"
    params = {}
    if status_filter and status_filter != "ALL":
        query_str += " WHERE status = :status"
        params["status"] = status_filter
    query_str += " ORDER BY created_at DESC"

    with db_manager.engine.connect() as conn:
        return pd.read_sql(text(query_str), conn, params=params)

def update_alert_status(alert_id: str, new_status: str, notes: str = None, assigned_to: str = None):
    """Updates status and notes for an alert."""
    query_str = "UPDATE alerts SET status = :status, updated_at = :updated_at"
    params = {"status": new_status, "alert_id": alert_id, "updated_at": datetime.now()}
    
    if notes:
        query_str += ", notes = :notes"
        params["notes"] = notes
    if assigned_to:
        query_str += ", assigned_to = :assigned_to"
        params["assigned_to"] = assigned_to
        
    query_str += " WHERE alert_id = :alert_id"
    with db_manager.engine.connect() as conn:
        conn.execute(text(query_str), params)
        conn.commit()

# --- Analytics (Attribute 6: Analytics Dashboard) ---

def get_dashboard_kpis():
    """Calculates top-level KPI metrics for Analytics Dashboard."""
    with db_manager.engine.connect() as conn:
        total_tx = conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar() or 0
        total_fraud = conn.execute(text("SELECT COUNT(*) FROM transactions WHERE is_fraud = 1 OR status = 'BLOCKED'")).scalar() or 0
        total_vol = conn.execute(text("SELECT SUM(amount) FROM transactions")).scalar() or 0.0
        fraud_vol = conn.execute(text("SELECT SUM(amount) FROM transactions WHERE is_fraud = 1 OR status = 'BLOCKED'")).scalar() or 0.0
        total_alerts = conn.execute(text("SELECT COUNT(*) FROM alerts")).scalar() or 0
        open_alerts = conn.execute(text("SELECT COUNT(*) FROM alerts WHERE status IN ('NEW', 'UNDER_INVESTIGATION')")).scalar() or 0

    fraud_rate = (total_fraud / total_tx * 100) if total_tx > 0 else 0.0
    return {
        "total_transactions": total_tx,
        "total_fraud_count": total_fraud,
        "fraud_rate_pct": round(fraud_rate, 2),
        "total_volume_usd": round(float(total_vol), 2),
        "fraud_volume_usd": round(float(fraud_vol), 2),
        "total_alerts": total_alerts,
        "open_alerts": open_alerts
    }

def get_risk_score_distribution():
    """Retrieves risk score level breakdown."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("SELECT risk_level, COUNT(*) as count FROM risk_scores GROUP BY risk_level"), conn)
        return df

def get_fraud_by_merchant_category():
    """Retrieves transaction volume and fraud count by merchant category."""
    with db_manager.engine.connect() as conn:
        df = pd.read_sql(text("""
            SELECT merchant_category, COUNT(*) as total_tx,
                   SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) as fraud_count,
                   SUM(amount) as total_amount
            FROM transactions
            GROUP BY merchant_category
            ORDER BY fraud_count DESC
        """), conn)
        return df
