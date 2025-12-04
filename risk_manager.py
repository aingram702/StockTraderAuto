"""
Risk Management Module

Implements position sizing, risk limits, and portfolio risk metrics.
"""

from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

import config
from logger import trading_logger, system_logger


class RiskException(Exception):
    """Raised when risk limits are breached."""
    pass


@dataclass
class RiskLimits:
    """Risk limit configuration."""
    max_daily_loss: float = config.MAX_DAILY_LOSS
    max_position_size: float = config.MAX_POSITION_SIZE
    max_position_concentration: float = config.MAX_POSITION_CONCENTRATION
    min_account_balance: float = config.MIN_ACCOUNT_BALANCE
    max_positions: int = config.DEFAULT_MAX_POSITIONS


class RiskManager:
    """
    Manages trading risk and validates trades against risk limits.
    """
    
    def __init__(self, limits: Optional[RiskLimits] = None):
        """
        Initialize risk manager.
        
        Args:
            limits: Risk limit configuration
        """
        self.limits = limits or RiskLimits()
        self.daily_start_equity = None
        self.daily_trades = []
        self.risk_alerts = []
        
        # Drawdown tracking
        self.peak_equity = None
        self.max_drawdown = 0.0
        self.current_drawdown = 0.0
        self.trading_halted = False
        self.halt_reason = None
        
        # Trade limiting (NEW - prevent overtrading)
        self.daily_trade_count = 0
        self.max_daily_trades = config.MAX_DAILY_TRADES if hasattr(config, 'MAX_DAILY_TRADES') else 10
        self.last_trade_times = {}  # symbol -> timestamp for cooldown
        self.cooldown_minutes = config.TRADE_COOLDOWN_MINUTES if hasattr(config, 'TRADE_COOLDOWN_MINUTES') else 5
    
    def set_daily_start_equity(self, equity: float):
        """
        Set starting equity for the day.
        
        Args:
            equity: Starting equity
        """
        self.daily_start_equity = equity
        self.daily_trades = []
        self.risk_alerts = []
        trading_logger.info(f"Daily start equity set to ${equity:.2f}")
    
    def check_daily_loss_limit(self, current_equity: float) -> Tuple[bool, str]:
        """
        Check if daily loss limit is breached.
        
        Args:
            current_equity: Current account equity
            
        Returns:
            Tuple of (is_within_limit, message)
        """
        if self.daily_start_equity is None:
            self.set_daily_start_equity(current_equity)
            return True, "Daily start equity initialized"
        
        daily_loss = self.daily_start_equity - current_equity
        max_loss = self.daily_start_equity * self.limits.max_daily_loss
        
        if daily_loss > max_loss:
            msg = (
                f"Daily loss limit breached! "
                f"Loss: ${daily_loss:.2f} ({daily_loss/self.daily_start_equity*100:.2f}%), "
                f"Limit: ${max_loss:.2f} ({self.limits.max_daily_loss*100:.2f}%)"
            )
            trading_logger.error(msg)
            self.risk_alerts.append({
                'type': 'DAILY_LOSS_LIMIT',
                'message': msg,
                'timestamp': datetime.now()
            })
            return False, msg
        
        return True, f"Daily loss: ${daily_loss:.2f} / ${max_loss:.2f}"
    
    def check_position_size(
        self,
        position_value: float,
        account_equity: float
    ) -> Tuple[bool, str]:
        """
        Check if position size is within limits.
        
        Args:
            position_value: Value of the position
            account_equity: Total account equity
            
        Returns:
            Tuple of (is_within_limit, message)
        """
        position_pct = position_value / account_equity
        
        if position_pct > self.limits.max_position_size:
            msg = (
                f"Position size too large! "
                f"Size: {position_pct*100:.2f}%, "
                f"Limit: {self.limits.max_position_size*100:.2f}%"
            )
            trading_logger.warning(msg)
            return False, msg
        
        return True, f"Position size: {position_pct*100:.2f}%"
    
    def check_position_concentration(
        self,
        symbol: str,
        position_value: float,
        account_equity: float
    ) -> Tuple[bool, str]:
        """
        Check if symbol concentration is within limits.
        
        Args:
            symbol: Stock symbol
            position_value: Value of the position in this symbol
            account_equity: Total account equity
            
        Returns:
            Tuple of (is_within_limit, message)
        """
        concentration = position_value / account_equity
        
        if concentration > self.limits.max_position_concentration:
            msg = (
                f"Position concentration in {symbol} too high! "
                f"Concentration: {concentration*100:.2f}%, "
                f"Limit: {self.limits.max_position_concentration*100:.2f}%"
            )
            trading_logger.warning(msg)
            return False, msg
        
        return True, f"{symbol} concentration: {concentration*100:.2f}%"
    
    def check_max_positions(self, current_positions: int) -> Tuple[bool, str]:
        """
        Check if maximum number of positions is reached.
        
        Args:
            current_positions: Number of current positions
            
        Returns:
            Tuple of (is_within_limit, message)
        """
        if current_positions >= self.limits.max_positions:
            msg = (
                f"Maximum positions reached! "
                f"Current: {current_positions}, "
                f"Limit: {self.limits.max_positions}"
            )
            trading_logger.warning(msg)
            return False, msg
        
        return True, f"Positions: {current_positions}/{self.limits.max_positions}"
    
    def check_minimum_balance(self, account_balance: float) -> Tuple[bool, str]:
        """
        Check if account balance is above minimum.
        
        Args:
            account_balance: Current account balance
            
        Returns:
            Tuple of (is_within_limit, message)
        """
        if account_balance < self.limits.min_account_balance:
            msg = (
                f"Account balance below minimum! "
                f"Balance: ${account_balance:.2f}, "
                f"Minimum: ${self.limits.min_account_balance:.2f}"
            )
            trading_logger.warning(msg)
            return False, msg
        
        return True, f"Balance: ${account_balance:.2f}"
    
    def validate_trade(
        self,
        symbol: str,
        quantity: int,
        price: float,
        account_data: Dict[str, Any],
        current_positions: List[Dict[str, Any]]
    ) -> Tuple[bool, str]:
        """
        Validate trade against all risk limits.
        
        Args:
            symbol: Stock symbol
            quantity: Trade quantity
            price: Trade price
            account_data: Account information
            current_positions: Current positions
            
        Returns:
            Tuple of (is_valid, message)
            
        Raises:
            RiskException: If critical risk limit is breached
        """
        equity = account_data.get('equity', 0)
        cash = account_data.get('cash_balance', 0)
        
        # Check circuit breaker FIRST
        trading_allowed, msg = self.check_circuit_breaker(equity)
        if not trading_allowed:
            raise RiskException(msg)
        
        # Check daily loss limit
        within_limit, msg = self.check_daily_loss_limit(equity)
        if not within_limit:
            raise RiskException(msg)
        
        # Check daily trade limit (NEW - prevent overtrading)
        if self.daily_trade_count >= self.max_daily_trades:
            msg = f"Daily trade limit reached ({self.daily_trade_count}/{self.max_daily_trades})"
            trading_logger.warning(msg)
            raise RiskException(msg)
        
        # Check cooldown period (NEW - prevent rapid trading same symbol)
        if symbol in self.last_trade_times:
            last_trade = self.last_trade_times[symbol]
            time_since_last = (datetime.now() - last_trade).total_seconds() / 60
            if time_since_last < self.cooldown_minutes:
                msg = f"Cooldown active for {symbol}: {self.cooldown_minutes - time_since_last:.1f}min remaining"
                trading_logger.info(msg)
                return False, msg
        
        # Check minimum balance
        within_limit, msg = self.check_minimum_balance(cash)
        if not within_limit:
            raise RiskException(msg)
        
        # Check max positions
        within_limit, msg = self.check_max_positions(len(current_positions))
        if not within_limit:
            return False, msg
        
        # Check position size
        position_value = quantity * price
        within_limit, msg = self.check_position_size(position_value, equity)
        if not within_limit:
            return False, msg
        
        # Check concentration
        # Find existing position value for this symbol
        existing_value = 0
        for pos in current_positions:
            if pos['symbol'] == symbol:
                existing_value = pos.get('market_value', 0)
                break
        
        total_position_value = existing_value + position_value
        within_limit, msg = self.check_position_concentration(
            symbol,
            total_position_value,
            equity
        )
        if not within_limit:
            return False, msg
        
        trading_logger.info(f"Trade validated: {quantity} {symbol} @ ${price:.2f}")
        return True, "Trade validated successfully"
    
    def calculate_position_size(
        self,
        symbol: str,
        price: float,
        account_equity: float,
        risk_pct: Optional[float] = None
    ) -> int:
        """
        Calculate optimal position size based on risk parameters.
        
        Args:
            symbol: Stock symbol
            price: Stock price
            account_equity: Account equity
            risk_pct: Risk percentage (optional, uses default if not provided)
            
        Returns:
            Recommended quantity
        """
        if risk_pct is None:
            risk_pct = config.DEFAULT_POSITION_SIZE
        
        # Ensure risk percentage is within limits
        risk_pct = min(risk_pct, self.limits.max_position_size)
        
        position_value = account_equity * risk_pct
        quantity = int(position_value / price)
        
        trading_logger.debug(
            f"Position size calculation: {symbol} @ ${price:.2f}, "
            f"Risk: {risk_pct*100:.2f}%, Qty: {quantity}"
        )
        
        return quantity
    
    def calculate_portfolio_heat(self, positions: List[Dict[str, Any]]) -> float:
        """
        Calculate total portfolio heat (risk exposure).
        
        Args:
            positions: List of current positions
            
        Returns:
            Portfolio heat as percentage
        """
        if not positions:
            return 0.0
        
        total_risk = 0.0
        for pos in positions:
            # Simple calculation: assume 5% risk per position
            # In production, this would use actual stop loss levels
            total_risk += abs(pos.get('unrealized_plpc', 0))
        
        return total_risk
    
    def get_risk_report(
        self,
        account_data: Dict[str, Any],
        positions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive risk report.
        
        Args:
            account_data: Account information
            positions: Current positions
            
        Returns:
            Risk report dictionary
        """
        equity = account_data.get('equity', 0)
        daily_pl = account_data.get('day_pl', 0)
        
        # Calculate daily loss percentage
        if self.daily_start_equity:
            daily_loss_pct = (daily_pl / self.daily_start_equity) * 100
            daily_loss_remaining = (
                self.limits.max_daily_loss * self.daily_start_equity - abs(daily_pl)
            )
        else:
            daily_loss_pct = 0
            daily_loss_remaining = self.limits.max_daily_loss * equity
        
        # Calculate position utilization
        position_utilization = (
            len(positions) / self.limits.max_positions * 100
        )
        
        # Portfolio heat
        portfolio_heat = self.calculate_portfolio_heat(positions)
        
        return {
            'daily_loss_pct': daily_loss_pct,
            'daily_loss_limit': self.limits.max_daily_loss * 100,
            'daily_loss_remaining': daily_loss_remaining,
            'position_count': len(positions),
            'max_positions': self.limits.max_positions,
            'position_utilization': position_utilization,
            'portfolio_heat': portfolio_heat,
            'current_drawdown': self.current_drawdown * 100,
            'max_drawdown': self.max_drawdown * 100,
            'peak_equity': self.peak_equity,
            'trading_halted': self.trading_halted,
            'halt_reason': self.halt_reason,
            'risk_alerts': self.risk_alerts[-10:],  # Last 10 alerts
            'status': 'HALTED' if self.trading_halted else ('WARNING' if self.risk_alerts else 'OK')
        }
    
    def update_drawdown(self, current_equity: float) -> None:
        """
        Update drawdown tracking.
        
        Args:
            current_equity: Current account equity
        """
        # Initialize peak if needed
        if self.peak_equity is None:
            self.peak_equity = current_equity
            return
        
        # Update peak if new high
        if current_equity > self.peak_equity:
            self.peak_equity = current_equity
            self.current_drawdown = 0.0
        else:
            # Calculate drawdown from peak
            drawdown = (self.peak_equity - current_equity) / self.peak_equity
            self.current_drawdown = drawdown
            
            # Update max drawdown if necessary
            if drawdown > self.max_drawdown:
                self.max_drawdown = drawdown
                system_logger.warning(
                    f"New max drawdown: {drawdown*100:.2f}% "
                    f"(Peak: ${self.peak_equity:.2f}, Current: ${current_equity:.2f})"
                )
    
    def check_circuit_breaker(self, current_equity: float) -> Tuple[bool, str]:
        """
        Check if circuit breaker should halt trading.
        
        Args:
            current_equity: Current account equity
            
        Returns:
            Tuple of (trading_allowed, message)
        """
        # Update drawdown tracking
        self.update_drawdown(current_equity)
        
        # Check if already halted
        if self.trading_halted:
            return False, f"Trading halted: {self.halt_reason}"
        
        # Circuit breaker: configurable drawdown threshold
        MAX_DRAWDOWN_THRESHOLD = config.MAX_DRAWDOWN_THRESHOLD
        
        if self.current_drawdown >= MAX_DRAWDOWN_THRESHOLD:
            self.trading_halted = True
            self.halt_reason = (
                f"Maximum drawdown exceeded: {self.current_drawdown*100:.2f}% "
                f"(Threshold: {MAX_DRAWDOWN_THRESHOLD*100:.0f}%)"
            )
            trading_logger.error(f"🚨 CIRCUIT BREAKER TRIGGERED: {self.halt_reason}")
            self.risk_alerts.append({
                'type': 'CIRCUIT_BREAKER',
                'message': self.halt_reason,
                'timestamp': datetime.now(),
                'drawdown': self.current_drawdown
            })
            return False, self.halt_reason
        
        return True, f"Drawdown: {self.current_drawdown*100:.2f}%"
    
    def reset_circuit_breaker(self) -> None:
        """Reset circuit breaker (use with caution!)."""
        if self.trading_halted:
            trading_logger.warning("Circuit breaker reset - trading resumed")
        self.trading_halted = False
        self.halt_reason = None
    
    def reset_daily_limits(self):
        """Reset daily tracking and limits."""
        self.set_daily_start_equity(None)
        self.daily_trades = []
        self.risk_alerts = []
        
        # Reset trade limiting (IMPORTANT - prevents carrying over limits)
        self.daily_trade_count = 0  
        self.last_trade_times = {}
        
        trading_logger.info("Daily limits reset (equity, trades, cooldowns)")
    
    def reset_daily_tracking(self):
        """Alias for reset_daily_limits for compatibility."""
        self.reset_daily_limits()
