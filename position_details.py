"""
Position Details Panel Component

Shows detailed information about all open positions including entry, targets, stops, and P&L.
"""

import customtkinter as ctk
from typing import List, Dict, Any
from datetime import datetime


class PositionDetailsPanel(ctk.CTkFrame):
    """
    Panel displaying detailed information about open positions.
    """
    
    def __init__(self, parent):
        """
        Initialize position details panel.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        # Title
        ctk.CTkLabel(
            self,
            text="📈 Open Positions",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=5)
        
        # Scrollable frame for positions
        self.scroll_frame = ctk.CTkScrollableFrame(self, height=200)
        self.scroll_frame.pack(padx=10, pady=5, fill="both", expand=True)
        
        self.position_widgets = {}
    
    def update(self, positions: List[Dict[str, Any]]):
        """
        Update position display.
        
        Args:
            positions: List of position dictionaries
        """
        # Clear existing widgets
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.position_widgets = {}
        
        if not positions:
            ctk.CTkLabel(
                self.scroll_frame,
                text="No open positions",
                text_color="gray"
            ).pack(pady=20)
            return
        
        # Create widget for each position
        for pos in positions:
            self.create_position_widget(pos)
    
    def create_position_widget(self, pos: Dict[str, Any]):
        """Create widget for a single position."""
        symbol = pos.get('symbol', 'UNKNOWN')
        
        # Position frame
        pos_frame = ctk.CTkFrame(self.scroll_frame)
        pos_frame.pack(padx=5, pady=5, fill="x")
        
        # Header row: Symbol and P&L
        header_frame = ctk.CTkFrame(pos_frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            header_frame,
            text=f"{symbol} ({pos.get('quantity', 0)} shares)",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left")
        
        # Calculate P&L
        entry_price = pos.get('entry_price', 0)
        current_price = pos.get('current_price', entry_price)
        quantity = pos.get('quantity', 0)
        pnl = (current_price - entry_price) * quantity
        pnl_pct = ((current_price / entry_price) - 1) * 100 if entry_price > 0 else 0
        
        pnl_color = "green" if pnl >= 0 else "red"
        ctk.CTkLabel(
            header_frame,
            text=f"${pnl:+,.2f} ({pnl_pct:+.2f}%)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=pnl_color
        ).pack(side="right")
        
        # Details grid
        details_frame = ctk.CTkFrame(pos_frame, fg_color="transparent")
        details_frame.pack(fill="x", padx=10, pady=5)
        details_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Entry price
        self.create_detail_cell(details_frame, "Entry", f"${entry_price:.2f}", 0, 0)
        
        # Current price
        self.create_detail_cell(details_frame, "Current", f"${current_price:.2f}", 0, 1)
        
        # Stop loss
        stop = pos.get('stop_loss', 0)
        self.create_detail_cell(details_frame, "Stop", f"${stop:.2f}", 0, 2)
        
        # Target
        target = pos.get('target', 0)
        self.create_detail_cell(details_frame, "Target", f"${target:.2f}", 0, 3)
        
        # Additional info
        info_frame = ctk.CTkFrame(pos_frame, fg_color="transparent")
        info_frame.pack(fill="x", padx=10, pady=(0, 5))
        
        # Entry time
        entry_time = pos.get('entry_time', '')
        if isinstance(entry_time, datetime):
            entry_time = entry_time.strftime("%H:%M")
        
        ctk.CTkLabel(
            info_frame,
            text=f"Entry: {entry_time}",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        ).pack(side="left")
        
        # Trailing status
        if pos.get('trailing_active'):
            ctk.CTkLabel(
                info_frame,
                text="✓ Trailing",
                font=ctk.CTkFont(size=9),
                text_color="green"
            ).pack(side="right")
        
        # Partial profit taken
        if pos.get('partial_taken'):
            ctk.CTkLabel(
                info_frame,
                text="💰 Partial",
                font=ctk.CTkFont(size=9),
                text_color="orange"
            ).pack(side="right", padx=5)
        
        self.position_widgets[symbol] = pos_frame
    
    def create_detail_cell(self, parent, label, value, row, col):
        """Create a detail cell."""
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=row, column=col, padx=2, sticky="ew")
        
        ctk.CTkLabel(
            cell,
            text=label,
            font=ctk.CTkFont(size=9),
            text_color="gray"
        ).pack()
        
        ctk.CTkLabel(
            cell,
            text=value,
            font=ctk.CTkFont(size=11)
        ).pack()
