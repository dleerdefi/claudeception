"""Parse Claude Code output to extract structured information"""

import re
from typing import Dict, List
from dual_claude.ansi_utils import strip_ansi
from dual_claude.config import PLAN_PATTERNS


class OutputParser:
    """Parse Claude Code output to extract structured information"""

    @staticmethod
    def parse_plan(output: str) -> Dict[str, any]:
        """
        Extract plan details from output

        Args:
            output: Raw output from Claude Code

        Returns:
            Dictionary containing:
            - steps: List of plan steps
            - description: Overall plan description
            - has_approval_menu: Boolean indicating if approval menu is present
        """
        clean = strip_ansi(output)

        # Extract numbered steps
        steps = []
        step_pattern = r'^\s*(\d+)\.\s+(.+)$'
        for line in clean.split('\n'):
            match = re.match(step_pattern, line)
            if match:
                steps.append(match.group(2).strip())

        # Check for approval menu
        has_menu = 'How would you like to proceed?' in clean

        # Extract description (everything before approval menu)
        description = clean.split('How would you like')[0].strip() if has_menu else clean

        return {
            'steps': steps,
            'description': description,
            'has_approval_menu': has_menu
        }

    @staticmethod
    def extract_plan_text(output: str) -> str | None:
        """
        Extract the plan text from output

        Args:
            output: Raw output from Claude Code

        Returns:
            Plan text if found, None otherwise
        """
        clean = strip_ansi(output)

        # Try different plan extraction patterns
        for pattern in PLAN_PATTERNS:
            match = re.search(pattern, clean, re.DOTALL)
            if match:
                return match.group(1).strip()

        # Fallback: look for numbered list before "How would you like"
        if 'How would you like' in clean:
            plan_section = clean.split('How would you like')[0]
            # Check if it contains numbered steps
            if re.search(r'^\s*\d+\.', plan_section, re.MULTILINE):
                return plan_section.strip()

        return None

    @staticmethod
    def parse_pm_decision(pm_output: str) -> Dict[str, str]:
        """
        Parse PM's review into structured decision

        Expected PM output format:
        - Must contain decision keyword
        - Should explain reasoning

        Args:
            pm_output: PM's response text

        Returns:
            Dictionary containing:
            - action: One of 'APPROVE_AUTO', 'APPROVE_MANUAL', 'REJECT', 'REVISE'
            - feedback: Explanation text
            - menu_choice: Menu option to send ('1', '2', '3', or feedback text)
        """
        clean = strip_ansi(pm_output).upper()

        # Detect decision based on keywords
        if 'APPROVE' in clean:
            if 'AUTO' in clean or 'AUTOMATIC' in clean:
                return {
                    'action': 'APPROVE_AUTO',
                    'feedback': pm_output,
                    'menu_choice': '2'
                }
            else:
                return {
                    'action': 'APPROVE_MANUAL',
                    'feedback': pm_output,
                    'menu_choice': '1'
                }
        elif 'REJECT' in clean:
            return {
                'action': 'REJECT',
                'feedback': pm_output,
                'menu_choice': '3'
            }
        elif 'REVISE' in clean or 'REVISION' in clean:
            return {
                'action': 'REVISE',
                'feedback': pm_output,
                'menu_choice': pm_output  # Send full feedback as revision request
            }
        else:
            # Default to manual approval if unclear
            return {
                'action': 'APPROVE_MANUAL',
                'feedback': pm_output,
                'menu_choice': '1'
            }
