"""
Trade Queue Module

Manages queued trades for execution during market hours.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, time
from dataclasses import dataclass, asdict
import json

from logger import trading_logger, system_logger
from market_hours import market_hours


@dataclass
class QueuedTrade:
    """Represents a queued trade."""
    symbol: str
    quantity: int
    side: str  # 'buy' or 'sell'
    price: float
    stop_loss: float
    take_profit: float
    queued_at: datetime
    reason: str = "After hours"
    executed: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['queued_at'] = self.queued_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'QueuedTrade':
        """Create from dictionary."""
        data['queued_at'] = datetime.fromisoformat(data['queued_at'])
        return cls(**data)


class TradeQueue:
    """
    Manages trade queue for after-hours execution.
    """
    
    def __init__(self, queue_file: str = 'trade_queue.json'):
        """
        Initialize trade queue.
        
        Args:
            queue_file: File to persist queue
        """
        self.queue_file = queue_file
        self.queued_trades: List[QueuedTrade] = []
        self.load_queue()
    
    def is_market_open(self) -> bool:
        """Check if market is currently open."""
        return market_hours.is_market_open()
    
    def add_trade(
        self,
        symbol: str,
        quantity: int,
        side: str,
        price: float,
        stop_loss: float,
        take_profit: float,
        reason: str = "After hours"
    ) -> QueuedTrade:
        """
        Add trade to queue.
        
        Args:
            symbol: Stock symbol
            quantity: Trade quantity
            side: 'buy' or 'sell'
            price: Expected price
            stop_loss: Stop loss price
            take_profit: Take profit price
            reason: Reason for queueing
            
        Returns:
            QueuedTrade object
        """
        trade = QueuedTrade(
            symbol=symbol,
            quantity=quantity,
            side=side,
            price=price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            queued_at=datetime.now(),
            reason=reason
        )
        
        self.queued_trades.append(trade)
        self.save_queue()
        
        trading_logger.info(
            f"⏰ Trade queued: {side.upper()} {quantity} {symbol} @ ${price:.2f} "
            f"(Reason: {reason})"
        )
        
        return trade
    
    def get_pending_trades(self) -> List[QueuedTrade]:
        """Get all pending (non-executed) trades."""
        return [t for t in self.queued_trades if not t.executed]
    
    def execute_queued_trade(self, trade: QueuedTrade, trader) -> bool:
        """
        Execute a queued trade.
        
        Args:
            trade: QueuedTrade to execute
            trader: AlpacaTrader instance
            
        Returns:
            True if successful
        """
        try:
            # Check if market is open
            if not self.is_market_open():
                trading_logger.warning(f"Cannot execute {trade.symbol}: Market closed")
                return False
            
            # Execute order
            order = trader.place_bracket_order(
                symbol=trade.symbol,
                quantity=trade.quantity,
                side=trade.side,
                take_profit_price=trade.take_profit,
                stop_loss_price=trade.stop_loss
            )
            
            if order:
                trade.executed = True
                self.save_queue()
                
                trading_logger.info(
                    f"✅ Queued trade executed: {trade.side.upper()} {trade.quantity} "
                    f"{trade.symbol} (Queued: {trade.queued_at.strftime('%H:%M')})"
                )
                return True
            
        except Exception as e:
            trading_logger.error(f"Failed to execute queued trade {trade.symbol}: {e}")
        
        return False
    
    def execute_all_pending(self, trader) -> int:
        """
        Execute all pending trades.
        
        Args:
            trader: AlpacaTrader instance
            
        Returns:
            Number of trades successfully executed
        """
        if not self.is_market_open():
            trading_logger.info("Market closed - queued trades will execute at next open")
            return 0
        
        pending = self.get_pending_trades()
        if not pending:
            return 0
        
        trading_logger.info(f"🚀 Executing {len(pending)} queued trades at market open")
        
        executed_count = 0
        for trade in pending:
            if self.execute_queued_trade(trade, trader):
                executed_count += 1
        
        return executed_count
    
    def clear_executed(self):
        """Remove executed trades from queue."""
        self.queued_trades = [t for t in self.queued_trades if not t.executed]
        self.save_queue()
    
    def save_queue(self):
        """Persist queue to file."""
        try:
            with open(self.queue_file, 'w') as f:
                data = [t.to_dict() for t in self.queued_trades]
                json.dump(data, f, indent=2)
        except Exception as e:
            system_logger.error(f"Error saving trade queue: {e}")
    
    def load_queue(self):
        """Load queue from file."""
        try:
            with open(self.queue_file, 'r') as f:
                data = json.load(f)
                self.queued_trades = [QueuedTrade.from_dict(t) for t in data]
                trading_logger.info(f"Loaded {len(self.queued_trades)} queued trades")
        except FileNotFoundError:
            self.queued_trades = []
        except Exception as e:
            system_logger.error(f"Error loading trade queue: {e}")
            self.queued_trades = []
    
    def get_summary(self) -> Dict[str, Any]:
        """Get queue summary."""
        pending = self.get_pending_trades()
        return {
            'total_queued': len(self.queued_trades),
            'pending': len(pending),
            'executed': len(self.queued_trades) - len(pending),
            'market_open': self.is_market_open()
        }
