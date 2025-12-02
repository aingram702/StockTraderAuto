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
        
        # Check daily loss limit
        within_limit, msg = self.check_daily_loss_limit(equity)
        if not within_limit:
            raise RiskException(msg)
        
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
            'risk_alerts': self.risk_alerts[-10:],  # Last 10 alerts
            'status': 'OK' if not self.risk_alerts else 'WARNING'
        }
    
    def reset_daily_limits(self):
        """Reset daily risk tracking."""
        self.daily_start_equity = None
        self.daily_trades = []
        self.risk_alerts = []
        trading_logger.info("Daily risk limits reset")
