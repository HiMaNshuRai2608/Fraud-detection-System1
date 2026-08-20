"""
Risk Scoring Engine for Fraud Detection System.
Computes multi-factor composite risk score (0-100) and maps risk levels.
"""
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def calculate_behavioral_anomaly_score(feat_dict):
    """Computes behavioral score (0 to 100) based on deviation indicators."""
    score = 0.0
    if feat_dict.get("is_new_device", 0) == 1:
        score += 30.0
    if feat_dict.get("is_foreign_country", 0) == 1:
        score += 35.0
    if feat_dict.get("is_night_tx", 0) == 1:
        score += 15.0
    
    amount_ratio = feat_dict.get("amount_ratio", 1.0)
    if amount_ratio > 2.0:
        score += min(20.0, (amount_ratio - 2.0) * 5.0)

    return min(100.0, round(score, 2))

def compute_composite_risk_score(ml_proba, rule_score, feat_dict):
    """
    Computes final composite risk score (0.0 to 100.0) combining:
    - ML Probability (weight: 0.45)
    - Rule Severity (weight: 0.35)
    - Behavioral Anomaly (weight: 0.20)
    """
    ml_score = ml_proba * 100.0
    behavior_score = calculate_behavioral_anomaly_score(feat_dict)

    composite_score = (
        config.WEIGHT_ML * ml_score +
        config.WEIGHT_RULE * rule_score +
        config.WEIGHT_BEHAVIOR * behavior_score
    )

    composite_score = round(min(100.0, max(0.0, composite_score)), 2)

    # Risk level classification
    if composite_score >= 85.0:
        risk_level = "CRITICAL"
    elif composite_score >= config.RISK_THRESHOLD_HIGH: # 70.0
        risk_level = "HIGH"
    elif composite_score >= config.RISK_THRESHOLD_MEDIUM: # 35.0
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "ml_score": round(ml_score, 2),
        "rule_score": round(rule_score, 2),
        "behavior_score": round(behavior_score, 2),
        "composite_risk_score": composite_score,
        "risk_level": risk_level
    }
