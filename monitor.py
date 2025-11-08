#!/usr/bin/env python3
"""
Real-time progress monitor for Dual-Claude Orchestrator

Watches conversation.jsonl and displays live updates with colors.
Helps you see what's happening during a run and detect hangs.
"""

import json
import time
import sys
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel

console = Console()

SPEAKER_COLORS = {
    'system': 'cyan',
    'worker': 'green',
    'pm': 'yellow',
    'human': 'blue'
}

def format_timestamp(ts_str):
    """Convert ISO timestamp to readable format"""
    try:
        dt = datetime.fromisoformat(ts_str)
        return dt.strftime("%H:%M:%S")
    except:
        return ts_str[:8]

def truncate(text, max_len=80):
    """Truncate text to max length"""
    if len(text) <= max_len:
        return text
    return text[:max_len-3] + "..."

def monitor_log(log_file='conversation.jsonl', update_interval=0.5):
    """
    Monitor the conversation log in real-time

    Args:
        log_file: Path to conversation.jsonl
        update_interval: How often to check for updates (seconds)
    """
    log_path = Path(log_file)

    if not log_path.exists():
        console.print(f"[red]Log file not found: {log_file}[/red]")
        console.print(f"[yellow]Waiting for {log_file} to be created...[/yellow]")
        while not log_path.exists():
            time.sleep(1)
        console.print(f"[green]✓ Log file created![/green]\n")

    console.print(Panel.fit(
        "[bold cyan]Dual-Claude Progress Monitor[/bold cyan]\n"
        f"Watching: {log_file}\n"
        "Press Ctrl+C to stop",
        border_style="cyan"
    ))
    console.print()

    last_position = 0
    last_update_time = time.time()
    event_count = 0

    try:
        while True:
            current_size = log_path.stat().st_size

            if current_size > last_position:
                with open(log_path, 'r') as f:
                    f.seek(last_position)
                    new_lines = f.readlines()
                    last_position = f.tell()

                for line in new_lines:
                    if line.strip():
                        try:
                            entry = json.loads(line)
                            speaker = entry.get('speaker', 'unknown')
                            event_type = entry.get('type', 'unknown')
                            content = entry.get('content', '')
                            timestamp = entry.get('timestamp', '')

                            color = SPEAKER_COLORS.get(speaker, 'white')
                            time_str = format_timestamp(timestamp)

                            # Format the message
                            if event_type == 'iteration_start':
                                console.print(f"\n[bold white]{'━' * 80}[/bold white]")
                                console.print(f"[{color}]{time_str} [{speaker.upper()}] {content}[/{color}]")
                                console.print(f"[bold white]{'━' * 80}[/bold white]\n")
                            elif event_type in ['startup', 'shutdown']:
                                console.print(f"[bold {color}]{time_str} [{speaker.upper()}] {content}[/bold {color}]")
                            elif event_type == 'plan':
                                console.print(f"[{color}]{time_str} [{speaker.upper()}] 📋 Plan:[/{color}]")
                                # Show first 200 chars of plan
                                plan_preview = truncate(content, 200)
                                console.print(f"  {plan_preview}", style=color)
                            elif event_type == 'decision':
                                console.print(f"[{color}]{time_str} [{speaker.upper()}] 🎯 Decision: {truncate(content, 100)}[/{color}]")
                            elif event_type == 'error':
                                console.print(f"[red]{time_str} [ERROR] ❌ {truncate(content, 200)}[/red]")
                            else:
                                console.print(f"[{color}]{time_str} [{speaker.upper()}] {truncate(content, 100)}[/{color}]")

                            event_count += 1
                            last_update_time = time.time()

                        except json.JSONDecodeError:
                            console.print(f"[dim red]Failed to parse line: {line[:50]}...[/dim red]")

            # Check for hang
            time_since_update = time.time() - last_update_time
            if event_count > 0 and time_since_update > 60:
                console.print(f"\n[yellow]⚠️  No activity for {int(time_since_update)}s - system may be hung[/yellow]")
                console.print(f"[dim]Last update was at {datetime.fromtimestamp(last_update_time).strftime('%H:%M:%S')}[/dim]\n")
                last_update_time = time.time()  # Reset to avoid spam

            time.sleep(update_interval)

    except KeyboardInterrupt:
        console.print(f"\n\n[cyan]Monitor stopped. Total events logged: {event_count}[/cyan]")
        sys.exit(0)

def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Monitor Dual-Claude conversation log in real-time')
    parser.add_argument('--log-file', default='conversation.jsonl', help='Path to conversation log file')
    parser.add_argument('--interval', type=float, default=0.5, help='Update interval in seconds')

    args = parser.parse_args()

    monitor_log(args.log_file, args.interval)

if __name__ == '__main__':
    main()
