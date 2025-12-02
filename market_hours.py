"""
Market Hours Module

Utilities for detecting market hours and trading sessions.
"""

from datetime import datetime, time
from typing import Tuple, Optional
import pytz

import config
from logger import system_logger


class MarketHours:
    """
    Manages market hours detection and trading session information.
    """
    
    def __init__(self):
        """Initialize market hours manager."""
        try:
            self.timezone = pytz.timezone(config.MARKET_TIMEZONE)
        except:
            system_logger.warning(f"Timezone {config.MARKET_TIMEZONE} not found, using UTC")
            self.timezone = pytz.UTC
        
        # Parse market hours
        self.market_open = self._parse_time(config.MARKET_HOURS_START)
        self.market_close = self._parse_time(config.MARKET_HOURS_END)
        self.premarket_start = self._parse_time(config.PREMARKET_START)
        self.afterhours_end = self._parse_time(config.AFTERHOURS_END)
    
    def _parse_time(self, time_str: str) -> time:
        """
        Parse time string to time object.
        
        Args:
            time_str: Time in HH:MM format
            
        Returns:
            time object
        """
        try:
            hour, minute = map(int, time_str.split(':'))
            return time(hour, minute)
        except:
            system_logger.error(f"Invalid time format: {time_str}")
            return time(9, 30)  # Default to 9:30 AM
    
    def get_current_time(self) -> datetime:
        """
        Get current time in market timezone.
        
        Returns:
            Current datetime in market timezone
        """
        return datetime.now(self.timezone)
    
    def is_market_day(self, dt: Optional[datetime] = None) -> bool:
        """
        Check if given date is a market trading day.
        
        Args:
            dt: DateTime to check (default: now)
            
        Returns:
            True if it's a trading day
        """
        if dt is None:
            dt = self.get_current_time()
        
        # Check if it's a weekday (Monday-Friday)
        return dt.weekday() in config.MARKET_DAYS
    
    def is_market_open(self, dt: Optional[datetime] = None) -> bool:
        """
        Check if market is currently open.
        
        Args:
            dt: DateTime to check (default: now)
            
        Returns:
            True if market is open
        """
        if dt is None:
            dt = self.get_current_time()
        
        # Check if it's a trading day
        if not self.is_market_day(dt):
            return False
        
        # Check if current time is within market hours
        current_time = dt.time()
        return self.market_open <= current_time <= self.market_close
    
    def is_premarket(self, dt: Optional[datetime] = None) -> bool:
        """
        Check if we're in pre-market hours.
        
        Args:
            dt: DateTime to check (default: now)
            
        Returns:
            True if in pre-market
        """
        if dt is None:
            dt = self.get_current_time()
        
        if not self.is_market_day(dt):
            return False
        
        current_time = dt.time()
        return self.premarket_start <= current_time < self.market_open
    
    def is_afterhours(self, dt: Optional[datetime] = None) -> bool:
        """
        Check if we're in after-hours trading.
        
        Args:
            dt: DateTime to check (default: now)
            
        Returns:
            True if in after-hours
        """
        if dt is None:
            dt = self.get_current_time()
        
        if not self.is_market_day(dt):
            return False
        
        current_time = dt.time()
        return self.market_close < current_time <= self.afterhours_end
    
    def get_market_status(self) -> str:
        """
        Get current market status as string.
        
        Returns:
            Market status: "OPEN", "CLOSED", "PRE-MARKET", or "AFTER-HOURS"
        """
        if self.is_market_open():
            return "OPEN"
        elif self.is_premarket():
            return "PRE-MARKET"
        elif self.is_afterhours():
            return "AFTER-HOURS"
        else:
            return "CLOSED"
    
    def time_until_open(self) -> Optional[int]:
        """
        Get seconds until market opens.
        
        Returns:
            Seconds until market opens, or None if market is open
        """
        if self.is_market_open():
            return None
        
        now = self.get_current_time()
        
        # Find next market open
        target_date = now.date()
        
        # If we're past market close today, target tomorrow
        if now.time() > self.market_close:
            from datetime import timedelta
            target_date += timedelta(days=1)
        
        # Skip weekends
        while target_date.weekday() not in config.MARKET_DAYS:
            from datetime import timedelta
            target_date += timedelta(days=1)
        
        # Create target datetime
        target_dt = datetime.combine(target_date, self.market_open)
        target_dt = self.timezone.localize(target_dt)
        
        # Calculate difference
        diff = (target_dt - now).total_seconds()
        return int(diff)
    
    def time_until_close(self) -> Optional[int]:
        """
        Get seconds until market closes.
        
        Returns:
            Seconds until market closes, or None if market is closed
        """
        if not self.is_market_open():
            return None
        
        now = self.get_current_time()
        
        # Create target datetime for today's close
        target_dt = datetime.combine(now.date(), self.market_close)
        target_dt = self.timezone.localize(target_dt)
        
        # Calculate difference
        diff = (target_dt - now).total_seconds()
        return int(diff)
    
    def get_next_market_event(self) -> Tuple[str, int]:
        """
        Get next market event and time until it.
        
        Returns:
            Tuple of (event_name, seconds_until)
        """
        if self.is_market_open():
            seconds = self.time_until_close()
            return ("MARKET_CLOSE", seconds)
        else:
            seconds = self.time_until_open()
            return ("MARKET_OPEN", seconds)
    
    def format_time_remaining(self, seconds: int) -> str:
        """
        Format seconds into human-readable time.
        
        Args:
            seconds: Number of seconds
            
        Returns:
            Formatted string like "2h 15m" or "45m"
        """
        if seconds < 60:
            return f"{seconds}s"
        
        minutes = seconds // 60
        if minutes < 60:
            return f"{minutes}m"
        
        hours = minutes // 60
        remaining_minutes = minutes % 60
        
        if remaining_minutes > 0:
            return f"{hours}h {remaining_minutes}m"
        return f"{hours}h"


# Global market hours instance
market_hours = MarketHours()
