"""
Advanced logging utilities for the Prudencio project.

This module provides a structured logging system with support for:
- Multiple log destinations (file, console)
- Log rotation and archiving
- Context-based logging
- Exception tracking and reporting
- Integration with the configuration system
"""
import types
import inspect
import json
import logging
import os
import platform
import sys
import time
import traceback
import functools
from contextlib import contextmanager
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type, Union

DEBUG = logging.DEBUG
INFO = logging.INFO
WARNING = logging.WARNING
ERROR = logging.ERROR
CRITICAL = logging.CRITICAL

# --- CONSTANTS ---
LOGS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../logs"))
os.makedirs(LOGS_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOGS_DIR, "debug.log")
ERROR_LOG_FILE = os.path.join(LOGS_DIR, "errorctl.txt")
LOG_LEVELS = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
    "critical": logging.CRITICAL,
}
LOG_FORMAT = "%(asctime)s [%(levelname)s] [%(module)s] %(message)s"

# --- CONTEXT FILTER ---
class ContextFilter(logging.Filter):
    """
    Filter that adds context information to log records.
    """
    def __init__(self, app_name: str = "prudencio"):
        super().__init__()
        self.app_name = app_name
        self.hostname = platform.node()

    def filter(self, record: logging.LogRecord) -> bool:
        record.app_name = self.app_name
        record.hostname = self.hostname
        if not hasattr(record, 'module'):
            record.module = record.name.split('.')[-1]
        if not hasattr(record, 'pathname') or not record.pathname:
            frame = inspect.currentframe()
            if frame:
                while frame and (
                    frame.f_code.co_filename.endswith('logger.py') or 
                    'logging' in frame.f_code.co_filename
                ):
                    frame = frame.f_back
                if frame:
                    record.pathname = frame.f_code.co_filename
                    record.lineno = frame.f_lineno
                    record.funcName = frame.f_code.co_name
        record.timestamp = datetime.fromtimestamp(record.created).isoformat()
        record.process_name = getattr(record, 'processName', '')
        record.thread_name = getattr(record, 'threadName', '')
        return True

# --- FORMATTERS ---
class JSONFormatter(logging.Formatter):
    """
    Format log records as JSON for structured logging.
    """
    def __init__(self, include_fields: Optional[List[str]] = None):
        super().__init__()
        self.include_fields = include_fields or []

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            'timestamp': getattr(record, 'timestamp', datetime.fromtimestamp(record.created).isoformat()),
            'level': record.levelname,
            'message': record.getMessage(),
            'module': record.module,
            'app_name': getattr(record, 'app_name', 'prudencio'),
            'hostname': getattr(record, 'hostname', platform.node()),
            'source': f"{record.pathname}:{record.lineno}" if hasattr(record, 'pathname') else None,
            'function': getattr(record, 'funcName', None),
            'process': f"{record.process}:{getattr(record, 'process_name', '')}",
            'thread': f"{record.thread}:{getattr(record, 'thread_name', '')}",
            'logger_name': record.name,
        }
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        if hasattr(record, 'context') and isinstance(record.context, dict):
            log_data['context'] = record.context
        for field in self.include_fields:
            if hasattr(record, field):
                log_data[field] = getattr(record, field)
        return json.dumps(log_data, default=str, indent=2)

class PrettyFormatter(logging.Formatter):
    """
    Format log records in a human-readable format with colors for console output.
    """
    COLORS = {
        'RESET': '\033[0m',
        'BLACK': '\033[30m',
        'RED': '\033[31m',
        'GREEN': '\033[32m',
        'YELLOW': '\033[33m',
        'BLUE': '\033[34m',
        'MAGENTA': '\033[35m',
        'CYAN': '\033[36m',
        'WHITE': '\033[37m',
        'BOLD': '\033[1m',
        'UNDERLINE': '\033[4m',
    }
    LEVEL_COLORS = {
        'DEBUG': COLORS['BLUE'],
        'INFO': COLORS['GREEN'],
        'WARNING': COLORS['YELLOW'],
        'ERROR': COLORS['RED'],
        'CRITICAL': COLORS['RED'] + COLORS['BOLD'],
    }
    def __init__(self, use_colors: bool = True, format_string: Optional[str] = None):
        if format_string is None:
            format_string = LOG_FORMAT
        super().__init__(format_string)
        self.use_colors = use_colors

    def format(self, record: logging.LogRecord) -> str:
        # Colorize levelname if enabled
        if self.use_colors and record.levelname in self.LEVEL_COLORS:
            original_levelname = record.levelname
            record.levelname = f"{self.LEVEL_COLORS[original_levelname]}{original_levelname}{self.COLORS['RESET']}"
        record.asctime = self.formatTime(record, self.datefmt)
        msg = record.getMessage()
        formatted = f"{record.asctime} [{record.levelname}] [{record.module}] {msg}"
        formatted += f"\nLocation: {record.pathname}:{record.lineno} | Function: {getattr(record, 'funcName', '')}"
        formatted += f"\nProcess: {record.process}:{getattr(record, 'process_name', '')} | Thread: {record.thread}:{getattr(record, 'thread_name', '')}"
        if record.exc_info:
            exc_text = self.formatException(record.exc_info)
            if self.use_colors:
                exc_text = f"{self.COLORS['RED']}{exc_text}{self.COLORS['RESET']}"
            formatted = f"{formatted}\n{exc_text}"
        if hasattr(record, 'context') and record.context:
            context_str = json.dumps(record.context, indent=2, default=str)
            formatted = f"{formatted}\nContext: {context_str}"
        return formatted

