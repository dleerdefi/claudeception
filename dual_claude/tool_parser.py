"""Parse and extract tool calls from Claude Code output for enhanced observability"""

import re
from typing import Dict, Optional


class ToolCallParser:
    """Parse and extract tool calls from Claude output"""

    # Regex patterns to detect tool usage in Claude's output
    TOOL_PATTERNS = {
        'Read': r'(?:Using|Called?|Use)\s+Read\s+(?:tool\s+)?(?:to\s+)?(?:read\s+)?(.+)?',
        'Write': r'(?:Using|Called?|Use)\s+Write\s+(?:tool\s+)?(?:to\s+)?(?:create|write)\s+(.+)',
        'Edit': r'(?:Using|Called?|Use)\s+Edit\s+(?:tool\s+)?(?:to\s+)?(?:modify|update|edit)\s+(.+)',
        'Bash': r'(?:Running|Executing|Execute)\s+(?:command)?:?\s*`?([^`\n]+)',
        'Glob': r'(?:Using|Called?|Use)\s+Glob\s+(?:tool\s+)?(?:to\s+)?(?:find|search|match)\s*(.+)?',
        'Grep': r'(?:Using|Called?|Use)\s+Grep\s+(?:tool\s+)?(?:to\s+)?(?:search|find)\s*(.+)?',
        'WebSearch': r'(?:Using|Called?|Use)\s+WebSearch\s+(?:tool\s+)?(?:to\s+)?(?:search|look up)\s+(.+)',
        'Task': r'(?:Using|Called?|Use)\s+Task\s+(?:tool\s+)?(?:to\s+)?(?:run|launch)\s*(.+)?',
    }

    @staticmethod
    def parse_line(line: str) -> Optional[Dict[str, str]]:
        """
        Parse a line of output for tool calls

        Args:
            line: A line of output from Claude Code

        Returns:
            Dict with 'tool' and 'description' if a tool call is detected,
            None otherwise

        Example:
            >>> ToolCallParser.parse_line("Using Write tool to create package.json")
            {'tool': 'Write', 'description': 'package.json'}
        """
        for tool, pattern in ToolCallParser.TOOL_PATTERNS.items():
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                # Extract description from capture group if available
                description = ''
                if match.lastindex and match.lastindex >= 1:
                    captured = match.group(1)
                    if captured:
                        description = captured.strip()

                return {
                    'tool': tool,
                    'description': description
                }

        return None

    @staticmethod
    def get_tool_icon(tool: str) -> str:
        """
        Get an emoji icon for a tool

        Args:
            tool: Tool name (e.g., 'Write', 'Read', 'Bash')

        Returns:
            Emoji icon for the tool

        Example:
            >>> ToolCallParser.get_tool_icon('Write')
            '✍️'
        """
        icons = {
            'Read': '📖',
            'Write': '✍️',
            'Edit': '✏️',
            'Bash': '⚡',
            'Glob': '🔍',
            'Grep': '🔎',
            'WebSearch': '🌐',
            'Task': '🤖'
        }
        return icons.get(tool, '🔧')
