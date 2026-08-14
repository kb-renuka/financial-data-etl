"""
Configuration module for ETL pipeline.
Loads database credentials from environment variables.
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""
    
    # Database
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 5432))
    DB_NAME = os.getenv('DB_NAME', 'financial_db')
    DB_USER = os.getenv('DB_USER', 'postgres')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
    
    # SQLAlchemy connection string
    DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    # Pipeline settings
    BATCH_SIZE = 1000  # Records per commit
    LOG_LEVEL = 'INFO'
    
    # Data validation
    REQUIRED_COLUMNS = ['date', 'ticker', 'open', 'high', 'low', 'close', 'volume']
    MIN_PRICE = 0.01
    MAX_VOLUME = 10_000_000_000  # 10 billion shares max
    
    # File paths
    RAW_DATA_PATH = 'data/raw/trading_data.csv'
    PROCESSED_DATA_PATH = 'data/processed/'
    
    @classmethod
    def get_connection_string(cls):
        """Get database connection string"""
        return cls.DATABASE_URL


class DevelopmentConfig(Config):
    """Development-specific configuration"""
    LOG_LEVEL = 'DEBUG'
    BATCH_SIZE = 100


class ProductionConfig(Config):
    """Production-specific configuration"""
    LOG_LEVEL = 'WARNING'
    BATCH_SIZE = 5000


# Load appropriate config
ENV = os.getenv('ENVIRONMENT', 'development')
if ENV == 'production':
    config = ProductionConfig()
else:
    config = DevelopmentConfig()
