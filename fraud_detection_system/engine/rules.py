"""
Fraud Detection Engine - Deterministic Rules Evaluator.
Evaluates configurable rules against incoming transaction feature vectors.
"""
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def evaluate_fraud_rules(tx_dict, feat_dict, velocity_1h=0):
    """
    Evaluates rule criteria against transaction features and user behavior context.
    Returns (rule_score_0_to_100, triggered_rules_list)
    """
    triggered_rules = []
    total_severity = 0.0

    # Rule 1: High Velocity Spike (> 5 transactions in 1 hour)
    if velocity_1h > config.VELOCITY_1H_THRESHOLD:
        triggered_rules.append({
            "rule_id": "R001",
            "rule_name": "High Velocity Spike",
            "severity": 25.0,
            "reason": f"Transaction count in 1h ({velocity_1h}) exceeds threshold ({config.VELOCITY_1H_THRESHOLD})"
        })
        total_severity += 25.0

    # Rule 2: Impossible Travel Speed (> 800 km/h)
    speed_kmh = feat_dict.get("speed_kmh", 0.0)
    if speed_kmh > config.IMPOSSIBLE_TRAVEL_SPEED_KMH:
        triggered_rules.append({
            "rule_id": "R002",
            "rule_name": "Impossible Travel Speed",
            "severity": 35.0,
            "reason": f"Calculated speed ({speed_kmh} km/h) exceeds physical limit ({config.IMPOSSIBLE_TRAVEL_SPEED_KMH} km/h)"
        })
        total_severity += 35.0

    # Rule 3: Sudden Amount Multiplier (> 4x user mean)
    amount_ratio = feat_dict.get("amount_ratio", 1.0)
    if amount_ratio > config.AMOUNT_SPIKE_MULTIPLIER:
        triggered_rules.append({
            "rule_id": "R003",
            "rule_name": "Sudden Amount Multiplier",
            "severity": 20.0,
            "reason": f"Transaction amount is {amount_ratio}x user's historical average"
        })
        total_severity += 20.0

    # Rule 4: High-Risk Merchant Sector
    if feat_dict.get("is_high_risk_merchant", 0) == 1:
        triggered_rules.append({
            "rule_id": "R004",
            "rule_name": "High-Risk Merchant Sector",
            "severity": 15.0,
            "reason": f"Merchant category '{tx_dict.get('merchant_category')}' flagged as high-risk"
        })
        total_severity += 15.0

    # Rule 5: New Device & Foreign Country Location
    if feat_dict.get("is_new_device", 0) == 1 and feat_dict.get("is_foreign_country", 0) == 1:
        triggered_rules.append({
            "rule_id": "R005",
            "rule_name": "New Device & Foreign Location",
            "severity": 30.0,
            "reason": "Transaction performed from an unrecognized device in a foreign country"
        })
        total_severity += 30.0

    # Cap rule severity score at 100.0
    rule_score = min(100.0, total_severity)
    return round(rule_score, 2), triggered_rules
