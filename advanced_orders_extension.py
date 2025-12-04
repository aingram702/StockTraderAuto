"""
Advanced Order Types Extension for AlpacaTrader

Add this to alpaca_trader.py to support professional order types.
"""

def place_limit_order(
    self,
    symbol: str,
    quantity: int,
    side: str,
    limit_price: float,
    time_in_force: str = 'day'
) -> Optional[Dict[str, Any]]:
    """
    Place a limit order.
    
    Args:
        symbol: Stock symbol
        quantity: Number of shares
        side: 'buy' or 'sell'
        limit_price: Limit price for the order
        time_in_force: 'day', 'gtc', 'ioc', 'fok'
        
    Returns:
        Order details if successful
    """
    try:
        order_data = {
            'symbol': symbol,
            'qty': quantity,
            'side': side,
            'type': 'limit',
            'limit_price': limit_price,
            'time_in_force': time_in_force
        }
        
        response = self._make_api_call(
            'POST',
            '/v2/orders',
            data=order_data
        )
        
        trading_logger.info(
            f"Limit order placed: {side.upper()} {quantity} {symbol} @ ${limit_price:.2f}"
        )
        
        return response
        
    except Exception as e:
        trading_logger.error(f"Failed to place limit order: {e}")
        return None


def place_stop_limit_order(
    self,
    symbol: str,
    quantity: int,
    side: str,
    stop_price: float,
    limit_price: float,
    time_in_force: str = 'day'
) -> Optional[Dict[str, Any]]:
    """
    Place a stop-limit order.
    
    Args:
        symbol: Stock symbol
        quantity: Number of shares
        side: 'buy' or 'sell'
        stop_price: Stop trigger price
        limit_price: Limit price once stop is triggered
        time_in_force: 'day', 'gtc', 'ioc', 'fok'
        
    Returns:
        Order details if successful
    """
    try:
        order_data = {
            'symbol': symbol,
            'qty': quantity,
            'side': side,
            'type': 'stop_limit',
            'stop_price': stop_price,
            'limit_price': limit_price,
            'time_in_force': time_in_force
        }
        
        response = self._make_api_call(
            'POST',
            '/v2/orders',
            data=order_data
        )
        
        trading_logger.info(
            f"Stop-limit order: {side.upper()} {quantity} {symbol} "
            f"stop=${stop_price:.2f} limit=${limit_price:.2f}"
        )
        
        return response
        
    except Exception as e:
        trading_logger.error(f"Failed to place stop-limit order: {e}")
        return None


def place_trailing_stop_order(
    self,
    symbol: str,
    quantity: int,
    side: str,
    trail_percent: float,
    time_in_force: str = 'day'
) -> Optional[Dict[str, Any]]:
    """
    Place a trailing stop order.
    
    Args:
        symbol: Stock symbol
        quantity: Number of shares
        side: 'buy' or 'sell'
        trail_percent: Trailing stop percentage
        time_in_force: 'day', 'gtc'
        
    Returns:
        Order details if successful
    """
    try:
        order_data = {
            'symbol': symbol,
            'qty': quantity,
            'side': side,
            'type': 'trailing_stop',
            'trail_percent': trail_percent,
            'time_in_force': time_in_force
        }
        
        response = self._make_api_call(
            'POST',
            '/v2/orders',
            data=order_data
        )
        
        trading_logger.info(
            f"Trailing stop order: {side.upper()} {quantity} {symbol} "
            f"trail={trail_percent}%"
        )
        
        return response
        
    except Exception as e:
        trading_logger.error(f"Failed to place trailing stop order: {e}")
        return None


def cancel_order(self, order_id: str) -> bool:
    """
    Cancel an open order.
    
    Args:
        order_id: Order ID to cancel
        
    Returns:
        True if successful
    """
    try:
        self._make_api_call('DELETE', f'/v2/orders/{order_id}')
        trading_logger.info(f"Order {order_id} cancelled")
        return True
        
    except Exception as e:
        trading_logger.error(f"Failed to cancel order {order_id}: {e}")
        return False


def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get all open orders.
    
    Args:
        symbol: Optional symbol to filter by
        
    Returns:
        List of open orders
    """
    try:
        params = {'status': 'open'}
        if symbol:
            params['symbols'] = symbol
        
        orders = self._make_api_call('GET', '/v2/orders', params=params)
        return orders or []
        
    except Exception as e:
        trading_logger.error(f"Failed to get open orders: {e}")
        return []
