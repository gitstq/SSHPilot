"""
SSHPilot - Lightweight Terminal SSH Connection Intelligent Management Engine
轻量级终端SSH连接智能管理引擎

A zero-dependency SSH connection manager with TUI interface,
batch execution, and session recording capabilities.
"""

__version__ = "1.0.0"
__author__ = "gitstq"
__description__ = "Lightweight Terminal SSH Connection Intelligent Management Engine"

from .manager import SSHConnectionManager
from .config import ConfigManager
from .executor import BatchExecutor
from .recorder import SessionRecorder

__all__ = [
    "SSHConnectionManager",
    "ConfigManager", 
    "BatchExecutor",
    "SessionRecorder",
]
