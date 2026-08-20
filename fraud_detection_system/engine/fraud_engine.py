"""
Unified Fraud Detection Engine.
Coordinates database profiling, feature extraction, ML inference, rule checking, risk scoring, and alert generation.
"""
import sys
import os
import uuid
import logging
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from database.crud import (
    get_user_profile, get_user_behavior, get_user_last_transaction,
    insert_transaction, insert_risk_score, insert_alert
)
from models.ml_engine import ml_engine
from engine.rules import evaluate_fraud_rules
from engine.risk_scorer import compute_composite_risk_score

logger = logging.getLogger(__name__)

def process_transaction(tx_dict: dict, save_to_db: bool = True):
    """
    Main entry point for transaction evaluation.
    1. Fetches user behavioral profile & recent transactions.
    2. Runs ML engine inference.
    3. Evaluates deterministic fraud rules.
    4. Computes composite risk score & level.
    5. Makes final decision (APPROVED, FLAGGED_FOR_REVIEW, BLOCKED).
    6. Persists results and creates alerts if necessary.
    """
    user_id = tx_dict.get("user_id")
    user_profile = get_user_profile(user_id) or {
        "user_id": user_id, "avg_tx_amount": 500.0, "home_city": "Phagwara (LPU Campus)",
        "home_country": "IN", "primary_device_id": tx_dict.get("device_id")
    }

    user_beh = get_user_behavior(user_id) or {"velocity_1h": 0}
    last_tx = get_user_last_transaction(user_id)

    # Ensure transaction ID, timestamp, and optional fields have safe defaults
    if not tx_dict.get("tx_id"):
        tx_dict["tx_id"] = f"TX_{uuid.uuid4().hex[:10]}"
    if not tx_dict.get("timestamp"):
        tx_dict["timestamp"] = datetime.now()
    if not tx_dict.get("currency"):
        tx_dict["currency"] = "INR"
    if not tx_dict.get("merchant_name"):
        tx_dict["merchant_name"] = f"{tx_dict.get('merchant_category', 'Merchant')} Store"
    if not tx_dict.get("ip_address"):
        tx_dict["ip_address"] = "127.0.0.1"
    if not tx_dict.get("payment_method"):
        tx_dict["payment_method"] = "CREDIT_CARD"
    if not tx_dict.get("channel"):
        tx_dict["channel"] = "WEB"
    if "is_fraud" not in tx_dict:
        tx_dict["is_fraud"] = 0

    # 1. ML Probability Inference
    ml_proba, feat_dict = ml_engine.predict_fraud_probability(tx_dict, user_profile, last_tx)

    # 2. Rule Evaluation
    velocity_1h = user_beh.get("velocity_1h", 0)
    rule_score, triggered_rules = evaluate_fraud_rules(tx_dict, feat_dict, velocity_1h)

    # 3. Composite Risk Scoring
    risk_breakdown = compute_composite_risk_score(ml_proba, rule_score, feat_dict)
    composite_score = risk_breakdown["composite_risk_score"]
    risk_level = risk_breakdown["risk_level"]

    # 4. Decision Assignment
    if composite_score >= config.RISK_THRESHOLD_HIGH: # 70.0
        decision = "BLOCKED"
        tx_status = "REJECTED"
    elif composite_score >= config.RISK_THRESHOLD_MEDIUM: # 35.0
        decision = "FLAGGED_FOR_REVIEW"
        tx_status = "FLAGGED"
    else:
        decision = "APPROVED"
        tx_status = "APPROVED"

    tx_dict["status"] = tx_status

    # Prepare Risk Score Record
    score_record = {
        "tx_id": tx_dict["tx_id"],
        "user_id": user_id,
        "ml_probability": ml_proba,
        "rule_severity_score": rule_score,
        "behavior_anomaly_score": risk_breakdown["behavior_score"],
        "composite_risk_score": composite_score,
        "risk_level": risk_level,
        "triggered_rules": [r["rule_name"] for r in triggered_rules],
        "decision": decision
    }

    # 5. Alert Generation if FLAGGED or BLOCKED
    alert_record = None
    if decision in ["FLAGGED_FOR_REVIEW", "BLOCKED"]:
        reasons = [r["reason"] for r in triggered_rules]
        if not reasons:
            reasons.append(f"High ML Fraud Risk Probability ({ml_proba*100:.1f}%)")

        alert_record = {
            "alert_id": f"ALT_{uuid.uuid4().hex[:8]}",
            "tx_id": tx_dict["tx_id"],
            "user_id": user_id,
            "risk_score": composite_score,
            "risk_level": risk_level,
            "status": "NEW",
            "assigned_to": "Unassigned",
            "trigger_reason": " | ".join(reasons),
            "notes": f"Automated decision: {decision}. Composite Risk: {composite_score}/100."
        }

    # 6. Save to Database
    if save_to_db:
        try:
            insert_transaction(tx_dict)
            insert_risk_score(score_record)
            if alert_record:
                insert_alert(alert_record)
        except Exception as e:
            logger.error(f"Error persisting transaction processing results: {e}")

    return {
        "tx_dict": tx_dict,
        "feat_dict": feat_dict,
        "ml_probability": ml_proba,
        "rule_score": rule_score,
        "triggered_rules": triggered_rules,
        "risk_breakdown": risk_breakdown,
        "decision": decision,
        "alert_record": alert_record
    }
