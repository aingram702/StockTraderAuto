# AI Trading Platform - Copilot Instructions

## Architecture Overview

This is a **GUI-based algorithmic trading platform** built on Alpaca broker API with real-time market data integration. The system has three core layers:

### Component Structure
- **`trading_platform.py`** - Main CustomTkinter GUI application with tabs for manual trading, portfolio management, analytics, and auto-trading controls
- **`alpaca_trader.py`** - Broker API wrapper (currently empty; implement Alpaca REST API methods here)
- **`strategy_engine.py`** - Technical indicator calculations (SMA, MACD, RSI, Bollinger Bands) and signal generation for automated trading
- **`data_manager.py`** - yfinance data fetching and caching with a configurable stock universe

### Data Flow
1. **User Input** → GUI (trading_platform.py)
2. **Order Execution** → AlpacaTrader (alpaca_trader.py)
3. **Strategy Signals** → StrategyEngine (strategy_engine.py)
4. **Market Data** → DataManager (data_manager.py) via yfinance

## Critical Implementation Notes

### Threading & Queue-Based Updates
The platform uses background threading with a queue system to prevent UI blocking:
- All broker calls, data fetches, and strategy scans run in daemon threads
- Updates are pushed to `self.update_queue` (Queue.Queue object)
- Main thread processes queue every 100ms in `process_updates()` method
- **Pattern**: Always wrap long operations with `threading.Thread(target=method, daemon=True).start()`

### Auto-Trading Loop
- `_auto_trading_loop()` runs continuously while `self.auto_trading_active = True`
- Strategy executes every 5 minutes with configurable parameters (max_positions, position_size, stop_loss, take_profit)
- Uses `threading.Event().wait()` for sleep intervals to allow graceful shutdown

### Credentials Management
- API keys stored in `credentials.enc` (JSON format, not actually encrypted currently)
- Auto-loads on startup; offers to reconnect if found
- Settings tab controls paper/live trading toggle

## Development Workflows

### Adding New Features
1. **UI Elements** - Add to appropriate tab in `setup_*_tab()` methods or create new tab in `create_widgets()`
2. **Data Operations** - Extend `DataManager` class (queries yfinance)
3. **Trading Logic** - Extend `StrategyEngine.generate_signal()` or add new strategy methods
4. **Broker Actions** - Implement in `AlpacaTrader` class (stub methods should match Alpaca SDK)

### Testing Strategy Changes
- Use `dry_run=False` parameter in `execute_strategy()` for paper trading
- Set paper trading mode in Settings tab before connecting
- Monitor logs in Auto Trading tab activity log

### Common Pattern: Background Operations
```python
def _operation_thread(self):
    try:
        result = do_work()
        self.update_queue.put(('result_type', result))
    except Exception as e:
        self.update_queue.put(('error', str(e)))

threading.Thread(target=self._operation_thread, daemon=True).start()
```

## Key Implementation Details

### Signal Generation Scoring System
- Uptrend (+3), Downtrend (-3), MACD bullish (+2/-2), RSI extremes (+2/-2), Bollinger Bands (+1/-1)
- **Buy Signal**: score ≥ +5 | **Sell Signal**: score ≤ -5 | **Hold**: -4 to +4
- Confidence = min(abs(score) / 10 * 100, 100)

### Position Management
- Scans 10 symbols per opportunity list
- Max positions controlled by slider (1-10)
- Position size as % of buying power (5-50%)
- Bracket orders with take_profit and stop_loss percentages

### Stock Universe
- Defined in `DataManager.__init__()` as dict {symbol: name}
- Customizable via Settings tab textbox
- Used by strategy engine for scanning

## External Dependencies
```
customtkinter      - Modern GUI framework
yfinance          - Market data fetching
pandas            - Data manipulation
matplotlib        - Charting
mplfinance        - Candlestick charts
ta               - Technical indicators (SMA, MACD, RSI, BB)
alpaca-trade-api - Broker API (to be implemented)
```

## Common Issues & Solutions

- **Empty alpaca_trader.py**: Implement methods like `get_account_info()`, `get_positions()`, `place_order()`, `place_bracket_order()`, `cancel_all_orders()`
- **UI Freezing**: Always use threading for API calls; never block main thread
- **Quote Errors**: yfinance may fail for delisted symbols; wrap in try/except
- **Chart Loading**: Historical data must have ≥50 candles; check data availability before plotting

## File References for Common Tasks
- **Manual Trading UI**: lines 321-467 in trading_platform.py
- **Auto Trading Loop**: `_auto_trading_loop()` method
- **Signal Generation**: `StrategyEngine.generate_signal()` in strategy_engine.py
- **Technical Indicators**: Lines 14-27 in strategy_engine.py
