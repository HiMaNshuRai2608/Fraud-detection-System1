"""
Configuration file for Fraud Detection System (Lovely Professional University, Phagwara Edition).
Supports MySQL database connection with SQLite fallback.
Localized for Indian Currency (INR ₹) and regional geography.
"""
import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database Configuration
DB_TYPE = os.getenv("DB_TYPE", "mysql")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "fraud_detection_db")

SQLITE_PATH = os.path.join(BASE_DIR, "fraud_detection.db")

# Model Configuration
MODEL_PATH = os.path.join(BASE_DIR, "models", "saved_model.joblib")
ENCODER_PATH = os.path.join(BASE_DIR, "models", "saved_encoder.joblib")

# Currency Settings
DEFAULT_CURRENCY = "INR"
CURRENCY_SYMBOL = "₹"

# Fraud Thresholds
RISK_THRESHOLD_MEDIUM = 35.0  # Scores >= 35 flagged for review
RISK_THRESHOLD_HIGH = 70.0    # Scores >= 70 auto-blocked

# Risk Weights
WEIGHT_ML = 0.45
WEIGHT_RULE = 0.35
WEIGHT_BEHAVIOR = 0.20

# Rule Thresholds
VELOCITY_1H_THRESHOLD = 5          # > 5 tx in 1h
IMPOSSIBLE_TRAVEL_SPEED_KMH = 800  # > 800 km/h between consecutive transactions
AMOUNT_SPIKE_MULTIPLIER = 4.0      # > 4x user's historical mean

HIGH_RISK_MERCHANTS = [
    "Crypto Exchange", "Wire Transfer Service", "Online Gambling",
    "Luxury Goods Retailer", "High-Risk Gaming", "Offshore Service"
]
