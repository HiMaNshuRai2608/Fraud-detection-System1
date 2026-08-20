# Enterprise Fraud Detection System (Python + ML + MySQL)

An end-to-end Enterprise-Grade **Fraud Detection System** built with Python, Machine Learning, MySQL database integration (with automated SQLite fallback), and an interactive Streamlit Web Analytics Dashboard.

## 🌟 Key Features & Core Attributes

1. **Transaction Monitoring**: Real-time transaction ingestion ledger, status tracking (`APPROVED`, `FLAGGED`, `REJECTED`), and searchable transaction monitoring log.
2. **User Behaviour Analysis**: Profiling user baseline spending (mean/max spend, primary device, home location), rolling 24h metrics, velocity calculation, and geographical travel speed anomalies ($km/h$).
3. **Fraud Detection Engine**: Configurable rule engine (velocity spikes, impossible travel speed, sudden amount multiplier, high-risk merchant categories) integrated with machine learning classification.
4. **Risk Scoring**: Multi-factor 0–100 risk score breakdown combining ML confidence (45%), rule severity (35%), and behavioral anomaly score (20%).
5. **Alert Management Workbench**: Fraud analyst triage dashboard for inspecting triggered risk drivers, assigning alerts, writing investigation notes, and updating resolution lifecycle (`NEW`, `UNDER_INVESTIGATION`, `CONFIRMED_FRAUD`, `RESOLVED_LEGITIMATE`, `DISMISSED`).
6. **Analytics Dashboard**: Multi-tab interactive Streamlit dashboard for high-level KPIs, live transaction simulation, ML model performance metrics (ROC-AUC, feature importance), and alert management.

---

## 🗄️ Database Schema & MySQL Setup

The system includes a dedicated `schema.sql` defining 6 tables:
- `users`: User profile & behavioral baseline
- `transactions`: Core transaction ledger
- `user_behavior`: Rolling behavioral metrics
- `fraud_rules`: Configurable fraud rule definitions
- `risk_scores`: Multi-factor risk score evaluation records
- `alerts`: Alert workbench queue

### MySQL Configuration
Set environment variables or update `config.py`:
```bash
export DB_TYPE="mysql"
export MYSQL_HOST="localhost"
export MYSQL_PORT="3306"
export MYSQL_USER="root"
export MYSQL_PASSWORD="your_password"
export MYSQL_DB="fraud_detection_db"
```
*Note: If MySQL server is not running on your machine, the system automatically falls back to an embedded SQLite database (`fraud_detection.db`) so it runs seamlessly out of the box!*

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Generate Synthetic Data & Train ML Model
```bash
python data/generator.py
python models/ml_engine.py
```

### 3. Launch Interactive Analytics Dashboard
```bash
python -m streamlit run app.py
```
Open your browser at `http://localhost:8501`.
