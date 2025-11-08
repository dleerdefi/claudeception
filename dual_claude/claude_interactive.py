"""Interactive Claude Code control using pexpect for conversation-based sessions"""

import pexpect
import time
from typing import Tuple, Optional, List, Callable
from pathlib import Path


class ClaudeInteractive:
    """Manages Claude Code in interactive conversation mode"""

    def __init__(self, role: str, working_dir: str = ".", allowed_tools: Optional[List[str]] = None):
        """
        Initialize the interactive Claude Code controller

        Args:
            role: "PM" or "Worker" - the role of this Claude instance
            working_dir: Directory to run Claude Code in
            allowed_tools: List of allowed tools (e.g., ["Read", "Glob", "Grep"]).
                         None means all tools allowed
        """
        self.role = role
        self.working_dir = Path(working_dir)
        self.working_dir.mkdir(exist_ok=True, parents=True)
        self.allowed_tools = allowed_tools
        self.process: Optional[pexpect.spawn] = None
        self.conversation_active = False

    def start(self, model: str = "sonnet"):
        """
        Start interactive Claude Code session

        Args:
            model: Model to use (default: "sonnet")
        """
        # Build command
        cmd = ['claude', '--model', model]

        # Add tool permissions
        if self.allowed_tools is not None and self.allowed_tools:
            cmd.extend(['--allowedTools', ' '.join(self.allowed_tools)])

        # Always skip permissions for autonomous operation
        cmd.append('--dangerously-skip-permissions')

        # Start process with pexpect
        self.process = pexpect.spawn(
            ' '.join(cmd),  # Join for shell execution
            cwd=str(self.working_dir),
            encoding='utf-8',
            timeout=30
        )

        # Wait for initial prompt
        try:
            self.process.expect([r'What would you like', r'How can I help'], timeout=15)
            self.conversation_active = True
        except pexpect.TIMEOUT:
            # Might already be ready
            self.conversation_active = True

    def send_message(self, message: str, timeout: int = 300, debug: bool = False) -> Tuple[str, bool]:
        """
        Send a message and get response

        Args:
            message: Message to send to Claude
            timeout: Timeout in seconds
            debug: Print debug info

        Returns:
            Tuple of (response_text, conversation_continues)
            conversation_continues is False if Claude exited
        """
        if not self.process or not self.conversation_active:
            raise RuntimeError(f"{self.role} not started or conversation ended")

        if debug:
            print(f"\n[DEBUG {self.role}] Sending: {message[:100]}...")

        # Send the message
        self.process.sendline(message)

        # Wait for response
        # Claude shows prompts like "What would you like me to work on?" or just gives output
        output_buffer = []
        start_time = time.time()
        check_timeout = min(30, timeout / 10)  # Check every 30s or 10% of timeout

        try:
            while time.time() - start_time < timeout:
                try:
                    # Look for prompts that indicate Claude is waiting for input
                    index = self.process.expect(
                        [
                            r'What would you like',  # New prompt
                            r'How can I help',       # Alternative prompt
                            r'anything else',        # Continuation prompt
                            pexpect.TIMEOUT,
                            pexpect.EOF
                        ],
                        timeout=check_timeout
                    )

                    # Collect output
                    if self.process.before:
                        output_buffer.append(self.process.before)

                    if index in [0, 1, 2]:
                        # Claude is waiting for more input
                        response = ''.join(output_buffer)
                        if debug:
                            print(f"[DEBUG {self.role}] Response ({len(response)} chars)")
                        return response, True

                    elif index == 3:
                        # Timeout - continue waiting
                        continue

                    elif index == 4:
                        # EOF - process ended
                        response = ''.join(output_buffer)
                        self.conversation_active = False
                        if debug:
                            print(f"[DEBUG {self.role}] Process ended")
                        return response, False

                except pexpect.TIMEOUT:
                    # Check if we have output and process is still alive
                    if output_buffer and self.process.isalive():
                        # Might be still processing, continue
                        continue
                    elif not self.process.isalive():
                        # Process died
                        response = ''.join(output_buffer)
                        self.conversation_active = False
                        return response, False

        except Exception as e:
            if debug:
                print(f"[DEBUG {self.role}] Error: {e}")
            raise

        # Timeout reached
        response = ''.join(output_buffer)
        return response, self.process.isalive()

    def end_conversation(self):
        """End the conversation gracefully"""
        if self.process and self.process.isalive():
            try:
                self.process.sendline('exit')
                self.process.expect(pexpect.EOF, timeout=5)
            except:
                self.process.terminate(force=True)
            self.conversation_active = False

    def shutdown(self):
        """Cleanup and terminate process"""
        self.end_conversation()
        if self.process:
            try:
                self.process.close()
            except:
                pass