# --- LOGGER SETUP ---
class LoggerSetup:
    """
    Configures and manages logging for the application.
    """
    _initialized = False
    _context_filter = None
    _root_logger = None
    _app_logger = None

    @classmethod
    def initialize(
        cls,
        app_name: str = "prudencio",
        log_file: str = LOG_FILE,
        error_log_file: str = ERROR_LOG_FILE,
        log_level: Union[int, str] = logging.INFO,
        console_level: Union[int, str] = logging.INFO,
        file_level: Union[int, str] = logging.DEBUG,
        max_file_size: int = 10 * 1024 * 1024,  # 10 MB
        backup_count: int = 5,
        use_json: bool = False,
        use_colors: bool = True,
        format_string: Optional[str] = None,
    ) -> logging.Logger:
        if cls._initialized:
            return cls._app_logger or logging.getLogger()
        # Convert string log levels to integers if needed
        if isinstance(log_level, str):
            log_level = LOG_LEVELS.get(log_level.lower(), logging.INFO)
        if isinstance(console_level, str):
            console_level = LOG_LEVELS.get(console_level.lower(), logging.INFO)
        if isinstance(file_level, str):
            file_level = LOG_LEVELS.get(file_level.lower(), logging.DEBUG)
        # Ensure log directories exist
        for path in [log_file, error_log_file]:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        # Get the root logger and clear existing handlers
        root_logger = logging.getLogger()
        root_logger.setLevel(min(log_level, console_level, file_level))
        for handler in list(root_logger.handlers):
            root_logger.removeHandler(handler)
        # Create context filter
        cls._context_filter = ContextFilter(app_name)
        # Create formatters
        if format_string is None:
            format_string = LOG_FORMAT
        if use_json:
            file_formatter = JSONFormatter()
        else:
            file_formatter = logging.Formatter(format_string)
        console_formatter = PrettyFormatter(use_colors=use_colors, format_string=format_string)
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(console_level)
        console_handler.setFormatter(console_formatter)
        console_handler.addFilter(cls._context_filter)
        root_logger.addHandler(console_handler)
        # Main log file handler with rotation
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_file_size,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(file_formatter)
        file_handler.addFilter(cls._context_filter)
        root_logger.addHandler(file_handler)
        # Error log file handler with daily rotation and correct filename pattern
        error_log_dir = os.path.dirname(error_log_file)
        error_log_base = os.path.splitext(os.path.basename(error_log_file))[0]
        error_log_ext = os.path.splitext(error_log_file)[1]
        error_log_pattern = os.path.join(error_log_dir, f"{error_log_base}.%Y-%m-%d{error_log_ext}")
        error_file_handler = TimedRotatingFileHandler(
            filename=error_log_pattern,
            when="midnight",
            interval=1,
            backupCount=30,  # Keep a month of error logs
            encoding="utf-8",
            utc=True
        )
        error_file_handler.setLevel(logging.ERROR)
        if use_json:
            error_file_handler.setFormatter(JSONFormatter())
        else:
            error_file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        error_file_handler.addFilter(cls._context_filter)
        root_logger.addHandler(error_file_handler)
        # Create a specific logger for the application
        app_logger = logging.getLogger(app_name)
        # Store loggers for later use
        cls._root_logger = root_logger
        cls._app_logger = app_logger
        cls._initialized = True
        # Log initialization
        app_logger.info(
            f"Logging initialized (app: {app_name}, file: {log_file}, "
            f"level: {logging.getLevelName(log_level)})"
        )
        return app_logger

    @classmethod
    def get_logger(cls, name: Optional[str] = None) -> logging.Logger:
        if not cls._initialized:
            cls.initialize()
        if name is None:
            return cls._app_logger or logging.getLogger()
        return logging.getLogger(name)

    @classmethod
    def update_from_config(cls):
        from backend.config import get_config
        try:
            config = get_config()
            log_level = LOG_LEVELS.get(config.logging.log_level.value, logging.INFO)
            if cls._root_logger:
                cls._root_logger.setLevel(log_level)
                for handler in cls._root_logger.handlers:
                    if isinstance(handler, logging.StreamHandler) and not isinstance(handler, logging.FileHandler):
                        handler.setLevel(log_level if log_level <= logging.INFO else logging.INFO)
                    elif isinstance(handler, logging.FileHandler):
                        if handler.level >= logging.ERROR:
                            pass
                        else:
                            handler.setLevel(log_level)
            cls._app_logger.info(f"Logger configuration updated from config (level: {logging.getLevelName(log_level)})")
        except Exception as e:
            logging.warning(f"Failed to update logger from config: {e}")

