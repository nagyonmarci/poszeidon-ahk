"""Basic tests for core modules (Phase 1)."""
import pytest
from pathlib import Path
from poszeidon.errors import PoszeidonError, ConfigError
from poszeidon.config import Config
from poszeidon.log import setup_logging, RowLogAdapter
import logging


def test_config_loads():
    config = Config.load()
    assert config.timeouts.short > 0
    assert hasattr(config.credentials, "username")


def test_row_log_adapter():
    logger = logging.getLogger("test")
    adapter = RowLogAdapter(logger, {"row": 42, "step": "mentés"})
    # Just test it doesn't crash
    adapter.info("Test message")


def test_errors_hierarchy():
    assert issubclass(ConfigError, PoszeidonError)
    assert issubclass(PoszeidonError, Exception)
