"""Conversation logging to JSONL format"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any


class ConversationLogger:
    """Logs all orchestrator activity to JSONL format"""

    def __init__(self, log_file: str):
        """
        Initialize the conversation logger

        Args:
            log_file: Path to the JSONL log file
        """
        self.log_file = Path(log_file)
        self.file_handle = open(self.log_file, 'a')

    def log(self, speaker: str, event_type: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Log an event to the conversation file

        Args:
            speaker: "pm", "worker", "system", or "human"
            event_type: "plan", "decision", "execution", "error", etc.
            content: The actual content to log
            metadata: Optional additional data to include
        """
        # Skip if file is closed
        if not self.file_handle or self.file_handle.closed:
            return

        entry = {
            'timestamp': datetime.now().isoformat(),
            'speaker': speaker,
            'type': event_type,
            'content': content,
            'metadata': metadata or {}
        }

        self.file_handle.write(json.dumps(entry) + '\n')
        self.file_handle.flush()

    def close(self):
        """Close the log file handle"""
        if self.file_handle and not self.file_handle.closed:
            self.file_handle.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
