-- Fraud Detection System MySQL Database Schema (Lovely Professional University - Phagwara Edition)
-- Attribute 1: Transaction Monitoring
-- Attribute 2: User Behaviour Analysis
-- Attribute 3: Fraud Detection Engine
-- Attribute 4: Risk Scoring
-- Attribute 5: Alert Management
-- Attribute 6: Analytics Dashboard Support

CREATE DATABASE IF NOT EXISTS fraud_detection_db;
USE fraud_detection_db;

-- 1. Users Table (User Behaviour Profiling Baseline)
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    account_status VARCHAR(20) DEFAULT 'ACTIVE',
    home_city VARCHAR(100),
    home_country VARCHAR(100),
    avg_tx_amount DECIMAL(10, 2) DEFAULT 0.00,
    max_tx_amount DECIMAL(10, 2) DEFAULT 0.00,
    primary_device_id VARCHAR(100),
    risk_category VARCHAR(20) DEFAULT 'LOW'
);

-- 2. Transactions Table (Transaction Monitoring)
CREATE TABLE IF NOT EXISTS transactions (
    tx_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'INR',
    timestamp DATETIME NOT NULL,
    merchant_category VARCHAR(100) NOT NULL,
    merchant_name VARCHAR(100),
    location_city VARCHAR(100),
    location_country VARCHAR(100),
    device_id VARCHAR(100),
    ip_address VARCHAR(45),
    payment_method VARCHAR(50),
    channel VARCHAR(20) DEFAULT 'WEB',
    status VARCHAR(20) DEFAULT 'PENDING',
    is_fraud INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 3. User Behavior Table (Rolling Metrics for User Behaviour Analysis)
CREATE TABLE IF NOT EXISTS user_behavior (
    behavior_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL,
    tx_count_24h INT DEFAULT 0,
    tx_amount_24h DECIMAL(10, 2) DEFAULT 0.00,
    velocity_1h INT DEFAULT 0,
    distinct_cities_7d INT DEFAULT 1,
    night_tx_ratio FLOAT DEFAULT 0.0,
    last_tx_timestamp DATETIME,
    last_tx_city VARCHAR(100),
    last_tx_country VARCHAR(100),
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 4. Fraud Rules Table (Fraud Detection Engine Configuration)
CREATE TABLE IF NOT EXISTS fraud_rules (
    rule_id VARCHAR(30) PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL,
    description TEXT,
    condition_expression VARCHAR(255) NOT NULL,
    severity_weight DECIMAL(5, 2) DEFAULT 10.00,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 5. Risk Scores Table (Risk Scoring Engine Results)
CREATE TABLE IF NOT EXISTS risk_scores (
    score_id INT AUTO_INCREMENT PRIMARY KEY,
    tx_id VARCHAR(50) NOT NULL UNIQUE,
    user_id VARCHAR(50) NOT NULL,
    ml_probability FLOAT DEFAULT 0.0,
    rule_severity_score FLOAT DEFAULT 0.0,
    behavior_anomaly_score FLOAT DEFAULT 0.0,
    composite_risk_score FLOAT DEFAULT 0.0,
    risk_level VARCHAR(20) DEFAULT 'LOW',
    triggered_rules JSON,
    decision VARCHAR(30) DEFAULT 'APPROVED',
    evaluated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tx_id) REFERENCES transactions(tx_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 6. Alerts Table (Alert Management Workbench)
CREATE TABLE IF NOT EXISTS alerts (
    alert_id VARCHAR(50) PRIMARY KEY,
    tx_id VARCHAR(50) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    risk_score FLOAT NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    status VARCHAR(30) DEFAULT 'NEW',
    assigned_to VARCHAR(100) DEFAULT 'Unassigned',
    trigger_reason TEXT,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (tx_id) REFERENCES transactions(tx_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Pre-populate default Fraud Detection Rules
INSERT INTO fraud_rules (rule_id, rule_name, description, condition_expression, severity_weight, is_active) VALUES
('R001', 'High Velocity Spike', 'More than 5 transactions in 1 hour', 'velocity_1h > 5', 25.00, TRUE),
('R002', 'Impossible Travel Speed', 'Geographical distance indicates travel speed > 800 km/h', 'speed_kmh > 800', 35.00, TRUE),
('R003', 'Sudden Amount Multiplier', 'Transaction amount > 4x user historical mean', 'amount_ratio > 4.0', 20.00, TRUE),
('R004', 'High-Risk Merchant Sector', 'Transaction at Crypto, Wire Transfer, or Gambling merchant', 'is_high_risk_merchant == True', 15.00, TRUE),
('R005', 'New Device & Foreign Location', 'Transaction from unregistered device in foreign country', 'unregistered_device AND foreign_country', 30.00, TRUE)
ON DUPLICATE KEY UPDATE rule_name=VALUES(rule_name);