# --- CONTEXT MANAGERS ---
@contextmanager
def log_level(logger: logging.Logger, level: int) -> None:
    original_level = logger.level
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(original_level)

@contextmanager
def log_context(**context) -> None:
    old_factory = logging.getLogRecordFactory()
    def record_factory(*args, **kwargs):
        record = old_factory(*args, **kwargs)
        record.context = getattr(record, 'context', {}).copy()
        record.context.update(context)
        return record
    logging.setLogRecordFactory(record_factory)
    try:
        yield
    finally:
        logging.setLogRecordFactory(old_factory)

@contextmanager
def log_duration(
    logger: logging.Logger = None,
    level: int = logging.INFO,
    message: str = "Operation completed in {duration:.3f} seconds",
    context: Optional[Dict[str, Any]] = None,
) -> None:
    if logger is None:
        logger = LoggerSetup.get_logger()
    start_time = time.time()
    ctx = context or {}
    try:
        yield
    finally:
        duration = time.time() - start_time
        ctx['duration'] = duration
        with log_context(**ctx):
            logger.log(level, message.format(duration=duration))

def handle_exception(
    exc_type: Type[BaseException],
    exc_value: BaseException,
    exc_traceback: Optional[types.TracebackType] = None,
    logger: Optional[logging.Logger] = None,
    level: int = logging.ERROR,
    message: str = "Unhandled exception:",
    reraise: bool = False,
) -> None:
    if logger is None:
        logger = LoggerSetup.get_logger()
    logger.log(
        level,
        message,
        exc_info=(exc_type, exc_value, exc_traceback)
    )
    if reraise and exc_value is not None:
        raise exc_value

def exception_handler(
    logger: Optional[logging.Logger] = None,
    level: int = logging.ERROR,
    message: str = "Exception in function {func_name}:",
    reraise: bool = False,
) -> Callable:
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception:
                nonlocal logger
                if logger is None:
                    logger = LoggerSetup.get_logger()
                func_name = func.__name__
                handle_exception(
                    *sys.exc_info(),
                    logger=logger,
                    level=level,
                    message=message.format(func_name=func_name),
                    reraise=reraise
                )
                return None
        return wrapper
    return decorator

# --- LOGGER INTERFACE ---
LoggerSetup.initialize()
logger = LoggerSetup.get_logger()

def get_logger(name: Optional[str] = None) -> logging.Logger:
    return LoggerSetup.get_logger(name)

def set_log_level(level: Union[int, str]) -> None:
    if isinstance(level, str):
        level = LOG_LEVELS.get(level.lower(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

def log_to_file(message: str, level: int = logging.INFO, logger_name: Optional[str] = None) -> None:
    logger = get_logger(logger_name)
    logger.log(level, message)

def log_error(message: str, exc: Exception = None):
    """
    Registra errores en los archivos de log y los imprime por consola.
    """
    error_logger = get_logger("error")
    if exc:
        error_logger.error(message, exc_info=exc)
    else:
        error_logger.error(message)
    print(f"[ERROR] {message}", flush=True)

def debug_print(msg: str):
    """
    Imprime mensajes de debug con timestamp.
    """
    from datetime import datetime
    debug_logger = get_logger("debug")
    debug_logger.debug(msg)
    print(f"[DEBUG] {datetime.now().isoformat()} | {msg}", flush=True)

def configure_from_config() -> None:
    LoggerSetup.update_from_config()

__all__ = [
    'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL',
    'logger', 'get_logger', 'set_log_level', 'log_to_file', 'configure_from_config',
    'log_level', 'log_context', 'log_duration', 'handle_exception', 'exception_handler',
    'LoggerSetup'
]
