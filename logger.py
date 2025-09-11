"""
Logger module for tracking all file organization actions.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


class FileOrganizerLogger:
    """Custom logger for file organization operations."""
    
    def __init__(self, log_dir: str = "logs", log_file: str = "actions.log"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.log_file = self.log_dir / log_file
        
        # Configure logger
        self.logger = logging.getLogger("FileOrganizer")
        self.logger.setLevel(logging.INFO)
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # File handler with detailed format
        file_handler = logging.FileHandler(self.log_file)
        file_formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        
        # Console handler with simpler format
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter('%(levelname)s: %(message)s')
        console_handler.setFormatter(console_formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def logAction(self, action: str, source: str, destination: Optional[str] = None, 
                  reason: Optional[str] = None, error: Optional[str] = None) -> None:
        """Log a file operation action."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "source": source,
            "destination": destination,
            "reason": reason,
            "error": error
        }
        
        # Remove None values
        log_entry = {k: v for k, v in log_entry.items() if v is not None}
        
        # Format log message
        message = " | ".join([f"{k}={v}" for k, v in log_entry.items()])
        
        if error:
            self.logger.error(message)
        else:
            self.logger.info(message)
    
    def info(self, message: str) -> None:
        """Log an info message."""
        self.logger.info(message)
    
    def warning(self, message: str) -> None:
        """Log a warning message."""
        self.logger.warning(message)
    
    def error(self, message: str) -> None:
        """Log an error message."""
        self.logger.error(message)
    
    def debug(self, message: str) -> None:
        """Log a debug message."""
        self.logger.debug(message)


# Create a global logger instance
logger = FileOrganizerLogger()
