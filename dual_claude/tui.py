"""Terminal UI for observing dual-Claude collaboration"""

from rich.console import Console
from rich.panel import Panel
from datetime import datetime
from typing import List, Dict


class DualClaudeTUI:
    """Terminal UI for observing dual-Claude collaboration"""

    def __init__(self, goal: str):
        """
        Initialize the terminal UI

        Args:
            goal: The project goal being worked on
        """
        self.console = Console()
        self.goal = goal
        self.messages: List[Dict[str, str]] = []

        # Print header
        self.console.print(Panel.fit(
            f"[bold cyan]🤖 Dual-Claude Autonomous Builder[/bold cyan]\n"
            f"Goal: {goal}\n\n"
            f"[green]PM Claude[/green]: Reviews and approves plans\n"
            f"[yellow]Worker Claude[/yellow]: Creates and executes plans\n"
            f"[cyan]System[/cyan]: Orchestrator status",
            border_style="cyan"
        ))
        self.console.print()

    def log(self, speaker: str, message: str, color: str = "white"):
        """
        Display a message in the TUI

        Args:
            speaker: "PM", "WORKER", "SYSTEM", or "HUMAN"
            message: Content to display
            color: Rich color name (e.g., "red", "green", "yellow", "cyan")
        """
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Truncate very long messages
        display_message = message
        if len(message) > 500:
            display_message = message[:500] + "..."

        self.console.print(f"[{color}]{timestamp} [{speaker}][/{color}] {display_message}")

        # Store for potential replay
        self.messages.append({
            'timestamp': timestamp,
            'speaker': speaker,
            'message': message
        })

    def print_separator(self):
        """Print a visual separator line"""
        self.console.print("─" * 80, style="dim")

    def print_error(self, message: str):
        """Print an error message"""
        self.log("ERROR", message, "red")

    def print_success(self, message: str):
        """Print a success message"""
        self.log("SUCCESS", message, "green")
