"""
Trade Export Module

Export trades to CSV, Excel, and generate reports.
"""

import csv
import json
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd

from logger import system_logger


class TradeExporter:
    """
    Export trade data to various formats.
    """
    
    def export_to_csv(self, trades: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export trades to CSV file.
        
        Args:
            trades: List of trade dictionaries
            filename: Output filename
            
        Returns:
            True if successful
        """
        try:
            if not trades:
                system_logger.warning("No trades to export")
                return False
            
            # Define CSV columns
            columns = [
                'symbol', 'entry_time', 'exit_time', 'entry_price', 'exit_price',
                'quantity', 'pnl', 'pnl_pct', 'hold_duration', 'trade_type'
            ]
            
            with open(filename, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=columns)
                writer.writeheader()
                
                for trade in trades:
                    writer.writerow(trade)
            
            system_logger.info(f"Exported {len(trades)} trades to {filename}")
            return True
            
        except Exception as e:
            system_logger.error(f"Failed to export CSV: {e}")
            return False
    
    def export_to_excel(self, trades: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export trades to Excel file with formatting.
        
        Args:
            trades: List of trade dictionaries
            filename: Output filename (.xlsx)
            
        Returns:
            True if successful
        """
        try:
            if not trades:
                return False
            
            df = pd.DataFrame(trades)
            
            # Create Excel writer
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Trades', index=False)
                
                # Auto-adjust column widths
                worksheet = writer.sheets['Trades']
                for column in df:
                    column_width = max(df[column].astype(str).map(len).max(), len(column))
                    col_idx = df.columns.get_loc(column)
                    worksheet.column_dimensions[chr(65 + col_idx)].width = column_width + 2
            
            system_logger.info(f"Exported {len(trades)} trades to Excel: {filename}")
            return True
            
        except Exception as e:
            system_logger.error(f"Failed to export Excel: {e}")
            return False
    
    def export_to_json(self, trades: List[Dict[str, Any]], filename: str) -> bool:
        """
        Export trades to JSON file.
        
        Args:
            trades: List of trade dictionaries
            filename: Output filename (.json)
            
        Returns:
            True if successful
        """
        try:
            with open(filename, 'w') as f:
                json.dump(trades, f, indent=2, default=str)
            
            system_logger.info(f"Exported {len(trades)} trades to JSON: {filename}")
            return True
            
        except Exception as e:
            system_logger.error(f"Failed to export JSON: {e}")
            return False
    
    def generate_summary_report(self, stats: Dict[str, Any], filename: str) -> bool:
        """
        Generate a text summary report.
        
        Args:
            stats: Performance statistics dictionary
            filename: Output filename (.txt)
            
        Returns:
            True if successful
        """
        try:
            with open(filename, 'w') as f:
                f.write("=" * 60 + "\n")
                f.write("TRADING PERFORMANCE REPORT\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                f.write("OVERALL STATISTICS\n")
                f.write("-" * 60 + "\n")
                f.write(f"Total Trades:           {stats.get('total_trades', 0)}\n")
                f.write(f"Winning Trades:         {stats.get('win_count', 0)}\n")
                f.write(f"Losing Trades:          {stats.get('loss_count', 0)}\n")
                f.write(f"Win Rate:               {stats.get('win_rate', 0):.2f}%\n\n")
                
                f.write(f"Total P&L:              ${stats.get('total_pnl', 0):,.2f}\n")
                f.write(f"Gross Profit:           ${stats.get('gross_profit', 0):,.2f}\n")
                f.write(f"Gross Loss:             ${stats.get('gross_loss', 0):,.2f}\n")
                f.write(f"Profit Factor:          {stats.get('profit_factor', 0):.2f}\n\n")
                
                f.write(f"Average Win:            ${stats.get('avg_win', 0):,.2f}\n")
                f.write(f"Average Loss:           ${stats.get('avg_loss', 0):,.2f}\n")
                f.write(f"Average P&L:            ${stats.get('avg_pnl', 0):,.2f}\n")
                f.write(f"Avg Risk/Reward:        {stats.get('avg_rr_ratio', 0):.2f}\n\n")
                
                f.write(f"Best Trade:             ${stats.get('best_trade', 0):,.2f} ({stats.get('best_trade_symbol', 'N/A')})\n")
                f.write(f"Worst Trade:            ${stats.get('worst_trade', 0):,.2f} ({stats.get('worst_trade_symbol', 'N/A')})\n\n")
                
                f.write(f"Avg Hold Time:          {stats.get('avg_hold_hours', 0):.1f} hours\n")
                f.write(f"Max Consecutive Wins:   {stats.get('max_consecutive_wins', 0)}\n")
                f.write(f"Max Consecutive Losses: {stats.get('max_consecutive_losses', 0)}\n")
                
                f.write("\n" + "=" * 60 + "\n")
            
            system_logger.info(f"Generated summary report: {filename}")
            return True
            
        except Exception as e:
            system_logger.error(f"Failed to generate report: {e}")
            return False
