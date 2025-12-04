"""
Orders & Queue Panel

Displays queued trades and open orders.
"""

import customtkinter as ctk
from typing import List, Dict, Any
from datetime import datetime
import tkinter as tk


class OrdersQueuePanel(ctk.CTkFrame):
    """
    Panel displaying queued trades and open orders.
    """
    
    def __init__(self, parent, trader=None, strategy_engine=None):
        """
        Initialize orders & queue panel.
        
        Args:
            parent: Parent widget
            trader: AlpacaTrader instance
            strategy_engine: StrategyEngine instance with trade_queue
        """
        super().__init__(parent)
        
        self.trader = trader
        self.strategy_engine = strategy_engine
        
        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            title_frame,
            text="📋 Orders & Queue",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(side="left")
        
        # Refresh button
        ctk.CTkButton(
            title_frame,
            text="🔄 Refresh",
            width=100,
            command=self.refresh
        ).pack(side="right")
        
        # Create notebook for tabs
        self.notebook = ctk.CTkTabview(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Add tabs
        self.notebook.add("Queued Trades")
        self.notebook.add("Open Orders")
        self.notebook.add("Recent Orders")
        
        # Setup queued trades tab
        self.setup_queued_trades_tab()
        
        # Setup open orders tab
        self.setup_open_orders_tab()
        
        # Setup recent orders tab
        self.setup_recent_orders_tab()
    
    def setup_queued_trades_tab(self):
        """Setup queued trades display."""
        tab = self.notebook.tab("Queued Trades")
        
        # Info label
        info_frame = ctk.CTkFrame(tab, fg_color="transparent")
        info_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            info_frame,
            text="⏰ Trades queued for execution at market open",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).pack(side="left")
        
        self.queue_count_label = ctk.CTkLabel(
            info_frame,
            text="0 queued",
            font=ctk.CTkFont(size=11, weight="bold")
        )
        self.queue_count_label.pack(side="right")
        
        # Scrollable frame for queued trades
        self.queued_scroll = ctk.CTkScrollableFrame(tab, height=300)
        self.queued_scroll.pack(fill="both", expand=True, padx=5, pady=5)
    
    def setup_open_orders_tab(self):
        """Setup open orders display."""
        tab = self.notebook.tab("Open Orders")
        
        # Info label
        info_frame = ctk.CTkFrame(tab, fg_color="transparent")
        info_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            info_frame,
            text="📊 Active orders in the market",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).pack(side="left")
        
        self.orders_count_label = ctk.CTkLabel(
            info_frame,
            text="0 orders",
            font=ctk.CTkFont(size=11, weight="bold")
        )
        self.orders_count_label.pack(side="right")
        
        # Scrollable frame for open orders
        self.orders_scroll = ctk.CTkScrollableFrame(tab, height=300)
        self.orders_scroll.pack(fill="both", expand=True, padx=5, pady=5)
    
    def setup_recent_orders_tab(self):
        """Setup recent orders display."""
        tab = self.notebook.tab("Recent Orders")
        
        # Info label
        ctk.CTkLabel(
            tab,
            text="📜 Recently filled orders",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).pack(anchor="w", padx=5, pady=5)
        
        # Scrollable frame for recent orders
        self.recent_scroll = ctk.CTkScrollableFrame(tab, height=300)
        self.recent_scroll.pack(fill="both", expand=True, padx=5, pady=5)
    
    def refresh(self):
        """Refresh all displays."""
        self.update_queued_trades()
        self.update_open_orders()
        self.update_recent_orders()
    
    def update_queued_trades(self):
        """Update queued trades display."""
        # Clear existing
        for widget in self.queued_scroll.winfo_children():
            widget.destroy()
        
        if not self.strategy_engine or not hasattr(self.strategy_engine, 'trade_queue'):
            ctk.CTkLabel(
                self.queued_scroll,
                text="Trade queue not available",
                text_color="gray"
            ).pack(pady=20)
            self.queue_count_label.configure(text="0 queued")
            return
        
        # Get queued trades
        pending_trades = self.strategy_engine.trade_queue.get_pending_trades()
        
        self.queue_count_label.configure(text=f"{len(pending_trades)} queued")
        
        if not pending_trades:
            ctk.CTkLabel(
                self.queued_scroll,
                text="No trades queued",
                text_color="gray"
            ).pack(pady=20)
            return
        
        # Display each queued trade
        for trade in pending_trades:
            self.create_queued_trade_widget(trade)
    
    def create_queued_trade_widget(self, trade):
        """Create widget for a queued trade."""
        frame = ctk.CTkFrame(self.queued_scroll)
        frame.pack(fill="x", padx=5, pady=5)
        
        # Header
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        
        side_color = "green" if trade.side.lower() == 'buy' else "red"
        ctk.CTkLabel(
            header,
            text=f"{trade.side.upper()} {trade.symbol}",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=side_color
        ).pack(side="left")
        
        ctk.CTkLabel(
            header,
            text=f"{trade.quantity} shares",
            font=ctk.CTkFont(size=11)
        ).pack(side="right")
        
        # Details
        details = ctk.CTkFrame(frame, fg_color="transparent")
        details.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            details,
            text=f"Price: ${trade.price:.2f} | SL: ${trade.stop_loss:.2f} | TP: ${trade.take_profit:.2f}",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        ).pack(side="left")
        
        # Queued time
        queued_at = trade.queued_at.strftime("%H:%M:%S")
        ctk.CTkLabel(
            details,
            text=f"Queued: {queued_at}",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        ).pack(side="right")
        
        # Reason
        if trade.reason:
            ctk.CTkLabel(
                frame,
                text=f"⏰ {trade.reason}",
                font=ctk.CTkFont(size=9),
                text_color="orange"
            ).pack(anchor="w", padx=10, pady=(0, 5))
    
    def update_open_orders(self):
        """Update open orders display."""
        # Clear existing
        for widget in self.orders_scroll.winfo_children():
            widget.destroy()
        
        if not self.trader:
            ctk.CTkLabel(
                self.orders_scroll,
                text="Not connected to broker",
                text_color="gray"
            ).pack(pady=20)
            self.orders_count_label.configure(text="0 orders")
            return
        
        try:
            # Get open orders
            orders = self.trader.get_orders(status='open')
            
            self.orders_count_label.configure(text=f"{len(orders)} orders")
            
            if not orders:
                ctk.CTkLabel(
                    self.orders_scroll,
                    text="No open orders",
                    text_color="gray"
                ).pack(pady=20)
                return
            
            # Display each order
            for order in orders:
                self.create_order_widget(order)
                
        except Exception as e:
            ctk.CTkLabel(
                self.orders_scroll,
                text=f"Error loading orders: {e}",
                text_color="red"
            ).pack(pady=20)
    
    def create_order_widget(self, order):
        """Create widget for an open order."""
        frame = ctk.CTkFrame(self.orders_scroll)
        frame.pack(fill="x", padx=5, pady=5)
        
        # Header
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        
        side_color = "green" if order['side'].lower() == 'buy' else "red"
        ctk.CTkLabel(
            header,
            text=f"{order['side'].upper()} {order['symbol']}",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=side_color
        ).pack(side="left")
        
        ctk.CTkLabel(
            header,
            text=f"{order['qty']} shares",
            font=ctk.CTkFont(size=11)
        ).pack(side="right")
        
        # Details
        details = ctk.CTkFrame(frame, fg_color="transparent")
        details.pack(fill="x", padx=10, pady=5)
        
        order_type = order.get('type', 'market').upper()
        price_text = ""
        if order.get('limit_price'):
            price_text = f"Limit: ${order['limit_price']:.2f}"
        
        ctk.CTkLabel(
            details,
            text=f"Type: {order_type} {price_text}".strip(),
            font=ctk.CTkFont(size=10),
            text_color="gray"
        ).pack(side="left")
        
        # Status
        status = order.get('status', 'unknown')
        ctk.CTkLabel(
            details,
            text=f"Status: {status}",
            font=ctk.CTkFont(size=9),
            text_color="orange" if status == 'pending_new' else "red"
        ).pack(side="right")
        
        # Cancel button
        if order.get('id'):
            ctk.CTkButton(
                frame,
                text="❌ Cancel",
                width=80,
                height=24,
                command=lambda: self.cancel_order(order['id'])
            ).pack(anchor="e", padx=10, pady=5)
    
    def update_recent_orders(self):
        """Update recent orders display."""
        # Clear existing
        for widget in self.recent_scroll.winfo_children():
            widget.destroy()
        
        if not self.trader:
            ctk.CTkLabel(
                self.recent_scroll,
                text="Not connected to broker",
                text_color="gray"
            ).pack(pady=20)
            return
        
        try:
            # Get recent filled orders
            orders = self.trader.get_orders(status='closed', limit=20)
            filled = [o for o in orders if o.get('status') == 'filled']
            
            if not filled:
                ctk.CTkLabel(
                    self.recent_scroll,
                    text="No recent orders",
                    text_color="gray"
                ).pack(pady=20)
                return
            
            # Display each order
            for order in filled[:10]:  # Show last 10
                self.create_recent_order_widget(order)
                
        except Exception as e:
            ctk.CTkLabel(
                self.recent_scroll,
                text=f"Error loading recent orders: {e}",
                text_color="red"
            ).pack(pady=20)
    
    def create_recent_order_widget(self, order):
        """Create widget for a recent order."""
        frame = ctk.CTkFrame(self.recent_scroll, fg_color=("gray90", "gray20"))
        frame.pack(fill="x", padx=5, pady=3)
        
        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="x", padx=10, pady=5)
        
        side_color = "green" if order['side'].lower() == 'buy' else "red"
        
        # Order info
        info_text = f"{order['side'].upper()} {order['qty']} {order['symbol']}"
        if order.get('filled_avg_price'):
            info_text += f" @ ${float(order['filled_avg_price']):.2f}"
        
        ctk.CTkLabel(
            content,
            text=info_text,
            font=ctk.CTkFont(size=10),
            text_color=side_color
        ).pack(side="left")
        
        # Filled time
        if order.get('filled_at'):
            filled_at = order['filled_at']
            if isinstance(filled_at, str):
                try:
                    filled_dt = datetime.fromisoformat(filled_at.replace('Z', '+00:00'))
                    time_str = filled_dt.strftime("%H:%M")
                except:
                    time_str = "Recently"
            else:
                time_str = "Recently"
            
            ctk.CTkLabel(
                content,
                text=time_str,
                font=ctk.CTkFont(size=9),
                text_color="gray"
            ).pack(side="right")
    
    def cancel_order(self, order_id):
        """Cancel an order."""
        if not self.trader:
            return
        
        try:
            success = self.trader.cancel_order(order_id)
            if success:
                self.refresh()
        except Exception as e:
            print(f"Error cancelling order: {e}")
