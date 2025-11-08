"""Integration tests for Orchestrator"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from dual_claude.orchestrator import Orchestrator


def test_orchestrator_initialization():
    """Test orchestrator initializes correctly"""
    orchestrator = Orchestrator(
        goal="Build a test app",
        log_file="test.jsonl",
        max_iterations=5,
        verbose=True
    )

    assert orchestrator.goal == "Build a test app"
    assert orchestrator.max_iterations == 5
    assert orchestrator.verbose is True
    assert orchestrator.iteration == 0


def test_orchestrator_directories_created():
    """Test that orchestrator creates working directories"""
    orchestrator = Orchestrator(
        goal="Test",
        log_file="test.jsonl",
        max_iterations=1,
        verbose=False
    )

    assert orchestrator.pm_dir.exists()
    assert orchestrator.worker_dir.exists()


def test_orchestrator_shutdown():
    """Test graceful shutdown"""
    orchestrator = Orchestrator(
        goal="Test",
        log_file="test.jsonl",
        max_iterations=1,
        verbose=False
    )

    # Mock the components
    orchestrator.pm = Mock()
    orchestrator.worker = Mock()
    orchestrator.logger = Mock()
    orchestrator.tui = Mock()

    orchestrator.shutdown()

    orchestrator.pm.shutdown.assert_called_once()
    orchestrator.worker.shutdown.assert_called_once()
    orchestrator.logger.close.assert_called_once()


# Note: Full integration tests would require running actual Claude Code instances
# which is beyond the scope of unit testing. The above tests verify the basic
# structure and initialization logic.
