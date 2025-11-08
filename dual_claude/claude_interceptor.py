"""Subprocess control and I/O interception for Claude Code instances using pexpect"""

import pexpect
import time
import re
from typing import Tuple, List, Dict, Optional
from dual_claude.ansi_utils import strip_ansi
from dual_claude.config import PROMPT_PATTERNS, APPROVAL_MENU_INDICATORS


class ClaudeInterceptor:
    """Manages a single Claude Code subprocess using pexpect"""

    def __init__(self, role: str, working_dir: str = "."):
        """
        Initialize the Claude Code interceptor

        Args:
            role: "PM" or "Worker" - the role of this Claude instance
            working_dir: Directory to run Claude Code in
        """
        self.role = role
        self.working_dir = working_dir
        self.process: Optional[pexpect.spawn] = None
        self.conversation_log: List[Dict[str, any]] = []

    def start(self, initial_prompt: str):
        """
        Start Claude Code subprocess using pexpect

        Args:
            initial_prompt: Role-specific initial instruction
        """
        # Spawn process with pexpect
        # NOTE: Use 'claude' not 'claude code' - "code" is an argument, not part of the executable
        self.process = pexpect.spawn(
            'claude',
            cwd=self.working_dir,
            encoding='utf-8',
            timeout=30
        )

        # Wait for Claude to be ready and show initial prompt
        try:
            # Claude Code typically shows a > prompt when ready
            self.process.expect(['>', pexpect.TIMEOUT], timeout=10)
        except pexpect.TIMEOUT:
            # If no prompt yet, that's okay, continue anyway
            pass

        # Send initial prompt
        self.send_message(initial_prompt)

    def read_until_prompt(self, timeout: float = 300, progress_callback=None, debug_mode=False) -> Tuple[str, str]:
        """
        Read output until we detect Claude is waiting for input

        Args:
            timeout: Maximum time to wait in seconds
            progress_callback: Optional function to call periodically with elapsed time
            debug_mode: If True, log every chunk read from subprocess

        Returns:
            Tuple of (raw_output, clean_output)

        Raises:
            TimeoutError: If no prompt is detected within timeout period
        """
        if not self.process or not self.process.isalive():
            raise RuntimeError(f"{self.role} process is not running")

        start_time = time.time()
        last_progress_time = start_time
        output_chunks = []

        # Build regex pattern from PROMPT_PATTERNS
        # pexpect.expect() wants a list of patterns
        patterns = [
            r'>',  # Simple prompt
            r'How would you like to proceed\?',
            r'Or provide additional context',
            r'What would you like me to do\?',
            pexpect.TIMEOUT
        ]

        try:
            while time.time() - start_time < timeout:
                # Set short timeout for expect so we can call progress_callback
                remaining = timeout - (time.time() - start_time)
                check_timeout = min(10, remaining)  # Check every 10s or remaining time

                try:
                    index = self.process.expect(patterns, timeout=check_timeout)

                    # Got a match!
                    output_before = self.process.before or ''

                    # Handle pexpect's after attribute - it can be a type (TIMEOUT/EOF) not a string
                    output_after = self.process.after
                    if isinstance(output_after, type):
                        output_after = ''
                    elif not output_after:
                        output_after = ''

                    if debug_mode:
                        print(f"[DEBUG] {self.role} matched pattern {index}: {repr(output_after)}")

                    # Collect all output
                    full_output = output_before + output_after
                    output_chunks.append(full_output)

                    # If matched TIMEOUT (last pattern), continue waiting
                    if index == len(patterns) - 1:
                        # Progress callback
                        if progress_callback and (time.time() - last_progress_time > 10):
                            elapsed = int(time.time() - start_time)
                            progress_callback(self.role, elapsed, int(timeout))
                            last_progress_time = time.time()
                        continue

                    # Matched a real prompt pattern - we're done!
                    raw = ''.join(output_chunks)
                    clean = strip_ansi(raw)
                    return raw, clean

                except pexpect.TIMEOUT:
                    # Timeout on expect - check progress callback
                    if progress_callback and (time.time() - last_progress_time > 10):
                        elapsed = int(time.time() - start_time)
                        progress_callback(self.role, elapsed, int(timeout))
                        last_progress_time = time.time()
                    continue

        except pexpect.EOF:
            # Process ended
            raise RuntimeError(f"{self.role} process terminated unexpectedly")

        # Overall timeout
        elapsed = int(time.time() - start_time)
        full_output = ''.join(output_chunks) if output_chunks else (self.process.before or '')

        error_msg = (
            f"{self.role} did not produce recognized prompt within {timeout}s.\n"
            f"Elapsed: {elapsed}s\n"
            f"Output received ({len(full_output)} chars):\n"
            f"{full_output[-500:]}"  # Last 500 chars
        )

        # Dump to file
        with open(f"{self.role}_timeout_dump.txt", 'w') as f:
            f.write(full_output)

        raise TimeoutError(error_msg)

    def detect_approval_menu(self, output: str) -> bool:
        """
        Check if output contains the approval menu

        Args:
            output: Raw or clean output text

        Returns:
            True if all approval menu indicators are present
        """
        clean = strip_ansi(output)
        return all(indicator in clean for indicator in APPROVAL_MENU_INDICATORS)

    def extract_plan(self, output: str) -> Optional[str]:
        """
        Extract the plan text from output

        Args:
            output: Raw or clean output text

        Returns:
            Plan text if found, None otherwise
        """
        from dual_claude.parser import OutputParser
        return OutputParser.extract_plan_text(output)

    def send_message(self, message: str):
        """
        Send message to Claude's stdin

        Args:
            message: Message to send

        Raises:
            RuntimeError: If process is not running
        """
        if not self.process or not self.process.isalive():
            raise RuntimeError(f"{self.role} process not running")

        self.process.sendline(message)

        # Log the message
        self.conversation_log.append({
            'role': self.role,
            'type': 'sent',
            'content': message,
            'timestamp': time.time()
        })

    def send_menu_choice(self, choice: str):
        """
        Send a menu choice (1, 2, 3, or text feedback)

        Args:
            choice: Menu option or text to send
        """
        self.send_message(choice)

    def shutdown(self):
        """Gracefully shutdown the subprocess"""
        if self.process:
            try:
                if self.process.isalive():
                    self.process.sendcontrol('c')  # Send Ctrl+C
                    time.sleep(0.5)
                    if self.process.isalive():
                        self.process.terminate(force=True)
            except Exception:
                # Ignore errors during shutdown
                pass

    def is_running(self) -> bool:
        """
        Check if the subprocess is still running

        Returns:
            True if process is running, False otherwise
        """
        return self.process is not None and self.process.isalive()
