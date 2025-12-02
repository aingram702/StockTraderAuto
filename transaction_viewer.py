"""
Transaction Viewer Module

Provides comprehensive transaction history viewing and analysis.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import csv

from logger import system_logger
from database import DatabaseManager


class TransactionViewer(ctk.CTkToplevel):
    """
    Window for viewing and analyzing transaction history.
    """
    
    def __init__(self, parent, database: DatabaseManager):
        """
        Initialize transaction viewer.
        
        Args:
            parent: Parent window
            database: Database manager instance
        """
        super().__init__(parent)
        
        self.database = database
        
        # Window setup
        self.title("Transaction History")
        self.geometry("1200x700")
        
        # Create UI
        self.create_widgets()
        
        # Load initial data
        self.refresh_transactions()
        
        system_logger.info("Transaction viewer opened")
    
    def create_widgets(self):
        """Create all UI widgets"""
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Top toolbar
        toolbar_frame = ctk.CTkFrame(self)
        toolbar_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        # Filter controls
        ctk.CTkLabel(toolbar_frame, text="Symbol:").pack(side="left", padx=5)
        self.symbol_entry = ctk.CTkEntry(toolbar_frame, width=100, placeholder_text="All")
        self.symbol_entry.pack(side="left", padx=5)
        
        ctk.CTkLabel(toolbar_frame, text="Days:").pack(side="left", padx=5)
        self.days_var = ctk.StringVar(value="30")
        days_dropdown = ctk.CTkOptionMenu(
            toolbar_frame,
            values=["7", "30", "90", "365", "All"],
            variable=self.days_var,
            width=80
        )
        days_dropdown.pack(side="left", padx=5)
        
        # Action buttons
        ctk.CTkButton(
            toolbar_frame,
            text="🔄 Refresh",
            command=self.refresh_transactions,
            width=100
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            toolbar_frame,
            text="📊 Export CSV",
            command=self.export_to_csv,
            width=120
        ).pack(side="left", padx=5)
        
        # Statistics summary
        stats_frame = ctk.CTkFrame(self)
        stats_frame.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        self.total_trades_label = ctk.CTkLabel(stats_frame, text="Total Trades: 0")
        self.total_trades_label.pack(pady=2)
        
        self.win_rate_label = ctk.CTkLabel(stats_frame, text="Win Rate: 0%")
        self.win_rate_label.pack(pady=2)
        
        self.total_pnl_label = ctk.CTkLabel(stats_frame, text="Total P&L: $0.00")
        self.total_pnl_label.pack(pady=2)
        
        # Transactions table
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=1, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Create treeview with scrollbar
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side="right", fill="y")
        
        columns = ("Date", "Time", "Symbol", "Action", "Quantity", "Price", "Total", "P&L", "Status")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            yscrollcommand=scrollbar.set,
            selectmode="browse"
        )
        scrollbar.config(command=self.tree.yview)
        
        # Configure columns
        column_widths = {
            "Date": 100,
            "Time": 80,
            "Symbol": 80,
            "Action": 60,
            "Quantity": 80,
            "Price": 100,
            "Total": 100,
            "P&L": 100,
            "Status": 100
        }
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=column_widths.get(col, 100), anchor="center")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Configure tag colors
        self.tree.tag_configure('profit', foreground='green')
        self.tree.tag_configure('loss', foreground='red')
        self.tree.tag_configure('neutral', foreground='gray')
    
    def refresh_transactions(self):
        """Refresh transaction display from database"""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Get filter values
            symbol_filter = self.symbol_entry.get().strip().upper() or None
            days_str = self.days_var.get()
            
            # Calculate date range
            if days_str == "All":
                limit = 10000
            else:
                limit = int(days_str) * 50  # Approximate trades per day
            
            # Get trades from database
            trades = self.database.get_trades(symbol=symbol_filter, limit=limit)
            
            # Display trades
            total_pnl = 0
            wins = 0
            losses = 0
            
            for trade in trades:
                trade_id = trade.get('id')
                timestamp = trade.get('timestamp', '')
                symbol = trade.get('symbol', '')
                action = trade.get('action', '')
                quantity = trade.get('quantity', 0)
                price = trade.get('price', 0)
                status = trade.get('status', '')
                pnl = trade.get('pnl', 0)
                
                # Parse timestamp
                try:
                    dt = datetime.fromisoformat(timestamp)
                    date_str = dt.strftime("%Y-%m-%d")
                    time_str = dt.strftime("%H:%M:%S")
                except:
                    date_str = timestamp[:10] if len(timestamp) >= 10 else "N/A"
                    time_str = timestamp[11:19] if len(timestamp) >= 19 else "N/A"
                
                # Calculate total
                total = quantity * price
                
                # Format values
                values = (
                    date_str,
                    time_str,
                    symbol,
                    action,
                    f"{quantity:.0f}",
                    f"${price:.2f}",
                    f"${total:,.2f}",
                    f"${pnl:,.2f}" if pnl else "-",
                    status
                )
                
                # Determine tag color
                if pnl > 0:
                    tag = 'profit'
                    wins += 1
                    total_pnl += pnl
                elif pnl < 0:
                    tag = 'loss'
                    losses += 1
                    total_pnl += pnl
                else:
                    tag = 'neutral'
                
                self.tree.insert("", "end", values=values, tags=(tag,))
            
            # Update statistics
            total_trades = len(trades)
            self.total_trades_label.configure(text=f"Total Trades: {total_trades}")
            
            if wins + losses > 0:
                win_rate = (wins / (wins + losses)) * 100
                self.win_rate_label.configure(text=f"Win Rate: {win_rate:.1f}%")
            else:
                self.win_rate_label.configure(text="Win Rate: N/A")
            
            pnl_color = "green" if total_pnl >= 0 else "red"
            self.total_pnl_label.configure(
                text=f"Total P&L: ${total_pnl:,.2f}",
                text_color=pnl_color
            )
            
            system_logger.info(f"Loaded {total_trades} transactions")
            
        except Exception as e:
            system_logger.error(f"Error refreshing transactions: {str(e)}")
            messagebox.showerror("Error", f"Failed to load transactions: {str(e)}")
    
    def sort_by_column(self, column):
        """Sort table by column"""
        # Get all items
        items = [(self.tree.set(item, column), item) for item in self.tree.get_children('')]
        
        # Sort items
        items.sort()
        
        # Rearrange items
        for index, (val, item) in enumerate(items):
            self.tree.move(item, '', index)
    
    def export_to_csv(self):
        """Export transactions to CSV file"""
        try:
            # Ask for file location
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if not filename:
                return
            
            # Get all items from tree
            with open(filename, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write header
                writer.writerow([
                    "Date", "Time", "Symbol", "Action",
                    "Quantity", "Price", "Total", "P&L", "Status"
                ])
                
                # Write data
                for item in self.tree.get_children():
                    values = self.tree.item(item)['values']
                    writer.writerow(values)
            
            messagebox.showinfo("Success", f"Exported to {filename}")
            system_logger.info(f"Transactions exported to {filename}")
            
        except Exception as e:
            system_logger.error(f"Export error: {str(e)}")
            messagebox.showerror("Error", f"Failed to export: {str(e)}")


def open_transaction_viewer(parent, database: DatabaseManager):
    """
    Open transaction viewer window.
    
    Args:
        parent: Parent window
        database: Database manager instance
    """
    viewer = TransactionViewer(parent, database)
    viewer.focus()
