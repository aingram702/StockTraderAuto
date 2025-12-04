"""
Method to execute queued trades at market open.

Add this to StrategyEngine class.
"""

def execute_queued_trades(self):
    """
    Execute all queued trades (to be called at market open).
    
    Returns:
        Number of trades executed
    """
    try:
        if not hasattr(self, 'trade_queue'):
            return 0
        
        executed_count = self.trade_queue.execute_all_pending(self.trader)
        
        if executed_count > 0:
            trading_logger.info(
                f"🚀 Executed {executed_count} queued trades at market open"
            )
            
            # Clear executed trades from queue
            self.trade_queue.clear_executed()
        
        return executed_count
        
    except Exception as e:
        system_logger.error(f"Error executing queued trades: {e}")
        return 0
