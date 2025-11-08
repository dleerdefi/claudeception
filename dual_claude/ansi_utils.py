"""Utilities for handling ANSI escape codes in terminal output"""

import re


def strip_ansi(text: str) -> str:
    """
    Remove all ANSI escape codes from text

    Handles:
    - Color codes (\x1b[32m)
    - Cursor movement (\x1b[1A)
    - Clear codes (\x1b[2K)
    - Any other escape sequences

    Args:
        text: String potentially containing ANSI escape codes

    Returns:
        Clean string with all ANSI codes removed
    """
    # Remove all ANSI escape sequences
    ansi_escape = re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')
    return ansi_escape.sub('', text)


def extract_text_content(output: str) -> str:
    """
    Extract just the text content, removing box-drawing characters

    Args:
        output: String potentially containing ANSI codes and box-drawing chars

    Returns:
        Clean text content
    """
    clean = strip_ansi(output)
    # Remove unicode box drawing characters
    clean = re.sub(r'[┌┐└┘├┤┬┴┼─│═║╔╗╚╝╠╣╦╩╬]', '', clean)
    return clean.strip()
