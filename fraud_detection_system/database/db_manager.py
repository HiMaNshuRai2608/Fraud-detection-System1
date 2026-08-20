"""
Database Manager for Fraud Detection System.
Supports MySQL database with automatic SQLite fallback.
"""
import sys
import os
import logging
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker, declarative_base
import pymysql

# Add parent directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

class DatabaseManager:
    def __init__ (self):
        self.engine = None
        self.SessionLocal = None
        self.db_type = config.DB_TYPE
        self.init_db_engine()

    def init_db_engine(self):
        """Attempts to connect to MySQL. Fallbacks to SQLite if MySQL is unavailable."""
        if self.db_type == "mysql":
            try:
                # First try creating MySQL database if it doesn't exist
                conn = pymysql.connect(
                    host=config.MYSQL_HOST,
                    port=config.MYSQL_PORT,
                    user=config.MYSQL_USER,
                    password=config.MYSQL_PASSWORD
                )
                with conn.cursor() as cursor:
                    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DB};")
                conn.close()

                mysql_url = f"mysql+pymysql://{config.MYSQL_USER}:{config.MYSQL_PASSWORD}@{config.MYSQL_HOST}:{config.MYSQL_PORT}/{config.MYSQL_DB}"
                self.engine = create_engine(mysql_url, pool_pre_ping=True, pool_recycle=3600)
                # Test connection
                with self.engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                logger.info(f"Connected successfully to MySQL Database: {config.MYSQL_DB}")
                self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
                return
            except Exception as e:
                logger.warning(f"Could not connect to MySQL ({e}). Falling back to SQLite database at {config.SQLITE_PATH}")
                self.db_type = "sqlite"

        # Fallback SQLite Connection
        sqlite_url = f"sqlite:///{config.SQLITE_PATH}"
        self.engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        logger.info(f"Connected successfully to SQLite Database at: {config.SQLITE_PATH}")

    def get_session(self):
        """Provides a database session."""
        if self.SessionLocal is None:
            self.init_db_engine()
        return self.SessionLocal()

    def create_tables(self):
        """Creates table schemas in target database (MySQL or SQLite)."""
        logger.info("Initializing database schema and tables...")
        
        # SQLite compatible SQL creation scripts
        create_queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id VARCHAR(50) PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                account_status VARCHAR(20) DEFAULT 'ACTIVE',
                home_city VARCHAR(100),
                home_country VARCHAR(100),
                avg_tx_amount DECIMAL(10, 2) DEFAULT 0.00,
                max_tx_amount DECIMAL(10, 2) DEFAULT 0.00,
                primary_device_id VARCHAR(100),
                risk_category VARCHAR(20) DEFAULT 'LOW'
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS transactions (
                tx_id VARCHAR(50) PRIMARY KEY,
                user_id VARCHAR(50) NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                currency VARCHAR(10) DEFAULT 'USD',
                timestamp TIMESTAMP NOT NULL,
                merchant_category VARCHAR(100) NOT NULL,
                merchant_name VARCHAR(100),
                location_city VARCHAR(100),
                location_country VARCHAR(100),
                device_id VARCHAR(100),
                ip_address VARCHAR(45),
                payment_method VARCHAR(50),
                channel VARCHAR(20) DEFAULT 'WEB',
                status VARCHAR(20) DEFAULT 'PENDING',
                is_fraud INT DEFAULT 0
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS user_behavior (
                behavior_id INTEGER PRIMARY KEY AUTOINCREMENT if_sqlite,
                user_id VARCHAR(50) NOT NULL,
                tx_count_24h INT DEFAULT 0,
                tx_amount_24h DECIMAL(10, 2) DEFAULT 0.00,
                velocity_1h INT DEFAULT 0,
                distinct_cities_7d INT DEFAULT 1,
                night_tx_ratio FLOAT DEFAULT 0.0,
                last_tx_timestamp TIMESTAMP,
                last_tx_city VARCHAR(100),
                last_tx_country VARCHAR(100),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS fraud_rules (
                rule_id VARCHAR(30) PRIMARY KEY,
                rule_name VARCHAR(100) NOT NULL,
                description TEXT,
                condition_expression VARCHAR(255) NOT NULL,
                severity_weight DECIMAL(5, 2) DEFAULT 10.00,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS risk_scores (
                score_id INTEGER PRIMARY KEY AUTOINCREMENT if_sqlite,
                tx_id VARCHAR(50) NOT NULL UNIQUE,
                user_id VARCHAR(50) NOT NULL,
                ml_probability FLOAT DEFAULT 0.0,
                rule_severity_score FLOAT DEFAULT 0.0,
                behavior_anomaly_score FLOAT DEFAULT 0.0,
                composite_risk_score FLOAT DEFAULT 0.0,
                risk_level VARCHAR(20) DEFAULT 'LOW',
                triggered_rules TEXT,
                decision VARCHAR(30) DEFAULT 'APPROVED',
                evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        ]

        with self.engine.connect() as conn:
            for q in create_queries:
                if self.db_type == "sqlite":
                    q_formatted = q.replace("INTEGER PRIMARY KEY AUTOINCREMENT if_sqlite", "INTEGER PRIMARY KEY AUTOINCREMENT")
                else:
                    q_formatted = q.replace("INTEGER PRIMARY KEY AUTOINCREMENT if_sqlite", "INT AUTO_INCREMENT PRIMARY KEY")
                conn.execute(text(q_formatted))
            conn.commit()

        # Seed initial rules
        self._seed_default_rules()
        logger.info("Database schema initialized successfully.")

    def _seed_default_rules(self):
        rules = [
            ("R001", "High Velocity Spike", "More than 5 transactions in 1 hour", "velocity_1h > 5", 25.0),
            ("R002", "Impossible Travel Speed", "Geographical distance indicates travel speed > 800 km/h", "speed_kmh > 800", 35.0),
            ("R003", "Sudden Amount Multiplier", "Transaction amount > 4x user historical mean", "amount_ratio > 4.0", 20.0),
            ("R004", "High-Risk Merchant Sector", "Transaction at Crypto, Wire Transfer, or Gambling merchant", "is_high_risk_merchant == True", 15.0),
            ("R005", "New Device & Foreign Location", "Transaction from unregistered device in foreign country", "unregistered_device AND foreign_country", 30.0)
        ]
        with self.engine.connect() as conn:
            for r_id, name, desc, cond, weight in rules:
                if self.db_type == "sqlite":
                    conn.execute(text("""
                        INSERT OR IGNORE INTO fraud_rules (rule_id, rule_name, description, condition_expression, severity_weight, is_active)
                        VALUES (:rule_id, :rule_name, :description, :condition_expression, :severity_weight, 1)
                    """), {"rule_id": r_id, "rule_name": name, "description": desc, "condition_expression": cond, "severity_weight": weight})
                else:
                    conn.execute(text("""
                        INSERT INTO fraud_rules (rule_id, rule_name, description, condition_expression, severity_weight, is_active)
                        VALUES (:rule_id, :rule_name, :description, :condition_expression, :severity_weight, TRUE)
                        ON DUPLICATE KEY UPDATE rule_name=VALUES(rule_name);
                    """), {"rule_id": r_id, "rule_name": name, "description": desc, "condition_expression": cond, "severity_weight": weight})
            conn.commit()

    def reset_database(self):
        """Clears all records from tables to allow re-populating clean synthetic data."""
        tables = ["alerts", "risk_scores", "user_behavior", "transactions", "users"]
        with self.engine.connect() as conn:
            for tbl in tables:
                try:
                    conn.execute(text(f"DELETE FROM {tbl};"))
                except Exception as e:
                    logger.warning(f"Could not clear table {tbl}: {e}")
            conn.commit()
        logger.info("Database records cleared for clean data generation.")

db_manager = DatabaseManager()
