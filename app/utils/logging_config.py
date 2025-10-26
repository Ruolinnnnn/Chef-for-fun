"""
Logging configuration for the Chef application.
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> None:
    """
    Configure logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
    """
    # Remove default handler
    logger.remove()
    
    # Console handler with colors and detailed format
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
        level=log_level,
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # Always create a file handler for persistent logging
    if not log_file:
        # Create default log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = Path("data/logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"app_{timestamp}.log"
    
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        level=log_level,
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Add startup log entry
    logger.info("="*60)
    logger.info("Smart Chef Assistant - Application Started")
    logger.info(f"Log Level: {log_level}")
    logger.info(f"Log File: {log_file}")
    logger.info("="*60)


def get_agent_logger(agent_name: str):
    """
    Get a logger instance for a specific agent.
    
    Args:
        agent_name: Name of the agent
        
    Returns:
        Logger instance with agent context
    """
    return logger.bind(agent=agent_name)


# Initialize logging when module is imported
setup_logging()


__all__ = ['setup_logging', 'get_agent_logger']
