"""Unit tests for ClaudeInterceptor"""

import pytest
from dual_claude.claude_interceptor import ClaudeInterceptor
from dual_claude.ansi_utils import strip_ansi


def test_ansi_stripping():
    """Test ANSI escape code removal"""
    input_text = '\x1b[32mHello\x1b[0m World'
    expected = 'Hello World'
    assert strip_ansi(input_text) == expected


def test_ansi_stripping_complex():
    """Test complex ANSI escape codes"""
    input_text = '\x1b[1;31mError:\x1b[0m \x1b[33mWarning\x1b[0m'
    expected = 'Error: Warning'
    assert strip_ansi(input_text) == expected


def test_prompt_detection():
    """Test prompt pattern detection"""
    interceptor = ClaudeInterceptor("Test", ".")

    assert interceptor._is_prompt('>')
    assert interceptor._is_prompt('  >  ')
    assert interceptor._is_prompt('How would you like to proceed?')
    assert interceptor._is_prompt('What would you like me to do?')
    assert not interceptor._is_prompt('Creating files...')
    assert not interceptor._is_prompt('Running tests')


def test_approval_menu_detection():
    """Test approval menu detection"""
    interceptor = ClaudeInterceptor("Test", ".")

    output_with_menu = """
Here's my plan:
1. Create app.py
2. Add routes

How would you like to proceed?
- Approve plan with manual approval
- Approve plan with automatic approvals
- Reject (stops plan)
"""

    output_without_menu = """
Here's my plan:
1. Create app.py
2. Add routes
"""

    assert interceptor.detect_approval_menu(output_with_menu)
    assert not interceptor.detect_approval_menu(output_without_menu)


def test_is_running():
    """Test subprocess running status"""
    interceptor = ClaudeInterceptor("Test", ".")

    assert not interceptor.is_running()

    # Note: We don't actually start a subprocess in this test
    # as it would require Claude Code to be installed
