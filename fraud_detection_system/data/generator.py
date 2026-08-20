"""
Synthetic Dataset Generator for Fraud Detection System (Lovely Professional University - Phagwara Edition).
Generates realistic Indian user profiles, transaction logs in INR (₹), and behavioral metrics with injected fraud patterns.
"""
import sys
import os
import random
import uuid
import logging
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from database.db_manager import db_manager
from database.crud import bulk_insert_users, bulk_insert_transactions, bulk_insert_user_behavior

logger = logging.getLogger(__name__)

# Constants for synthetic generation (LPU Phagwara & Indian Geography)
CITIES_MAP = {
    "IN": [
        ("Phagwara (LPU Campus)", 31.2240, 75.7708),
        ("Jalandhar", 31.3260, 75.5762),
        ("Chandigarh", 30.7333, 76.7794),
        ("Amritsar", 31.6340, 74.8723),
        ("Ludhiana", 30.9010, 75.8573),
        ("Delhi", 28.6139, 77.2090),
        ("Mumbai", 19.0760, 72.8777),
        ("Bengaluru", 12.9716, 77.5946),
        ("Jaipur", 26.9124, 75.7873)
    ],
    "AE": [("Dubai", 25.2048, 55.2708)],
    "UK": [("London", 51.5074, -0.1278)],
    "SG": [("Singapore", 1.3521, 103.8198)]
}

MERCHANT_CATEGORIES = [
    "LPU Campus Canteen & Dining", "Bookstore & Stationary", "Electronics & Computers",
    "Clothing & Apparel", "Fuel & Gas Station", "Travel & Bus/Flight Tickets",
    "Crypto Exchange", "Wire Transfer Service", "Online Gambling", "Luxury Jewelry & Goods"
]

PAYMENT_METHODS = ["UPI", "DEBIT_CARD", "CREDIT_CARD", "NET_BANKING"]
CHANNELS = ["MOBILE", "WEB", "POS"]

