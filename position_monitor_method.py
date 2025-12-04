"""
Position Monitoring Method

Add this to StrategyEngine to monitor and update trailing stops.
"""

def monitor_positions(self):
    """
    Monitor open positions and update trailing stops.
    
    This method should be called periodically (e.g., every minute) to:
    - Get current prices for all tracked positions
    - Update trailing stops based on price movement
    - Execute exits when stops are hit
    """
    try:
        if not hasattr(self, 'position_tracker'):
            return
        
        tracked_symbols = self.position_tracker.get_all_positions()
        if not tracked_symbols:
            return  # No positions to monitor
        
        trading_logger.info(f"Monitoring {len(tracked_symbols)} positions for trailing stops")
        
        for symbol in tracked_symbols:
            try:
                # Get current price
                quote = self.trader.get_quote(symbol)
                if not quote:
                    continue
                
                current_price = float(quote['price'])
                
                # Update position and check for stop hit
                update_info = self.position_tracker.update_position(symbol, current_price)
                
                if update_info:
                    # Check if stop was hit
                    if update_info.get('stop_hit'):
                        trading_logger.warning(
                            f"🛑 Trailing stop HIT for {symbol} at ${current_price:.2f}"
                        )
                        
                        # Get position details
                        pos_info = self.position_tracker.get_position_info(symbol)
                        if pos_info:
                            quantity = pos_info['quantity']
                            
                            # Execute exit
                            try:
                                order = self.trader.place_order(
                                    symbol=symbol,
                                    quantity=quantity,
                                    side='sell',
                                    order_type='market'
                                )
                                
                                pnl = update_info.get('pnl', 0)
                                trading_logger.info(
                                    f"✅ Exited {symbol}: {quantity} shares @ ${current_price:.2f} "
                                    f"(P&L: ${pnl:.2f})"
                                )
                                
                                # Remove from tracker
                                self.position_tracker.remove_position(symbol)
                                
                            except Exception as e:
                                trading_logger.error(f"Failed to execute stop exit for {symbol}: {e}")
                    
                    # Stop was raised (locked in more profit)
                    elif update_info.get('new_stop'):
                        locked_profit = update_info.get('locked_profit', 0)
                        trading_logger.info(
                            f"📈 {symbol}: Stop raised to ${update_info['new_stop']:.2f} "
                            f"(Locked: ${locked_profit:.2f})"
                        )
                        
            except Exception as e:
                trading_logger.error(f"Error monitoring {symbol}: {e}")
                continue
        
    except Exception as e:
        system_logger.error(f"Error in monitor_positions: {e}")
