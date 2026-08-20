"""
Machine Learning Engine for Fraud Detection System.
Trains classifier model, evaluates performance metrics, and computes real-time fraud probability.
"""
import os
import sys
import logging
import joblib
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import roc_auc_score, precision_score, recall_score, f1_score, confusion_matrix

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from database.db_manager import db_manager
from models.feature_engineering import prepare_dataset_for_ml, extract_transaction_features

logger = logging.getLogger(__name__)

# Feature Column Definitions
NUMERICAL_FEATURES = ["amount", "amount_ratio", "amount_diff", "speed_kmh", "is_new_device", "is_foreign_country", "is_high_risk_merchant", "is_night_tx"]
CATEGORICAL_FEATURES = ["merchant_category", "channel", "payment_method"]

class FraudMLEngine:
    def __init__(self):
        self.model_path = config.MODEL_PATH
        self.pipeline = None

    def build_pipeline(self):
        """Creates standard ML preprocessing and Random Forest pipeline."""
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), NUMERICAL_FEATURES),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES)
            ]
        )

        pipeline = Pipeline(steps=[
            ("preprocessor", preprocessor),
            ("classifier", RandomForestClassifier(n_estimators=100, max_depth=12, class_weight="balanced", random_state=42))
        ])
        return pipeline

    def train_model(self, force_retrain=False):
        """Trains ML model on transactions database and saves to disk."""
        if os.path.exists(self.model_path) and not force_retrain:
            logger.info(f"Loading existing ML model from {self.model_path}")
            self.pipeline = joblib.load(self.model_path)
            return True, {}

        logger.info("Fetching transaction data for ML training...")
        with db_manager.engine.connect() as conn:
            tx_df = pd.read_sql("SELECT * FROM transactions", conn)
            users_df = pd.read_sql("SELECT * FROM users", conn)

        if tx_df.empty or len(tx_df) < 50:
            logger.warning("Insufficient data for ML model training.")
            return False, {}

        logger.info(f"Preparing dataset with {len(tx_df)} rows...")
        dataset_df = prepare_dataset_for_ml(tx_df, users_df)

        X = dataset_df[NUMERICAL_FEATURES + CATEGORICAL_FEATURES]
        y = dataset_df["is_fraud"]

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

        logger.info("Training Random Forest Fraud Classifier...")
        self.pipeline = self.build_pipeline()
        self.pipeline.fit(X_train, y_train)

        # Evaluation
        y_pred = self.pipeline.predict(X_test)
        y_proba = self.pipeline.predict_proba(X_test)[:, 1]

        auc = roc_auc_score(y_test, y_proba)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        cm = confusion_matrix(y_test, y_pred).tolist()

        metrics = {
            "roc_auc": round(auc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "confusion_matrix": cm,
            "total_samples": len(X),
            "test_samples": len(X_test)
        }

        logger.info(f"Model trained successfully! ROC-AUC: {auc:.4f}, Precision: {prec:.4f}, Recall: {rec:.4f}, F1: {f1:.4f}")

        # Save model
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(self.pipeline, self.model_path)
        logger.info(f"Model persisted to {self.model_path}")

        return True, metrics

    def predict_fraud_probability(self, tx_dict, user_profile, last_tx=None):
        """Computes fraud probability (0.0 to 1.0) for a single incoming transaction."""
        if self.pipeline is None:
            if os.path.exists(self.model_path):
                self.pipeline = joblib.load(self.model_path)
            else:
                self.train_model()

        feat_dict = extract_transaction_features(tx_dict, user_profile, last_tx)
        df_single = pd.DataFrame([feat_dict])
        
        # Predict probability
        proba = float(self.pipeline.predict_proba(df_single[NUMERICAL_FEATURES + CATEGORICAL_FEATURES])[0, 1])
        return round(proba, 4), feat_dict

    def get_feature_importances(self):
        """Extracts top feature importances from trained model pipeline."""
        if self.pipeline is None:
            if os.path.exists(self.model_path):
                self.pipeline = joblib.load(self.model_path)
            else:
                return pd.DataFrame()

        preprocessor = self.pipeline.named_steps["preprocessor"]
        classifier = self.pipeline.named_steps["classifier"]

        # Feature names after OneHotEncoding
        cat_encoder = preprocessor.named_transformers_["cat"]
        cat_feature_names = list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES))
        feature_names = NUMERICAL_FEATURES + cat_feature_names

        importances = classifier.feature_importances_
        imp_df = pd.DataFrame({
            "feature": feature_names,
            "importance": importances
        }).sort_values(by="importance", ascending=False).reset_index(drop=True)

        return imp_df

ml_engine = FraudMLEngine()
