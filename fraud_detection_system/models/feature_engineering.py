"""
Feature Engineering module for User Behaviour Analysis and Fraud Detection Engine.
Calculates behavioral deviations, velocity, geographical speed, and risk indicators.
Localized for Lovely Professional University (LPU), Phagwara, Punjab, India.
"""
import math
import pandas as pd
import numpy as np
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# Coordinate dictionary for Indian & regional cities (LPU Phagwara centered)
CITY_COORDINATES = {
    "Phagwara (LPU Campus)": (31.2240, 75.7708),
    "Phagwara": (31.2240, 75.7708),
    "Jalandhar": (31.3260, 75.5762),
    "Chandigarh": (30.7333, 76.7794),
    "Amritsar": (31.6340, 74.8723),
    "Ludhiana": (30.9010, 75.8573),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Hyderabad": (17.3850, 78.4867),
    "Jaipur": (26.9124, 75.7873),
    "Goa": (15.2993, 74.1240),
    "Dubai": (25.2048, 55.2708),
    "London": (51.5074, -0.1278),
    "Singapore": (1.3521, 103.8198)
}

def haversine_distance_km(lat1, lon1, lat2, lon2):
    """Calculates distance between two geographic coordinates in kilometers."""
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def calculate_speed_kmh(prev_city, curr_city, time_diff_seconds):
    """Calculates travel speed in km/h between two transactions."""
    if prev_city == curr_city or not prev_city or time_diff_seconds <= 0:
        return 0.0
    
    coords1 = CITY_COORDINATES.get(prev_city, (31.2240, 75.7708)) # Default Phagwara (LPU)
    coords2 = CITY_COORDINATES.get(curr_city, (31.2240, 75.7708))
    
    distance_km = haversine_distance_km(coords1[0], coords1[1], coords2[0], coords2[1])
    hours = time_diff_seconds / 3600.0
    if hours < 0.001: # Avoid division by near-zero
        hours = 0.001
    return round(distance_km / hours, 2)

def extract_transaction_features(tx_row, user_profile, last_tx=None):
    """
    Extracts numerical and categorical feature vector for a single transaction.
    Compares current transaction against user's historical behavioral profile.
    """
    amount = float(tx_row.get("amount", 0.0))
    avg_amt = float(user_profile.get("avg_tx_amount", 500.0)) if user_profile else 500.0
    
    # 1. Amount Ratio & Deviation
    amount_ratio = round(amount / avg_amt, 2) if avg_amt > 0 else 1.0
    amount_diff = amount - avg_amt

    # 2. Device & Location Anomalies
    primary_device = user_profile.get("primary_device_id") if user_profile else None
    home_country = user_profile.get("home_country") if user_profile else "IN"
    
    is_new_device = 1 if (primary_device and tx_row.get("device_id") != primary_device) else 0
    is_foreign_country = 1 if (home_country and tx_row.get("location_country") != home_country) else 0

    # 3. High-Risk Merchant Indicator
    merchant = tx_row.get("merchant_category", "")
    is_high_risk_merchant = 1 if merchant in config.HIGH_RISK_MERCHANTS else 0

    # 4. Time Features & Night Indicator
    tx_time = pd.to_datetime(tx_row.get("timestamp"))
    hour = tx_time.hour
    is_night_tx = 1 if (hour >= 23 or hour <= 5) else 0

    # 5. Speed / Travel Anomaly Calculation
    speed_kmh = 0.0
    if last_tx and last_tx.get("timestamp"):
        last_time = pd.to_datetime(last_tx.get("timestamp"))
        time_diff_sec = (tx_time - last_time).total_seconds()
        speed_kmh = calculate_speed_kmh(last_tx.get("location_city"), tx_row.get("location_city"), time_diff_sec)

    return {
        "amount": amount,
        "amount_ratio": amount_ratio,
        "amount_diff": amount_diff,
        "is_new_device": is_new_device,
        "is_foreign_country": is_foreign_country,
        "is_high_risk_merchant": is_high_risk_merchant,
        "is_night_tx": is_night_tx,
        "speed_kmh": speed_kmh,
        "merchant_category": merchant,
        "channel": tx_row.get("channel", "WEB"),
        "payment_method": tx_row.get("payment_method", "CREDIT_CARD")
    }

def prepare_dataset_for_ml(tx_df, users_df):
    """
    Transforms raw transactions and user profiles dataframe into engineered feature dataframe for ML training.
    """
    users_dict = users_df.set_index("user_id").to_dict(orient="index")
    features_list = []

    # Sort by user and timestamp to derive velocity & speed
    tx_df = tx_df.sort_values(by=["user_id", "timestamp"]).reset_index(drop=True)

    for idx, row in tx_df.iterrows():
        u_id = row["user_id"]
        user_prof = users_dict.get(u_id, {})

        # Previous tx for same user
        last_tx = None
        if idx > 0 and tx_df.iloc[idx - 1]["user_id"] == u_id:
            last_tx = tx_df.iloc[idx - 1].to_dict()

        feat = extract_transaction_features(row, user_prof, last_tx)
        feat["is_fraud"] = int(row.get("is_fraud", 0))
        features_list.append(feat)

    features_df = pd.DataFrame(features_list)
    return features_df
