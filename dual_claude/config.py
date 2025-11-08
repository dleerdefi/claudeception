"""Configuration settings for Dual-Claude Orchestrator"""

# Default configuration
DEFAULT_CONFIG = {
    'max_iterations': 20,
    'worker_timeout': 600,  # 10 minutes
    'pm_timeout': 120,      # 2 minutes
    'log_file': 'conversation.jsonl',
    'pm_working_dir': './dual-claude-pm',
    'worker_working_dir': './dual-claude-worker',
    'verbose': False,
}

# Prompt patterns for detecting Claude Code states
PROMPT_PATTERNS = [
    r'^\s*>\s*$',                              # Just ">"
    r'How would you like to proceed\?',        # Approval menu
    r'Or provide additional context',          # Alternative prompt
    r'What would you like me to do\?',         # General prompt
]

# Approval menu indicators
APPROVAL_MENU_INDICATORS = [
    'Approve plan with manual approval',
    'Approve plan with automatic approvals',
    'Reject (stops plan)',
]

# Plan extraction patterns
PLAN_PATTERNS = [
    r"Here's my plan:(.*?)(?=How would you like|$)",
    r"Plan:(.*?)(?=How would you like|$)",
]
