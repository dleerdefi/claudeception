"""Simplified orchestration using --print mode"""

import time
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from dual_claude.claude_simple import ClaudeSimple
from dual_claude.logger import ConversationLogger
from dual_claude.tui import DualClaudeTUI
from dual_claude.parser import OutputParser
from dual_claude.tool_parser import ToolCallParser


class OrchestratorSimple:
    """Coordinates PM and Worker Claude instances using --print mode"""

    def __init__(self, goal: str, log_file: str, max_iterations: int, verbose: bool, model: str = "sonnet", debug: bool = False, project_dir: str = None, clean: bool = False):
        """
        Initialize the orchestrator

        Args:
            goal: High-level project goal
            log_file: Path to conversation log file
            max_iterations: Maximum number of plan iterations
            verbose: Enable verbose logging
            model: Claude model to use (default: "sonnet" for Sonnet 4.5)
            debug: Enable debug output
            project_dir: Custom project directory (default: auto-generated from goal)
            clean: Start with empty directory (removes existing files)
        """
        self.goal = goal
        self.log_file = log_file
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.model = model
        self.debug = debug

        # Create working directory for project
        # PM and Worker share the same directory so PM can review Worker's code
        if project_dir:
            self.worker_dir = Path(project_dir)
        else:
            # Auto-generate project directory from goal
            self.worker_dir = self._generate_project_dir(goal)

        # Clean directory if requested
        if clean and self.worker_dir.exists():
            shutil.rmtree(self.worker_dir)

        self.worker_dir.mkdir(exist_ok=True, parents=True)

        # Track rejection context for Worker learning
        self.last_rejection_reason: Optional[str] = None

        # Initialize components
        # PM: Read-only tools, works in same directory as Worker to review code
        # Worker: Full tools, creates the actual project
        self.pm = ClaudeSimple("PM", str(self.worker_dir), allowed_tools=["Read", "Glob", "Grep"])
        self.worker = ClaudeSimple("Worker", str(self.worker_dir), allowed_tools=None)  # All tools
        self.logger = ConversationLogger(log_file)
        self.tui: Optional[DualClaudeTUI] = None
        self.iteration = 0

        # Build the context prompts
        self.pm_context = self._build_pm_context()
        self.worker_context = self._build_worker_context()

    def _generate_project_dir(self, goal: str) -> Path:
        """
        Generate unique project directory from goal

        Args:
            goal: Project goal string

        Returns:
            Path object for project directory
        """
        # Sanitize goal for directory name
        safe_name = re.sub(r'[^\w\s-]', '', goal).strip().replace(' ', '-')[:40]

        # Add timestamp to prevent collisions
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return Path(f"./projects/{safe_name}_{timestamp}")

    def _build_pm_context(self) -> str:
        """Build PM role context"""
        return f"""You are a Senior Technical Architect and Project Manager.

PROJECT GOAL: {self.goal}

YOUR ROLE:
- Review implementation plans from the Worker
- Provide architectural guidance and code review
- Make decisions: APPROVE_AUTO, APPROVE_MANUAL, REJECT, or REVISE
- Ensure code quality, security, and best practices

DECISION FORMAT:
When reviewing a plan, respond with ONE of these decisions on the first line:

APPROVE_AUTO - Plan is excellent, execute all steps automatically
APPROVE_MANUAL - Plan is good but verify each step for safety
REJECT - Plan is fundamentally flawed, stop execution
REVISE - Plan needs specific improvements (provide detailed feedback)

Always explain your reasoning after the decision keyword."""

    def _build_worker_context(self) -> str:
        """Build Worker role context"""
        return f"""You are a Senior Software Engineer implementing a project.

PROJECT GOAL: {self.goal}

YOUR ROLE:
- Create detailed, step-by-step implementation plans
- Execute plans when approved
- Write high-quality code, tests, and documentation
- Report progress and results clearly

WORKFLOW:
1. When asked to create a plan, describe it as a numbered list
2. When asked to execute, perform the work and report results
3. Keep responses concise and focused"""

    def run(self):
        """Main orchestration loop"""

        # Initialize TUI
        self.tui = DualClaudeTUI(self.goal)

        try:
            self.tui.log("SYSTEM", "Starting Dual-Claude system with --print mode", "cyan")

            # Main loop
            while self.iteration < self.max_iterations:
                self.iteration += 1

                try:
                    should_continue = self._run_iteration()

                    # Check if iteration indicated completion
                    if should_continue is False:
                        self.tui.log("SYSTEM", "✅ Goal achieved!", "green")
                        break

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

            if self.iteration >= self.max_iterations:
                self.tui.log("SYSTEM", "Max iterations reached", "yellow")

        finally:
            self.shutdown()

    def _run_iteration(self) -> bool:
        """
        Run one full iteration of the orchestration loop

        Returns:
            True to continue iterating, False if goal is achieved
        """

        self.tui.log("SYSTEM", f"━━━ Iteration {self.iteration} ━━━", "white")
        self.logger.log("system", "iteration_start", f"Iteration {self.iteration}")

        # 1. Worker creates plan
        self.tui.log("WORKER", "Creating implementation plan...", "green")

        # Build worker prompt with rejection context if available
        if self.last_rejection_reason:
            worker_prompt = f"""PREVIOUS PLAN WAS REJECTED

PM's Rejection Reason:
{self.last_rejection_reason}

You MUST create a DIFFERENT plan that addresses the PM's concerns.

GOAL: {self.goal}

Provide a numbered list of implementation steps that:
1. Addresses the PM's feedback
2. Accomplishes the stated goal
3. Does NOT repeat the same mistakes

Your NEW plan:"""
        else:
            worker_prompt = f"""Create a detailed implementation plan to accomplish this goal:

GOAL: {self.goal}

You must respond with a numbered list of implementation steps. Do NOT ask questions. Do NOT say "I'll help you" - instead, IMMEDIATELY provide the plan.

Example format:
1. First step description
2. Second step description
3. Third step description

Now provide YOUR implementation plan for the goal above:"""

        worker_response, _ = self.worker.send_prompt(worker_prompt, timeout=120, model=self.model, debug=self.debug)

        plan_preview = worker_response[:500] + "..." if len(worker_response) > 500 else worker_response
        self.tui.log("WORKER", f"Plan:\n{plan_preview}", "green")
        self.logger.log("worker", "plan", worker_response)

        # 2. PM reviews plan
        self.tui.log("PM", "Reviewing plan...", "yellow")

        pm_prompt = f"""You are a Senior Technical Architect reviewing implementation plans for AUTONOMOUS EXECUTION.

PROJECT GOAL: {self.goal}

WORKER'S PROPOSED PLAN:
{worker_response}

YOUR REVIEW PROCESS:
1. First, check if any code files already exist (use Glob tool with pattern "**/*")
2. If files exist, use Read tool to examine the current codebase
3. Evaluate the proposed plan:
   - Does it make sense architecturally?
   - Will it accomplish the goal?
   - Are there any obvious security/safety concerns?
   - Does it build on existing code appropriately (if any exists)?

IMPORTANT CONTEXT ABOUT EXISTING FILES:
- The current goal is: "{self.goal}"
- If existing code is for a DIFFERENT project/goal, you may APPROVE a plan that replaces it
- Only REJECT if:
  * Plan won't achieve the stated goal
  * Plan has security/quality issues
  * Plan conflicts with the CURRENT goal (not a previous unrelated goal)

DECISION OPTIONS (respond with ONE as the FIRST WORD):

APPROVE_AUTO - Plan is sound and ready for automatic execution (PREFERRED for autonomous mode)
APPROVE_MANUAL - Plan needs step-by-step human verification (use sparingly, only for critical/risky changes)
REJECT - Plan is fundamentally flawed and should not be executed
REVISE - Plan needs improvements (provide specific feedback)

IMPORTANT: This system runs autonomously. Prefer APPROVE_AUTO for well-structured plans unless there are serious safety/security concerns. Minor imperfections can be fixed in future iterations.

If files exist, examine them first. Then provide your decision and reasoning.

Your review:"""

        pm_response, _ = self.pm.send_prompt(pm_prompt, timeout=120, model=self.model, debug=self.debug)

        pm_preview = pm_response[:300] + "..." if len(pm_response) > 300 else pm_response
        self.tui.log("PM", pm_preview, "yellow")
        self.logger.log("pm", "review", pm_response)

        # Parse decision
        decision = OutputParser.parse_pm_decision(pm_response)
        self.logger.log("pm", "decision", str(decision))

        # 3. Execute based on decision
        execution_occurred = self._execute_decision(decision, worker_response)

        # 4. Check if goal is complete (only if execution happened)
        if execution_occurred:
            return self._check_completion()

        # Continue iterating if no execution or not complete
        return True

    def _execute_decision(self, decision: dict, original_plan: str) -> bool:
        """
        Execute PM's decision

        Args:
            decision: Decision dictionary from PM review
            original_plan: The plan that was reviewed

        Returns:
            True if execution occurred, False otherwise
        """

        action = decision['action']

        if action == 'APPROVE_AUTO':
            self.tui.log("PM", "✅ APPROVED (executing)", "yellow")

            # Tell worker to execute the plan
            self.tui.log("WORKER", "Executing plan...", "green")

            execution_prompt = f"""Execute this approved implementation plan:

GOAL: {self.goal}

APPROVED PLAN:
{original_plan}

Execute ALL steps in this plan now. Create files, write code, run tests - do everything listed in the plan. Report what you did when complete.

Begin execution:"""

            # Define callback for real-time output
            def output_callback(line: str):
                tool_call = ToolCallParser.parse_line(line)

                if tool_call:
                    icon = ToolCallParser.get_tool_icon(tool_call['tool'])
                    desc = f": {tool_call['description']}" if tool_call['description'] else ""
                    self.tui.log("WORKER-TOOL", f"{icon} {tool_call['tool']}{desc}", "blue")
                elif line.strip():
                    # Show non-empty lines as regular output
                    self.tui.log("WORKER-OUT", line, "dim")

            # Use streaming execution for real-time visibility
            execution_response, _ = self.worker.send_prompt_streaming(
                execution_prompt,
                callback=output_callback,
                timeout=600,
                model=self.model
            )

            result_preview = execution_response[:200] + "..." if len(execution_response) > 200 else execution_response
            self.tui.log("WORKER", f"Completed: {result_preview}", "green")
            self.logger.log("worker", "execution_complete", execution_response)
            # Clear rejection context after successful execution
            self.last_rejection_reason = None
            return True  # Execution occurred

        elif action == 'APPROVE_MANUAL':
            self.tui.log("PM", "✅ APPROVED (executing with manual approval)", "yellow")

            # For now, execute the entire plan like APPROVE_AUTO
            # TODO: In the future, could execute step-by-step with confirmations
            self.tui.log("WORKER", "Executing plan...", "green")

            execution_prompt = f"""Execute this approved implementation plan:

GOAL: {self.goal}

APPROVED PLAN:
{original_plan}

Execute ALL steps in this plan now. Create files, write code, run tests - do everything listed in the plan. Report what you did when complete.

Begin execution:"""

            # Define callback for real-time output
            def output_callback(line: str):
                tool_call = ToolCallParser.parse_line(line)

                if tool_call:
                    icon = ToolCallParser.get_tool_icon(tool_call['tool'])
                    desc = f": {tool_call['description']}" if tool_call['description'] else ""
                    self.tui.log("WORKER-TOOL", f"{icon} {tool_call['tool']}{desc}", "blue")
                elif line.strip():
                    # Show non-empty lines as regular output
                    self.tui.log("WORKER-OUT", line, "dim")

            # Use streaming execution for real-time visibility
            execution_response, _ = self.worker.send_prompt_streaming(
                execution_prompt,
                callback=output_callback,
                timeout=600,
                model=self.model
            )

            result_preview = execution_response[:200] + "..." if len(execution_response) > 200 else execution_response
            self.tui.log("WORKER", f"Completed: {result_preview}", "green")
            self.logger.log("worker", "execution_complete", execution_response)
            # Clear rejection context after successful execution
            self.last_rejection_reason = None
            return True  # Execution occurred

        elif action == 'REJECT':
            self.tui.log("PM", f"❌ REJECTED: {decision['feedback'][:100]}", "red")
            self.logger.log("worker", "plan_rejected", decision['feedback'])
            # Save rejection reason for Worker to learn from
            self.last_rejection_reason = decision['feedback']
            return False  # No execution

        elif action == 'REVISE':
            self.tui.log("PM", "🔄 REVISION REQUESTED", "yellow")

            # Ask worker to revise
            revision_prompt = f"""Create a REVISED implementation plan based on this feedback:

GOAL: {self.goal}

ORIGINAL PLAN:
{original_plan}

PM FEEDBACK:
{decision['feedback']}

Provide a new numbered list of steps that addresses the feedback above. Do NOT ask questions - provide the revised plan immediately:"""

            revision_response, _ = self.worker.send_prompt(revision_prompt, timeout=120, model=self.model, debug=self.debug)

            self.tui.log("WORKER", f"Revised plan:\n{revision_response[:500]}", "green")
            self.logger.log("worker", "revised_plan", revision_response)
            return False  # No execution (just revision)

        return False  # Default: no execution

    def _check_completion(self) -> bool:
        """
        Check if the goal has been achieved

        Returns:
            True to continue iterating, False if goal is complete
        """
        self.tui.log("SYSTEM", "Checking if goal is complete...", "cyan")

        completion_prompt = f"""Review the current state of the project and determine if the goal has been achieved.

ORIGINAL GOAL: {self.goal}

Check the files you've created and work you've done. Has the goal been fully achieved?

Respond with ONLY ONE WORD as your first word:
- COMPLETE if the goal is fully achieved
- INCOMPLETE if more work is needed

Then explain your reasoning.

Your assessment:"""

        completion_response, _ = self.worker.send_prompt(completion_prompt, timeout=120, model=self.model, debug=self.debug)

        self.logger.log("worker", "completion_check", completion_response)

        # Check if Worker says COMPLETE
        if completion_response.strip().upper().startswith("COMPLETE"):
            self.tui.log("WORKER", "Goal is COMPLETE", "green")
            return False  # Stop iterating
        else:
            self.tui.log("WORKER", "Goal is INCOMPLETE, continuing...", "yellow")
            return True  # Continue iterating

    def shutdown(self):
        """Clean shutdown"""
        self.tui.log("SYSTEM", "Shutting down...", "cyan")
        self.logger.log("system", "shutdown", "Orchestrator shutting down")

        self.pm.shutdown()
        self.worker.shutdown()
        self.logger.close()
