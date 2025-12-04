"""
Live Performance Stats Component

Real-time performance statistics display for the dashboard.
"""

import customtkinter as ctk
from typing import Dict, Any


class LivePerformanceStats(ctk.CTkFrame):
    """
    Live performance statistics panel showing real-time trading metrics.
    """
    
    def __init__(self, parent):
        """
        Initialize live stats panel.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        # Title
        ctk.CTkLabel(
            self,
            text="📊 Live Performance",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=5)
        
        # Stats grid
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.pack(padx=10, pady=5, fill="both", expand=True)
        
        stats_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        # Today's P&L
        self.create_stat_box(stats_frame, "Today's P&L", "$0.00", 0, 0)
        self.today_pnl_value = self.value_labels[-1]
        
        # Win Rate
        self.create_stat_box(stats_frame, "Win Rate", "0%", 0, 1)
        self.win_rate_value = self.value_labels[-1]
        
        # Trades Today
        self.create_stat_box(stats_frame, "Trades Today", "0", 0, 2)
        self.trades_today_value = self.value_labels[-1]
        
        # Avg Profit
        self.create_stat_box(stats_frame, "Avg Profit/Trade", "$0.00", 1, 0)
        self.avg_profit_value = self.value_labels[-1]
        
        # Profit Factor
        self.create_stat_box(stats_frame, "Profit Factor", "0.00", 1, 1)
        self.profit_factor_value = self.value_labels[-1]
        
        # Best Trade
        self.create_stat_box(stats_frame, "Best Trade", "$0.00", 1, 2)
        self.best_trade_value = self.value_labels[-1]
        
        self.value_labels = []
    
    def create_stat_box(self, parent, label, value, row, col):
        """Create a stat box."""
        box = ctk.CTkFrame(parent)
        box.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
        
        ctk.CTkLabel(
            box,
            text=label,
            font=ctk.CTkFont(size=10),
            text_color="gray"
        ).pack(pady=(5, 0))
        
        value_label = ctk.CTkLabel(
            box,
            text=value,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        value_label.pack(pady=(0, 5))
        
        if not hasattr(self, 'value_labels'):
            self.value_labels = []
        self.value_labels.append(value_label)
    
    def update(self, stats: Dict[str, Any]):
        """
        Update stats display.
        
        Args:
            stats: Dictionary of statistics
        """
        try:
            # Today's P&L
            today_pnl = stats.get('today_pnl', 0)
            color = "green" if today_pnl >= 0 else "red"
            self.today_pnl_value.configure(
                text=f"${today_pnl:,.2f}",
                text_color=color
            )
            
            # Win Rate
            win_rate = stats.get('win_rate', 0)
            color = "green" if win_rate >= 50 else ("orange" if win_rate >= 40 else "red")
            self.win_rate_value.configure(
                text=f"{win_rate:.1f}%",
                text_color=color
            )
            
            # Trades Today
            trades = stats.get('trades_today', 0)
            self.trades_today_value.configure(text=str(trades))
            
            # Avg Profit
            avg_profit = stats.get('avg_profit', 0)
            color = "green" if avg_profit >= 0 else "red"
            self.avg_profit_value.configure(
                text=f"${avg_profit:,.2f}",
                text_color=color
            )
            
            # Profit Factor
            pf = stats.get('profit_factor', 0)
            color = "green" if pf >= 2.0 else ("orange" if pf >= 1.5 else "red")
            self.profit_factor_value.configure(
                text=f"{pf:.2f}",
                text_color=color
            )
            
            # Best Trade
            best = stats.get('best_trade', 0)
            self.best_trade_value.configure(
                text=f"${best:,.2f}",
                text_color="green" if best > 0 else "white"
            )
            
        except Exception as e:
            print(f"Error updating live stats: {e}")
