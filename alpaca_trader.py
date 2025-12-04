"""
Alpaca Trader Module

Enhanced Alpaca broker integration with error handling, rate limiting, and logging.
"""

import alpaca_trade_api as tradeapi
from datetime import datetime
from typing import Dict, Any, List, Optional
import time

import config
from logger import trading_logger, system_logger
from security import global_rate_limiter, ValidationError, InputValidator


class AlpacaTrader:
    """
    Enhanced Alpaca broker integration with robust error handling.
    """
    
    def __init__(self, api_key: str, api_secret: str, paper: bool = True):
        """
        Initialize Alpaca trader.
        
        Args:
            api_key: Alpaca API key
            api_secret: Alpaca API secret
            paper: Use paper trading (default: True)
        """
        base_url = config.ALPACA_PAPER_URL if paper else config.ALPACA_LIVE_URL
        
        try:
            self.api = tradeapi.REST(
                api_key,
                api_secret,
                base_url,
                api_version='v2'
            )
            self.paper = paper
            
            # Verify connection
            self.api.get_account()
            
            trading_logger.info(
                f"Connected to Alpaca ({'PAPER' if paper else 'LIVE'} trading)"
            )
            
        except Exception as e:
            system_logger.error(f"Failed to initialize Alpaca trader: {str(e)}")
            raise
    
    def _execute_with_retry(self, func, *args, **kwargs):
        """
        Execute API call with retry logic.
        
        Args:
            func: Function to execute
            *args, **kwargs: Arguments to pass to function
            
        Returns:
            Function result
            
        Raises:
            Exception: If all retries fail
        """
        for attempt in range(config.API_RETRY_ATTEMPTS):
            try:
                # Check rate limit
                global_rate_limiter.check_rate_limit()
                
                # Execute function
                result = func(*args, **kwargs)
                return result
                
            except Exception as e:
                system_logger.warning(
                    f"API call attempt {attempt + 1}/{config.API_RETRY_ATTEMPTS} failed: {str(e)}"
                )
                
                if attempt < config.API_RETRY_ATTEMPTS - 1:
                    time.sleep(config.API_RETRY_DELAY * (attempt + 1))
                else:
                    system_logger.error(f"API call failed after {config.API_RETRY_ATTEMPTS} attempts")
                    raise
    
    def get_account_info(self) -> Dict[str, Any]:
        """
        Get account information with error handling.
        
        Returns:
            Dictionary with account information
        """
        try:
            account = self._execute_with_retry(self.api.get_account)
            
            info = {
                'account_id': account.id,
                'cash_balance': float(account.cash),
                'portfolio_value': float(account.portfolio_value),
                'buying_power': float(account.buying_power),
                'equity': float(account.equity),
                'day_pl': float(account.equity) - float(account.last_equity),
                'last_equity': float(account.last_equity),
                'daytrade_count': int(account.daytrade_count),
                'pattern_day_trader': bool(account.pattern_day_trader),
                'trading_blocked': bool(account.trading_blocked),
                'account_blocked': bool(account.account_blocked)
            }
            
            system_logger.debug(f"Account info retrieved: Equity ${info['equity']:.2f}")
            return info
            
        except Exception as e:
            system_logger.error(f"Failed to get account info: {str(e)}")
            raise
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions with error handling.
        
        Returns:
            List of position dictionaries
        """
        try:
            positions = self._execute_with_retry(self.api.list_positions)
            
            result = []
            for pos in positions:
                result.append({
                    'symbol': pos.symbol,
                    'quantity': float(pos.qty),
                    'avg_entry_price': float(pos.avg_entry_price),
                    'current_price': float(pos.current_price),
                    'market_value': float(pos.market_value),
                    'unrealized_pl': float(pos.unrealized_pl),
                    'unrealized_plpc': float(pos.unrealized_plpc),
                    'side': pos.side,
                    'cost_basis': float(pos.cost_basis)
                })
            
            system_logger.debug(f"Retrieved {len(result)} positions")
            return result
            
        except Exception as e:
            system_logger.error(f"Failed to get positions: {str(e)}")
            raise
    
    def place_order(
        self,
        symbol: str,
        quantity: int,
        side: str,
        order_type: str = 'market',
        limit_price: Optional[float] = None,
        time_in_force: str = 'day'
    ) -> Dict[str, Any]:
        """
        Place an order with validation and error handling.
        
        Args:
            symbol: Stock symbol
            quantity: Order quantity
            side: 'buy' or 'sell'
            order_type: Order type ('market', 'limit', 'stop', 'stop_limit')
            limit_price: Limit price for limit orders
            time_in_force: Time in force ('day', 'gtc', 'ioc', 'fok')
            
        Returns:
            Order confirmation dictionary
            
        Raises:
            ValidationError: If inputs are invalid
        """
        try:
            # Validate inputs
            InputValidator.validate_symbol(symbol)
            InputValidator.validate_quantity(quantity)
            
            if limit_price:
                InputValidator.validate_price(limit_price)
            
            # Place order
            order = self._execute_with_retry(
                self.api.submit_order,
                symbol=symbol,
                qty=quantity,
                side=side,
                type=order_type,
                time_in_force=time_in_force,
                limit_price=limit_price
            )
            
            order_info = {
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty),
                'side': order.side,
                'type': order.type,
                'status': order.status,
                'filled_qty': float(order.filled_qty or 0),
                'limit_price': float(order.limit_price) if order.limit_price else None,
                'submitted_at': order.submitted_at,
                'time_in_force': order.time_in_force
            }
            
            trading_logger.trade(
                action=side.upper(),
                symbol=symbol,
                quantity=quantity,
                price=limit_price or 0,
                order_id=order.id,
                order_type=order_type
            )
            
            return order_info
            
        except ValidationError as e:
            system_logger.error(f"Order validation failed: {str(e)}")
            raise
        except Exception as e:
            system_logger.error(f"Failed to place order: {str(e)}")
            raise
    
    def place_bracket_order(
        self,
        symbol: str,
        quantity: int,
        side: str,
        take_profit_price: float,
        stop_loss_price: float
    ) -> Optional[Dict[str, Any]]:
        """
        Place a bracket order with take profit and stop loss.
        
        Args:
            symbol: Stock symbol
            quantity: Number of shares
            side: 'buy' or 'sell'
            take_profit_price: Take profit limit price
            stop_loss_price: Stop loss price
            
        Returns:
            Order information dictionary or None if error
        """
        # Validate inputs
        try:
            InputValidator.validate_symbol(symbol)
            InputValidator.validate_quantity(quantity)
            InputValidator.validate_price(take_profit_price)
            InputValidator.validate_price(stop_loss_price)
        except ValidationError as e:
            system_logger.error(f"Validation error for bracket order: {str(e)}")
            return None
        
        # Round prices to 2 decimal places (Alpaca requirement)
        take_profit_price = round(take_profit_price, 2)
        stop_loss_price = round(stop_loss_price, 2)
        
        for attempt in range(3):
            try:
                global_rate_limiter.check_rate_limit()
                
                order = self.api.submit_order(
                    symbol=symbol,
                    qty=quantity,
                    side=side,
                    type='market',
                    time_in_force='gtc',
                    order_class='bracket',
                    take_profit=dict(
                        limit_price=take_profit_price
                    ),
                    stop_loss=dict(
                        stop_price=stop_loss_price
                    )
                )
                
                trading_logger.info(
                    f"Bracket order placed: {side.upper()} {quantity} {symbol} "
                    f"@ TP: ${take_profit_price:.2f}, SL: ${stop_loss_price:.2f}"
                )
                
                return self._format_order(order)
                
            except Exception as e:
                system_logger.warning(f"API call attempt {attempt + 1}/3 failed: {str(e)}")
                if attempt < 2:
                    time.sleep(2 ** attempt)
                else:
                    system_logger.error("API call failed after 3 attempts")
                    system_logger.error(f"Failed to place bracket order: {str(e)}")
                    return None
    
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
    
    def get_order_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get order history.
        
        Args:
            limit: Maximum number of orders to return
            
        Returns:
            List of order dictionaries
        """
        try:
            params = {'status': 'all', 'limit': limit}
            orders = self._make_api_call('GET', '/v2/orders', params=params)
            return orders or []
        except Exception as e:
            trading_logger.error(f"Failed to get order history: {e}")
            return []
    
    def _format_order(self, order) -> Dict[str, Any]:
        """Format order response"""
        return {
            'id': order.id,
            'symbol': order.symbol,
            'qty': float(order.qty),
            'side': order.side,
            'status': order.status
        }
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            True if successful
        """
        try:
            self._execute_with_retry(self.api.cancel_order, order_id)
            trading_logger.info(f"Order cancelled: {order_id}")
            return True
        except Exception as e:
            system_logger.error(f"Failed to cancel order {order_id}: {str(e)}")
            return False
    
    def cancel_all_orders(self) -> bool:
        """
        Cancel all open orders.
        
        Returns:
            True if successful
        """
        try:
            self._execute_with_retry(self.api.cancel_all_orders)
            trading_logger.info("All orders cancelled")
            return True
        except Exception as e:
            system_logger.error(f"Failed to cancel all orders: {str(e)}")
            return False
    
    def get_orders(
        self,
        status: str = 'all',
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get order history.
        
        Args:
            status: Order status ('all', 'open', 'closed', 'filled')
            limit: Maximum number of orders to return
            
        Returns:
            List of order dictionaries
        """
        try:
            orders = self._execute_with_retry(
                self.api.list_orders,
                status=status,
                limit=limit
            )
            
            result = []
            for order in orders:
                result.append({
                    'id': order.id,
                    'symbol': order.symbol,
                    'qty': float(order.qty),
                    'side': order.side,
                    'type': order.type,
                    'status': order.status,
                    'filled_qty': float(order.filled_qty or 0),
                    'limit_price': float(order.limit_price) if order.limit_price else None,
                    'submitted_at': order.submitted_at,
                    'filled_at': order.filled_at
                })
            
            system_logger.debug(f"Retrieved {len(result)} orders")
            return result
            
        except Exception as e:
            system_logger.error(f"Failed to get orders: {str(e)}")
            raise
    
    def close_position(self, symbol: str) -> bool:
        """
        Close a position completely (handles bracket orders properly).
        
        Args:
            symbol: Symbol to close
            
        Returns:
            True if successful
        """
        try:
            # CRITICAL: First cancel all open orders for this symbol
            # This includes bracket order legs (take-profit and stop-loss)
            trading_logger.info(f"Cancelling all orders for {symbol} before closing position...")
            try:
                open_orders = self.get_orders(status='open')
                for order in open_orders:
                    if order.get('symbol') == symbol:
                        try:
                            self.cancel_order(order['id'])
                            trading_logger.info(f"Cancelled order {order['id']} for {symbol}")
                        except Exception as e:
                            system_logger.warning(f"Failed to cancel order {order['id']}: {e}")
            except Exception as e:
                system_logger.warning(f"Error getting/cancelling orders for {symbol}: {e}")
            
            # Now close the position using Alpaca's API
            trading_logger.info(f"Closing position for {symbol}...")
            response = self._execute_with_retry(
                lambda: self.api.close_position(symbol)
            )
            trading_logger.info(f"✓ Position closed: {symbol}")
            return True
            
        except Exception as e:
            error_msg = str(e)
            system_logger.error(f"Failed to close position {symbol}: {error_msg}")
            return False
    
    def close_all_positions(self) -> bool:
        """
        Close all positions.
        
        Returns:
            True if successful
        """
        try:
            self._execute_with_retry(self.api.close_all_positions)
            trading_logger.warning("All positions closed")
            return True
        except Exception as e:
            system_logger.error(f"Failed to close all positions: {str(e)}")
            return False
