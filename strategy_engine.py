"""
Strategy Engine Module

Enhanced trading strategy engine with backtesting and performance tracking.
"""

import yfinance as yf
from ta.trend import SMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands
import time
from typing import Dict, Any, Optional, List
import pandas as pd

import config
from logger import trading_logger, system_logger


class StrategyEngine:
    """
    Enhanced trading strategy engine with signal generation and backtesting.
    """
    
    def __init__(self, trader, data_manager):
        """
        Initialize strategy engine.
        
        Args:
            trader: AlpacaTrader instance
            data_manager: DataManager instance
        """
        self.trader = trader
        self.data_manager = data_manager
        
        # Strategy parameters
        self.max_positions = config.DEFAULT_MAX_POSITIONS
        self.position_size = config.DEFAULT_POSITION_SIZE
        self.stop_loss = config.DEFAULT_STOP_LOSS
        self.take_profit = config.DEFAULT_TAKE_PROFIT
        
        # Performance tracking
        self.signals_generated = 0
        self.trades_executed = 0
        
        system_logger.info("Strategy engine initialized")
    
    def update_parameters(
        self,
        max_positions: Optional[int] = None,
        position_size: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ):
        """
        Update strategy parameters.
        
        Args:
            max_positions: Maximum number of positions
            position_size: Position size as percentage of portfolio
            stop_loss: Stop loss percentage
            take_profit: Take profit percentage
        """
        if max_positions is not None:
            self.max_positions = max_positions
        if position_size is not None:
            self.position_size = min(position_size, config.MAX_POSITION_SIZE)
        if stop_loss is not None:
            self.stop_loss = stop_loss
        if take_profit is not None:
            self.take_profit = take_profit
        
        trading_logger.info(
            f"Strategy parameters updated: max_pos={self.max_positions}, "
            f"size={self.position_size*100:.1f}%, sl={self.stop_loss*100:.1f}%, "
            f"tp={self.take_profit*100:.1f}%"
        )
    
    def calculate_indicators(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Calculate technical indicators for a dataframe.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with indicators added or None if error
        """
        if df is None or len(df) < 50:
            return None
        
        try:
            # Simple Moving Averages
            df['SMA_20'] = SMAIndicator(df['Close'], window=20).sma_indicator()
            df['SMA_50'] = SMAIndicator(df['Close'], window=50).sma_indicator()
            
            # MACD
            macd = MACD(df['Close'])
            df['MACD'] = macd.macd()
            df['MACD_Signal'] = macd.macd_signal()
            df['MACD_Hist'] = macd.macd_diff()
            
            # RSI
            df['RSI'] = RSIIndicator(df['Close'], window=14).rsi()
            
            # Bollinger Bands
            bollinger = BollingerBands(df['Close'])
            df['BB_High'] = bollinger.bollinger_hband()
            df['BB_Low'] = bollinger.bollinger_lband()
            df['BB_Mid'] = bollinger.bollinger_mavg()
            
            # Volume
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            
            # Price momentum
            df['Returns'] = df['Close'].pct_change()
            df['Momentum'] = df['Close'].pct_change(periods=10)
            
            return df
            
        except Exception as e:
            system_logger.error(f"Error calculating indicators: {str(e)}")
            return None
    
    def generate_signal(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Generate trading signal for a symbol using technical analysis.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Signal dictionary or None if error
        """
        try:
            df = self.data_manager.get_historical_data(symbol, 180)
            
            if df is None or len(df) < 50:
                return None
            
            df = self.calculate_indicators(df)
            if df is None:
                return None
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            score = 0
            signals = []
            confidence_factors = []
            
            # Trend Analysis (Weight: 30%)
            if latest['Close'] > latest['SMA_20'] > latest['SMA_50']:
                score += 3
                signals.append("Uptrend (SMA)")
                confidence_factors.append(0.3)
            elif latest['Close'] < latest['SMA_20'] < latest['SMA_50']:
                score -= 3
                signals.append("Downtrend (SMA)")
                confidence_factors.append(0.3)
            
            # MACD Analysis (Weight: 25%)
            if latest['MACD'] > latest['MACD_Signal'] and prev['MACD'] <= prev['MACD_Signal']:
                score += 3
                signals.append("MACD bullish crossover")
                confidence_factors.append(0.25)
            elif latest['MACD'] < latest['MACD_Signal'] and prev['MACD'] >= prev['MACD_Signal']:
                score -= 3
                signals.append("MACD bearish crossover")
                confidence_factors.append(0.25)
            elif latest['MACD'] > latest['MACD_Signal']:
                score += 2
                signals.append("MACD bullish")
                confidence_factors.append(0.15)
            else:
                score -= 2
                confidence_factors.append(0.15)
            
            # RSI Analysis (Weight: 20%)
            if latest['RSI'] < 30:
                score += 2
                signals.append("RSI oversold")
                confidence_factors.append(0.2)
            elif latest['RSI'] > 70:
                score -= 2
                signals.append("RSI overbought")
                confidence_factors.append(0.2)
            elif 40 < latest['RSI'] < 60:
                # Neutral RSI
                confidence_factors.append(0.1)
            
            # Bollinger Bands (Weight: 15%)
            if latest['Close'] < latest['BB_Low']:
                score += 1
                signals.append("Below lower BB")
                confidence_factors.append(0.15)
            elif latest['Close'] > latest['BB_High']:
                score -= 1
                signals.append("Above upper BB")
                confidence_factors.append(0.15)
            
            # Volume Analysis (Weight: 10%)
            if latest['Volume'] > latest['Volume_SMA'] * 1.5:
                if score > 0:
                    score += 1
                    signals.append("High volume confirmation")
                else:
                    score -= 1
                    signals.append("High volume warning")
                confidence_factors.append(0.1)
            
            # Determine action
            if score >= 5:
                action = 'BUY'
            elif score <= -5:
                action = 'SELL'
            else:
                action = 'HOLD'
            
            # Calculate confidence
            confidence = min(abs(score) / 10 * 100, 100)
            
            signal = {
                'action': action,
                'score': score,
                'price': latest['Close'],
                'confidence': confidence,
                'signals': signals,
                'rsi': latest['RSI'],
                'macd': latest['MACD'],
                'macd_signal': latest['MACD_Signal'],
                'sma_20': latest['SMA_20'],
                'sma_50': latest['SMA_50'],
                'volume_ratio': latest['Volume'] / latest['Volume_SMA'] if latest['Volume_SMA'] > 0 else 1
            }
            
            self.signals_generated += 1
            
            system_logger.debug(
                f"Signal generated for {symbol}: {action} (score={score}, conf={confidence:.1f}%)"
            )
            
            return signal
            
        except Exception as e:
            system_logger.error(f"Error generating signal for {symbol}: {str(e)}")
            return None
    
    def scan_opportunities(self) -> List[Dict[str, Any]]:
        """
        Scan stock universe for trading opportunities.
        
        Returns:
            List of opportunities sorted by confidence
        """
        opportunities = []
        
        trading_logger.info(f"Scanning {len(self.data_manager.stock_universe)} symbols for opportunities...")
        
        for symbol in self.data_manager.stock_universe.keys():
            try:
                signal = self.generate_signal(symbol)
                
                if signal and signal['action'] in ['BUY', 'SELL']:
                    opportunities.append({
                        'symbol': symbol,
                        'name': self.data_manager.stock_universe[symbol],
                        **signal
                    })
                
                # Rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                system_logger.warning(f"Error scanning {symbol}: {str(e)}")
                continue
        
        # Sort by confidence
        opportunities.sort(key=lambda x: x['confidence'], reverse=True)
        
        trading_logger.info(f"Found {len(opportunities)} trading opportunities")
        
        return opportunities
    
    def execute_strategy(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Execute trading strategy based on signals.
        
        Args:
            dry_run: If True, only simulate trades
            
        Returns:
            Dictionary with execution results
        """
        try:
            # Get current positions
            positions = self.trader.get_positions()
            current_symbols = {p['symbol'] for p in positions}
            
            # Get account info
            account = self.trader.get_account_info()
            buying_power = account['buying_power']
            equity = account['equity']
            
            # Check if we can add more positions
            if len(positions) >= self.max_positions:
                trading_logger.info(
                    f"Max positions ({self.max_positions}) reached, skipping new trades"
                )
                return {
                    'status': 'max_positions_reached',
                    'current_positions': len(positions),
                    'max_positions': self.max_positions
                }
            
            # Scan for opportunities
            opportunities = self.scan_opportunities()
            
            executed_trades = []
            
            # Execute trades for top opportunities
            for opp in opportunities:
                if len(current_symbols) >= self.max_positions:
                    break
                
                symbol = opp['symbol']
                action = opp['action']
                
                # Only buy if we don't have this position
                if action == 'BUY' and symbol not in current_symbols:
                    # Calculate position size
                    position_value = equity * self.position_size
                    price = opp['price']
                    qty = int(position_value / price)
                    
                    if qty > 0:
                        # Calculate targets
                        take_profit = price * (1 + self.take_profit)
                        stop_loss = price * (1 - self.stop_loss)
                        
                        if dry_run:
                            trading_logger.info(
                                f"DRY RUN: Would BUY {qty} {symbol} @ ${price:.2f} "
                                f"(TP: ${take_profit:.2f}, SL: ${stop_loss:.2f})"
                            )
                        else:
                            try:
                                # Place bracket order
                                order = self.trader.place_bracket_order(
                                    symbol=symbol,
                                    quantity=qty,
                                    side='buy',
                                    take_profit_price=take_profit,
                                    stop_loss_price=stop_loss
                                )
                                
                                executed_trades.append({
                                    'symbol': symbol,
                                    'action': 'BUY',
                                    'quantity': qty,
                                    'price': price,
                                    'order_id': order['id']
                                })
                                
                                current_symbols.add(symbol)
                                self.trades_executed += 1
                                
                            except Exception as e:
                                system_logger.error(f"Failed to execute trade for {symbol}: {str(e)}")
            
            return {
                'status': 'completed',
                'opportunities_found': len(opportunities),
                'trades_executed': len(executed_trades),
                'trades': executed_trades,
                'dry_run': dry_run
            }
            
        except Exception as e:
            system_logger.error(f"Strategy execution error: {str(e)}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def backtest_signal(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> Optional[Dict[str, Any]]:
        """
        Backtest strategy on historical data.
        
        Args:
            symbol: Stock symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            Backtest results dictionary
        """
        try:
            # This is a simplified backtest - production would be more sophisticated
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date)
            
            if df is None or len(df) < 50:
                return None
            
            df = self.calculate_indicators(df)
            if df is None:
                return None
            
            # Simple backtest logic
            trades = 0
            wins = 0
            total_return = 0
            
            # This is a placeholder for actual backtesting logic
            # Production implementation would track entries/exits properly
            
            return {
                'symbol': symbol,
                'period': f"{start_date} to {end_date}",
                'total_trades': trades,
                'winning_trades': wins,
                'total_return': total_return
            }
            
        except Exception as e:
            system_logger.error(f"Backtest error for {symbol}: {str(e)}")
            return None
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get strategy performance statistics.
        
        Returns:
            Performance statistics dictionary
        """
        return {
            'signals_generated': self.signals_generated,
            'trades_executed': self.trades_executed,
            'max_positions': self.max_positions,
            'position_size': self.position_size,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit
        }
