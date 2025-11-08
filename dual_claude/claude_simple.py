"""Simplified Claude Code control using --print mode (non-interactive)"""

import subprocess
from typing import Tuple, Optional, List, Callable
from pathlib import Path


class ClaudeSimple:
    """Manages Claude Code in non-interactive --print mode"""

    def __init__(self, role: str, working_dir: str = ".", allowed_tools: Optional[List[str]] = None):
        """
        Initialize the Claude Code controller

        Args:
            role: "PM" or "Worker" - the role of this Claude instance
            working_dir: Directory to run Claude Code in
            allowed_tools: List of allowed tools (e.g., ["Read", "Glob", "Grep"]).
                         None means all tools allowed (--dangerously-skip-permissions)
        """
        self.role = role
        self.working_dir = Path(working_dir)
        self.working_dir.mkdir(exist_ok=True, parents=True)
        self.allowed_tools = allowed_tools

    def send_prompt(self, prompt: str, timeout: int = 300, model: str = "sonnet", debug: bool = False) -> Tuple[str, int]:
        """
        Send a prompt to Claude Code and get response

        Args:
            prompt: The prompt to send
            timeout: Timeout in seconds
            model: Model to use (default: "sonnet" for Sonnet 4.5)
            debug: Print debug info

        Returns:
            Tuple of (response_text, return_code)
        """
        # Use --print mode for non-interactive output with explicit model selection
        # NOTE: The command is just 'claude', not 'claude code'!
        cmd = ['claude', '--print', '--model', model]

        # Handle tool permissions
        if self.allowed_tools is not None and self.allowed_tools:
            # Restrict to specific tools (must come BEFORE --dangerously-skip-permissions)
            cmd.extend(['--allowedTools', ' '.join(self.allowed_tools)])

        # Always need this to avoid interactive prompts in --print mode
        cmd.append('--dangerously-skip-permissions')

        cmd.append(prompt)

        if debug:
            print(f"\n[DEBUG {self.role}] Sending prompt ({len(prompt)} chars):")
            print(f"[DEBUG {self.role}] First 200 chars: {prompt[:200]}")
            print(f"[DEBUG {self.role}] Allowed tools: {self.allowed_tools}")
            print(f"[DEBUG {self.role}] Full command (without prompt): {cmd[:-1]}")

        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.working_dir),
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if debug:
                print(f"[DEBUG {self.role}] Response ({len(result.stdout)} chars): {result.stdout[:200]}")

            return result.stdout, result.returncode

        except subprocess.TimeoutExpired:
            raise TimeoutError(f"{self.role} Claude timed out after {timeout}s")
        except FileNotFoundError:
            raise RuntimeError("'claude' command not found - is Claude Code installed?")

    def send_prompt_streaming(
        self,
        prompt: str,
        callback: Callable[[str], None],
        timeout: int = 300,
        model: str = "sonnet",
        debug: bool = False
    ) -> Tuple[str, int]:
        """
        Send a prompt to Claude Code and stream output line-by-line

        This method provides real-time visibility into what Claude is doing
        by calling the callback function for each line of output as it's produced.

        Args:
            prompt: The prompt to send
            callback: Function called for each line of output (receives line as string)
            timeout: Timeout in seconds
            model: Model to use (default: "sonnet" for Sonnet 4.5)
            debug: Print debug info

        Returns:
            Tuple of (full_response_text, return_code)

        Example:
            >>> def print_line(line: str):
            ...     print(f"[OUTPUT] {line}")
            >>> response, code = worker.send_prompt_streaming(
            ...     "Create a file",
            ...     callback=print_line
            ... )
        """
        # Build command same as send_prompt()
        cmd = ['claude', '--print', '--model', model]

        if self.allowed_tools is not None and self.allowed_tools:
            cmd.extend(['--allowedTools', ' '.join(self.allowed_tools)])

        cmd.append('--dangerously-skip-permissions')
        cmd.append(prompt)

        if debug:
            print(f"\n[DEBUG {self.role}] Sending prompt (streaming mode) ({len(prompt)} chars):")
            print(f"[DEBUG {self.role}] First 200 chars: {prompt[:200]}")
            print(f"[DEBUG {self.role}] Allowed tools: {self.allowed_tools}")

        try:
            # Use Popen for streaming (not run which waits for completion)
            process = subprocess.Popen(
                cmd,
                cwd=str(self.working_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # Merge stderr into stdout
                text=True,
                bufsize=1  # Line buffered for real-time output
            )

            output_lines = []

            # Read line by line and call callback for each
            for line in process.stdout:
                output_lines.append(line)
                callback(line.rstrip())  # Remove trailing newline before callback

            # Wait for process to complete
            process.wait(timeout=timeout)

            full_output = ''.join(output_lines)

            if debug:
                print(f"[DEBUG {self.role}] Streaming complete ({len(full_output)} chars total)")

            return full_output, process.returncode

        except subprocess.TimeoutExpired:
            process.kill()
            raise TimeoutError(f"{self.role} Claude timed out after {timeout}s")
        except FileNotFoundError:
            raise RuntimeError("'claude' command not found - is Claude Code installed?")

    def shutdown(self):
        """Cleanup (no-op for --print mode since each call is isolated)"""
        pass
