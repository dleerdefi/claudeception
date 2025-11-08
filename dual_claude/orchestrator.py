"""Main coordination logic between PM and Worker Claude instances"""

import time
from pathlib import Path
from typing import Dict, Optional

from dual_claude.claude_interceptor import ClaudeInterceptor
from dual_claude.logger import ConversationLogger
from dual_claude.tui import DualClaudeTUI
from dual_claude.parser import OutputParser


class Orchestrator:
    """Coordinates PM and Worker Claude instances"""

    def __init__(self, goal: str, log_file: str, max_iterations: int, verbose: bool, debug: bool = False):
        """
        Initialize the orchestrator

        Args:
            goal: High-level project goal
            log_file: Path to conversation log file
            max_iterations: Maximum number of plan iterations
            verbose: Enable verbose logging
            debug: Enable debug mode with raw subprocess output
        """
        self.goal = goal
        self.log_file = log_file
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.debug = debug

        # Create separate working directories
        self.pm_dir = Path("./dual-claude-pm")
        self.worker_dir = Path("./dual-claude-worker")
        self.pm_dir.mkdir(exist_ok=True)
        self.worker_dir.mkdir(exist_ok=True)

        # Initialize components
        self.pm = ClaudeInterceptor("PM", str(self.pm_dir))
        self.worker = ClaudeInterceptor("Worker", str(self.worker_dir))
        self.logger = ConversationLogger(log_file)
        self.tui: Optional[DualClaudeTUI] = None
        self.iteration = 0

    def run(self):
        """Main orchestration loop"""

        # Initialize TUI
        self.tui = DualClaudeTUI(self.goal)

        try:
            # Start both Claude instances
            self._start_agents()

            # Main loop
            while self.iteration < self.max_iterations:
                self.iteration += 1

                try:
                    self._run_iteration()
                except TimeoutError as e:
                    self.tui.log("SYSTEM", f"Timeout: {e}", "red")
                    self.logger.log("system", "error", str(e))
                    break
                except Exception as e:
                    self.tui.log("SYSTEM", f"Error: {e}", "red")
                    self.logger.log("system", "error", str(e))
                    if self.verbose:
                        import traceback
                        self.tui.log("SYSTEM", traceback.format_exc(), "red")
                    break

            self.tui.log("SYSTEM", "Max iterations reached or project complete", "yellow")

        finally:
            self.shutdown()

    def _start_agents(self):
        """Initialize both Claude instances with role prompts"""

        pm_prompt = f"""You are a Senior Technical Architect and Project Manager.

PROJECT GOAL: {self.goal}

YOUR ROLE:
- Review implementation plans from the Worker
- Provide architectural guidance and code review
- Make decisions: APPROVE_AUTO, APPROVE_MANUAL, REJECT, or REVISE
- Ensure code quality, security, and best practices

DECISION FORMAT:
When reviewing a plan, respond with ONE of these decisions:

APPROVE_AUTO - Plan is excellent, execute all steps automatically
APPROVE_MANUAL - Plan is good but verify each step for safety
REJECT - Plan is fundamentally flawed, stop execution
REVISE - Plan needs specific improvements (provide detailed feedback)

Always explain your reasoning clearly.

You will now wait for the Worker to send plans for review."""

        worker_prompt = f"""You are a Senior Software Engineer implementing a project.

PROJECT GOAL: {self.goal}

YOUR ROLE:
- Describe detailed, step-by-step implementation plans
- Wait for explicit execution instructions
- Execute plans when directed by the orchestrator
- Write high-quality code, tests, and documentation
- Report progress and results

IMPORTANT INSTRUCTIONS:
- When describing a plan, output it as plain text with numbered steps
- DO NOT enter plan mode or show approval menus
- Simply describe what you would do, then stop and wait
- I (the orchestrator) will send your plan to the PM for review
- After PM reviews, I will tell you whether to execute

WORKFLOW:
1. Describe your implementation plan in plain text (numbered list)
2. Stop and wait for my instruction
3. I will come back with: "EXECUTE_AUTO", "EXECUTE_MANUAL", "REJECTED", or "REVISE: <feedback>"
4. Follow the instruction given

Now, please describe your first implementation plan for the goal. Just describe it - don't create it in plan mode."""

        self.tui.log("SYSTEM", "Starting PM Claude...", "cyan")
        self.logger.log("system", "startup", "Starting PM Claude")
        self.pm.start(pm_prompt)

        self.tui.log("SYSTEM", "Starting Worker Claude...", "cyan")
        self.logger.log("system", "startup", "Starting Worker Claude")
        self.worker.start(worker_prompt)

        time.sleep(3)  # Let them initialize

    def _progress_callback(self, role: str, elapsed: int, timeout: int):
        """
        Called periodically during long waits to show progress

        Args:
            role: Which Claude instance (PM or Worker)
            elapsed: Seconds elapsed
            timeout: Total timeout
        """
        remaining = timeout - elapsed
        self.tui.log("SYSTEM", f"⏳ Still waiting for {role}... ({elapsed}s elapsed, {remaining}s remaining)", "dim")
        self.logger.log("system", "progress", f"Waiting for {role}: {elapsed}s/{timeout}s")

    def _run_iteration(self):
        """Run one full iteration of the orchestration loop"""

        self.tui.log("SYSTEM", f"━━━ Iteration {self.iteration} ━━━", "white")
        self.logger.log("system", "iteration_start", f"Iteration {self.iteration}")

        # 1. Worker describes plan
        self.tui.log("WORKER", "Describing implementation plan...", "green")
        raw_output, clean_output = self.worker.read_until_prompt(
            progress_callback=self._progress_callback,
            debug_mode=self.debug
        )

        if self.debug:
            self.tui.log("DEBUG", f"Worker raw output:\n{raw_output[:500]}", "dim")
        elif self.verbose:
            self.tui.log("WORKER", f"Raw output length: {len(raw_output)} chars", "dim")

        # Check if Worker entered plan mode (we don't want this)
        has_approval_menu = self.worker.detect_approval_menu(raw_output)

        # Extract plan - either from approval menu or from plain description
        if has_approval_menu:
            self.tui.log("SYSTEM", "⚠️  Worker created approval menu (will intercept)", "yellow")
            plan = self.worker.extract_plan(raw_output)
        else:
            # Worker described plan as plain text - extract it
            self.tui.log("SYSTEM", "✓ Worker described plan without menu", "cyan")
            plan = self._extract_plan_from_description(clean_output)

        if not plan:
            self.tui.log("SYSTEM", "Could not extract plan from output", "red")
            self.logger.log("system", "error", "Failed to extract plan", {"output": clean_output[:500]})
            # Treat this as completion
            return

        # Display plan preview
        plan_preview = plan[:500] + "..." if len(plan) > 500 else plan
        self.tui.log("WORKER", f"Proposed plan:\n{plan_preview}", "green")
        self.logger.log("worker", "plan", plan)

        # 2. Send to PM for review
        self.tui.log("PM", "Reviewing plan...", "yellow")
        pm_decision = self._get_pm_review(plan, clean_output)

        self.logger.log("pm", "decision", str(pm_decision))

        # 3. Execute based on decision
        self._execute_decision(pm_decision, has_approval_menu)

    def _get_pm_review(self, plan: str, context: str) -> Dict[str, str]:
        """
        Send plan to PM and get structured decision

        Args:
            plan: The plan text to review
            context: Full context from worker

        Returns:
            Decision dictionary with action, feedback, and menu_choice
        """

        review_request = f"""PLAN REVIEW REQUEST

The Worker has created the following implementation plan:

{plan}

Please review this plan and provide your decision:
- APPROVE_AUTO if the plan is excellent
- APPROVE_MANUAL if it needs step-by-step verification
- REJECT if fundamentally flawed
- REVISE if it needs specific improvements

Provide your decision and reasoning now."""

        self.pm.send_message(review_request)
        self.logger.log("pm", "review_request", review_request)

        # Read PM's response
        raw_response, clean_response = self.pm.read_until_prompt(
            timeout=120,
            progress_callback=self._progress_callback,
            debug_mode=self.debug
        )

        # Display PM response preview
        response_preview = clean_response[:300] + "..." if len(clean_response) > 300 else clean_response
        self.tui.log("PM", response_preview, "yellow")

        # Parse decision
        decision = OutputParser.parse_pm_decision(clean_response)

        return decision

    def _extract_plan_from_description(self, output: str) -> str:
        """
        Extract plan from Worker's plain text description

        Args:
            output: Worker's output text

        Returns:
            Extracted plan text or the full output if no clear plan structure
        """
        # Look for numbered lists which indicate a plan
        import re
        lines = output.split('\n')
        plan_lines = []
        in_plan = False

        for line in lines:
            # Check if line starts with a number (plan step)
            if re.match(r'^\s*\d+[\.\)]\s+', line):
                in_plan = True
                plan_lines.append(line)
            elif in_plan and line.strip():
                # Continue collecting plan lines
                plan_lines.append(line)
            elif in_plan and not line.strip():
                # Empty line might end plan
                break

        if plan_lines:
            return '\n'.join(plan_lines)

        # If no numbered plan found, return the whole output
        return output.strip()

    def _execute_decision(self, decision: Dict[str, str], has_approval_menu: bool):
        """
        Execute PM's decision by sending appropriate instruction to Worker

        Args:
            decision: Decision dictionary from PM review
            has_approval_menu: Whether Worker showed an approval menu
        """

        action = decision['action']

        if action == 'APPROVE_AUTO':
            self.tui.log("PM", "✅ APPROVED (auto-execute)", "yellow")

            if has_approval_menu:
                # Worker is waiting at approval menu - select option 2
                self.tui.log("SYSTEM", "→ Sending menu choice '2' (auto-execute) to Worker", "cyan")
                self.worker.send_menu_choice('2')
            else:
                # Worker is waiting for instruction - tell it to execute
                self.tui.log("SYSTEM", "→ Instructing Worker to execute automatically", "cyan")
                self.worker.send_message("EXECUTE_AUTO - The PM has approved your plan. Please execute all steps automatically.")

            # Read execution output
            self.tui.log("WORKER", "Executing plan...", "green")
            raw_output, clean_output = self.worker.read_until_prompt(
                timeout=600,
                progress_callback=self._progress_callback,
                debug_mode=self.debug
            )

            completion_preview = clean_output[:200] + "..." if len(clean_output) > 200 else clean_output
            self.tui.log("WORKER", f"Completed: {completion_preview}", "green")
            self.logger.log("worker", "execution_complete", clean_output)

        elif action == 'APPROVE_MANUAL':
            self.tui.log("PM", "✅ APPROVED (manual steps)", "yellow")

            if has_approval_menu:
                # Worker is waiting at approval menu - select option 1
                self.tui.log("SYSTEM", "→ Sending menu choice '1' (manual steps) to Worker", "cyan")
                self.worker.send_menu_choice('1')
            else:
                # Worker is waiting for instruction - tell it to execute with manual approval
                self.tui.log("SYSTEM", "→ Instructing Worker to execute with manual approval", "cyan")
                self.worker.send_message("EXECUTE_MANUAL - The PM has approved your plan. Please execute step-by-step, asking for approval after each step.")

            # Handle step-by-step execution
            self._handle_manual_execution()

        elif action == 'REJECT':
            feedback_preview = decision['feedback'][:100] + "..." if len(decision['feedback']) > 100 else decision['feedback']
            self.tui.log("PM", f"❌ REJECTED: {feedback_preview}", "red")

            if has_approval_menu:
                # Worker is waiting at approval menu - select option 3
                self.tui.log("SYSTEM", "→ Sending menu choice '3' (reject) to Worker", "cyan")
                self.worker.send_menu_choice('3')
            else:
                # Worker is waiting for instruction - tell it plan was rejected
                self.tui.log("SYSTEM", "→ Notifying Worker of rejection", "cyan")
                self.worker.send_message(f"REJECTED - The PM has rejected your plan. Reason: {decision['feedback']}")

            self.logger.log("worker", "plan_rejected", decision['feedback'])
            # Worker will stop

        elif action == 'REVISE':
            self.tui.log("PM", "🔄 REVISION REQUESTED", "yellow")

            # Send detailed feedback regardless of menu state
            if has_approval_menu:
                self.tui.log("SYSTEM", "→ Sending revision feedback to Worker (bypassing menu)", "cyan")
            else:
                self.tui.log("SYSTEM", "→ Sending revision request to Worker", "cyan")

            revision_msg = f"REVISE - The PM requests revisions:\n\n{decision['feedback']}\n\nPlease create a revised plan addressing this feedback."
            self.worker.send_message(revision_msg)
            self.logger.log("worker", "revision_request", revision_msg)

    def _handle_manual_execution(self):
        """Handle step-by-step execution with PM oversight"""

        # Worker will execute one step at a time and ask for approval
        # For now, auto-approve each step (can be enhanced later)

        step = 1
        while True:
            try:
                # Wait for step completion or next approval request
                raw_output, clean_output = self.worker.read_until_prompt(timeout=120)

                # Check if asking for next step approval
                if 'continue' in clean_output.lower() or 'proceed' in clean_output.lower():
                    self.tui.log("WORKER", f"Step {step} complete, continuing...", "green")
                    self.worker.send_message('y')  # Continue to next step
                    step += 1
                else:
                    # Finished all steps
                    self.tui.log("WORKER", "All steps completed", "green")
                    self.logger.log("worker", "manual_execution_complete", clean_output)
                    break

            except TimeoutError:
                self.tui.log("SYSTEM", "Manual execution timeout", "red")
                self.logger.log("system", "timeout", "Manual execution timeout")
                break

    def shutdown(self):
        """Clean shutdown of both agents"""
        self.tui.log("SYSTEM", "Shutting down...", "cyan")
        self.logger.log("system", "shutdown", "Orchestrator shutting down")

        self.pm.shutdown()
        self.worker.shutdown()
        self.logger.close()
