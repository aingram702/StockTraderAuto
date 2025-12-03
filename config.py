"""
Configuration Management Module

Centralized configuration for the trading platform.
"""

import os
from typing import Dict, Any

# Application Settings
APP_NAME = "AI Trading Platform"
APP_VERSION = "2.0.0"

# Security Settings
CREDENTIALS_FILE = "credentials.enc"
SALT_FILE = ".salt"
PASSWORD_ITERATIONS = 100000

# Database Settings
DATABASE_FILE = "trading_database.db"
MAX_TRADE_HISTORY = 10000  # Maximum number of trades to keep in history

# Logging Settings
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "trading_platform.log")
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
LOG_BACKUP_COUNT = 5
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# API Settings
ALPACA_PAPER_URL = 'https://paper-api.alpaca.markets'
ALPACA_LIVE_URL = 'https://api.alpaca.markets'
API_TIMEOUT = 30  # seconds
API_RETRY_ATTEMPTS = 3
API_RETRY_DELAY = 1  # seconds

# Rate Limiting
RATE_LIMIT_CALLS = 200  # calls per minute
RATE_LIMIT_WINDOW = 60  # seconds

# Cache Settings
CACHE_TTL_QUOTE = 5  # seconds for real-time quotes
CACHE_TTL_HISTORICAL = 300  # seconds for historical data
CACHE_MAX_SIZE = 1000  # maximum cache entries

# Trading Settings
DEFAULT_MAX_POSITIONS = 3
DEFAULT_POSITION_SIZE = 0.10  # 10% of portfolio
DEFAULT_STOP_LOSS = 0.08  # 8% (fallback if ATR-based fails)
DEFAULT_TAKE_PROFIT = 0.15  # 15% (fallback if ATR-based fails)
MIN_POSITION_SIZE = 0.01  # 1%
MAX_POSITION_SIZE = 0.50  # 50%

# Enhanced Strategy Settings (NEW)
USE_ATR_POSITION_SIZING = True  # Use volatility-based position sizing
USE_ADX_FILTER = True  # Filter trades by trend strength
MIN_ADX_FOR_TRADE = 20  # Minimum ADX to enter trades (avoid choppy markets)
ATR_STOP_MULTIPLIER = 2.0  # Stop loss = ATR * this multiplier
ATR_TARGET_MULTIPLIER = 3.0  # Take profit = ATR * this multiplier (min 2:1 R:R) 
RISK_PER_TRADE = 0.01  # Risk 1% of equity per trade
STRONG_TREND_ADX = 30  # ADX above this = strong trend (boost confidence)


# Risk Management
MAX_DAILY_LOSS = 0.05  # 5% of account value
MAX_POSITION_CONCENTRATION = 0.30  # 30% per symbol
MIN_ACCOUNT_BALANCE = 1000  # Minimum account balance to trade

# UI Settings
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
REFRESH_INTERVAL = 1000  # milliseconds
CHART_PERIODS = {
    "1D": 1,
    "5D": 5,
    "1M": 30,
    "3M": 90,
    "6M": 180,
    "1Y": 365
}

# Auto-Refresh Settings
AUTO_REFRESH_ENABLED = True
AUTO_REFRESH_INTERVAL = 60  # seconds - refresh data every minute
AUTO_SCAN_INTERVAL = 60  # seconds - scan markets every minute during market hours
DASHBOARD_UPDATE_INTERVAL = 5  # seconds - update dashboard displays

# Market Hours (US Eastern Time)
MARKET_TIMEZONE = "America/New_York"
MARKET_HOURS_START = "09:30"  # Market opens at 9:30 AM EST
MARKET_HOURS_END = "16:00"    # Market closes at 4:00 PM EST
MARKET_DAYS = [0, 1, 2, 3, 4]  # Monday=0 through Friday=4

# Pre-market and After-hours
PREMARKET_START = "04:00"
AFTERHOURS_END = "20:00"

# Stock Universe - Default stocks to track
DEFAULT_STOCK_UNIVERSE = {
    'NVDA': 'NVIDIA',
    'GOOGL': 'Alphabet',
    'MSFT': 'Microsoft',
    'META': 'Meta',
    'AMD': 'AMD',
    'PLTR': 'Palantir',
    'IBM': 'IBM',
    'IONQ': 'IonQ',
    'TSM': 'TSMC',
    'AVGO': 'Broadcom',
    'RGTI': 'Rigetti',
    'KTOS': 'Kratos',
    'FRMI': 'Fermi',
    'CRWD': 'Crowdstrike',
    'LMT': 'Lockheed',
    'LHX': 'L3Harris'
}

# Validation Rules
SYMBOL_REGEX = r'^[A-Z]{1,5}$'
MIN_QUANTITY = 1
MAX_QUANTITY = 10000

# Environment variable names
ENV_API_KEY = "ALPACA_API_KEY"
ENV_API_SECRET = "ALPACA_API_SECRET"
ENV_PAPER_TRADING = "ALPACA_PAPER_TRADING"


def get_config() -> Dict[str, Any]:
    """
    Get configuration dictionary.
    
    Returns:
        Dictionary containing all configuration settings
    """
    return {
        'app_name': APP_NAME,
        'app_version': APP_VERSION,
        'credentials_file': CREDENTIALS_FILE,
        'database_file': DATABASE_FILE,
        'log_file': LOG_FILE,
        'rate_limit_calls': RATE_LIMIT_CALLS,
        'rate_limit_window': RATE_LIMIT_WINDOW,
        'cache_ttl_quote': CACHE_TTL_QUOTE,
        'cache_ttl_historical': CACHE_TTL_HISTORICAL,
        'default_max_positions': DEFAULT_MAX_POSITIONS,
        'default_position_size': DEFAULT_POSITION_SIZE,
        'default_stop_loss': DEFAULT_STOP_LOSS,
        'default_take_profit': DEFAULT_TAKE_PROFIT,
        'max_daily_loss': MAX_DAILY_LOSS,
        'max_position_concentration': MAX_POSITION_CONCENTRATION,
        'stock_universe': DEFAULT_STOCK_UNIVERSE
    }


def ensure_directories():
    """Create necessary directories if they don't exist."""
    os.makedirs(LOG_DIR, exist_ok=True)