def generate_synthetic_data(num_users=300, num_transactions=6000, fraud_ratio=0.04):
    """Generates synthetic dataset and populates the database with Indian Rupee (₹) transactions."""
    logger.info(f"Generating synthetic dataset for LPU Phagwara with {num_users} users and {num_transactions} transactions in INR (₹)...")
    random.seed(42)
    np.random.seed(42)

    # 1. Generate User Profiles (LPU & Regional Indian Users)
    users_list = []
    user_ids = [f"LPU_USR_{i:04d}" for i in range(1, num_users + 1)]

    for u_id in user_ids:
        country = "IN"
        city_info = random.choice(CITIES_MAP["IN"])
        avg_amt = round(random.uniform(250.0, 1800.0), 2) # Normal transaction in INR
        max_amt = round(avg_amt * random.uniform(3.0, 6.0), 2)
        dev_id = f"DEV_LPU_{uuid.uuid4().hex[:8]}"

        users_list.append({
            "user_id": u_id,
            "created_at": datetime.now() - timedelta(days=random.randint(60, 365)),
            "account_status": "ACTIVE",
            "home_city": city_info[0],
            "home_country": country,
            "avg_tx_amount": avg_amt,
            "max_tx_amount": max_amt,
            "primary_device_id": dev_id,
            "risk_category": "LOW"
        })

    users_df = pd.DataFrame(users_list)

    # 2. Generate Transactions & Behavior
    tx_list = []
    behavior_list = []
    start_date = datetime.now() - timedelta(days=30)

    num_fraud = int(num_transactions * fraud_ratio)
    num_legit = num_transactions - num_fraud

    logger.info(f"Generating {num_legit} legitimate INR transactions and {num_fraud} fraud INR transactions...")

    # Generate Legitimate Transactions
    for _ in range(num_legit):
        user = random.choice(users_list)
        u_id = user["user_id"]
        tx_id = f"TX_LPU_{uuid.uuid4().hex[:10]}"
        timestamp = start_date + timedelta(seconds=random.randint(0, 30 * 86400))
        
        # Amount centered around user's mean (INR)
        amount = max(50.0, round(np.random.normal(user["avg_tx_amount"], user["avg_tx_amount"] * 0.3), 2))
        
        merchant = random.choice([m for m in MERCHANT_CATEGORIES if m not in config.HIGH_RISK_MERCHANTS])
        country = user["home_country"]
        city = user["home_city"]
        device = user["primary_device_id"]
        ip = f"106.210.{random.randint(1, 254)}.{random.randint(1, 254)}" # Indian IP pool

        tx_list.append({
            "tx_id": tx_id,
            "user_id": u_id,
            "amount": amount,
            "currency": "INR",
            "timestamp": timestamp,
            "merchant_category": merchant,
            "merchant_name": f"{merchant.split()[0]} Outlet",
            "location_city": city,
            "location_country": country,
            "device_id": device,
            "ip_address": ip,
            "payment_method": random.choice(PAYMENT_METHODS),
            "channel": random.choice(CHANNELS),
            "status": "APPROVED",
            "is_fraud": 0
        })

    # Inject Fraud Scenarios
    fraud_scenarios = ["IMPOSSIBLE_TRAVEL", "VELOCITY_SPIKE", "AMOUNT_SPIKE", "HIGH_RISK_MERCHANT"]

    for i in range(num_fraud):
        user = random.choice(users_list)
        u_id = user["user_id"]
        tx_id = f"TX_FRAUD_{i:04d}_{uuid.uuid4().hex[:6]}"
        scenario = random.choice(fraud_scenarios)
        timestamp = start_date + timedelta(seconds=random.randint(0, 30 * 86400))

        if scenario == "IMPOSSIBLE_TRAVEL":
            # Transact in Dubai / London 15 mins after LPU Phagwara
            foreign_country = random.choice(["AE", "UK", "SG"])
            city = CITIES_MAP[foreign_country][0][0]
            amount = round(random.uniform(15000.0, 150000.0), 2)
            merchant = "Electronics & Computers"
            device = f"DEV_FOREIGN_{uuid.uuid4().hex[:6]}"
            ip = f"210.{random.randint(1, 254)}.{random.randint(1, 254)}.{random.randint(1, 254)}"
        elif scenario == "VELOCITY_SPIKE":
            amount = round(random.uniform(2500.0, 18000.0), 2)
            merchant = "Digital Gaming Store"
            city = user["home_city"]
            country = user["home_country"]
            device = user["primary_device_id"]
            ip = f"106.210.{random.randint(1, 254)}.{random.randint(1, 254)}"
        elif scenario == "AMOUNT_SPIKE":
            amount = round(user["avg_tx_amount"] * random.uniform(8.0, 20.0), 2)
            merchant = "Luxury Jewelry & Goods"
            city = "Jalandhar"
            country = "IN"
            device = user["primary_device_id"]
            ip = f"106.210.{random.randint(1, 254)}.{random.randint(1, 254)}"
        else: # HIGH_RISK_MERCHANT
            amount = round(random.uniform(35000.0, 250000.0), 2)
            merchant = random.choice(config.HIGH_RISK_MERCHANTS)
            country = "AE"
            city = "Dubai"
            device = f"DEV_UNKNOWN_{uuid.uuid4().hex[:6]}"
            ip = f"185.{random.randint(1, 254)}.{random.randint(1, 254)}.{random.randint(1, 254)}"

        tx_list.append({
            "tx_id": tx_id,
            "user_id": u_id,
            "amount": amount,
            "currency": "INR",
            "timestamp": timestamp,
            "merchant_category": merchant,
            "merchant_name": f"{merchant.split()[0]} Global",
            "location_city": city,
            "location_country": country if 'country' in locals() else "IN",
            "device_id": device,
            "ip_address": ip,
            "payment_method": "UPI",
            "channel": "MOBILE",
            "status": "FLAGGED",
            "is_fraud": 1
        })

    tx_df = pd.DataFrame(tx_list)
    tx_df.sort_values(by="timestamp", inplace=True)

    # 3. Generate User Behavior Summary Records
    for user in users_list:
        u_id = user["user_id"]
        u_txs = tx_df[tx_df["user_id"] == u_id]
        count_24h = len(u_txs)
        amt_24h = float(u_txs["amount"].sum()) if not u_txs.empty else 0.0
        
        behavior_list.append({
            "user_id": u_id,
            "tx_count_24h": count_24h,
            "tx_amount_24h": round(amt_24h, 2),
            "velocity_1h": random.randint(0, 3),
            "distinct_cities_7d": len(u_txs["location_city"].unique()) if not u_txs.empty else 1,
            "night_tx_ratio": round(random.uniform(0.0, 0.25), 2),
            "last_tx_timestamp": u_txs["timestamp"].max() if not u_txs.empty else datetime.now(),
            "last_tx_city": u_txs.iloc[-1]["location_city"] if not u_txs.empty else user["home_city"],
            "last_tx_country": u_txs.iloc[-1]["location_country"] if not u_txs.empty else user["home_country"],
            "updated_at": datetime.now()
        })

    behavior_df = pd.DataFrame(behavior_list)

    # Save to Database
    db_manager.create_tables()
    db_manager.reset_database()
    bulk_insert_users(users_df)
    bulk_insert_transactions(tx_df)
    bulk_insert_user_behavior(behavior_df)

    logger.info("Successfully populated database with LPU Phagwara synthetic data!")
    return users_df, tx_df, behavior_df

if __name__ == "__main__":
    generate_synthetic_data()
