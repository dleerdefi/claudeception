"""CLI entry point for Dual-Claude Orchestrator"""

import argparse
import sys
from dual_claude.orchestrator import Orchestrator
from dual_claude.orchestrator_simple import OrchestratorSimple


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Dual-Claude Autonomous Development System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  dual-claude "Create a REST API for user management"
  dual-claude "Build a blog app" --verbose --log-file session.log
  dual-claude "Implement a calculator" --max-iterations 10
        """
    )

    parser.add_argument(
        "goal",
        help="High-level project goal for the dual-Claude system to accomplish"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging with detailed output"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode with raw subprocess output (very verbose)"
    )

    parser.add_argument(
        "--simple",
        action="store_true",
        help="Use simple mode with --print (non-interactive, more reliable)"
    )

    parser.add_argument(
        "--model",
        default="sonnet",
        help="Claude model to use: 'sonnet' (Sonnet 4.5, default), 'opus', or full model name"
    )

    parser.add_argument(
        "--project-dir",
        default=None,
        help="Directory to create the project in (default: auto-generated from goal)"
    )

    parser.add_argument(
        "--clean",
        action="store_true",
        help="Start with empty directory (removes existing files if project-dir exists)"
    )

    parser.add_argument(
        "--log-file",
        default="conversation.jsonl",
        help="Path to conversation log file (default: conversation.jsonl)"
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=20,
        help="Maximum number of plan-review-execute iterations (default: 20)"
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.goal.strip():
        parser.error("Goal cannot be empty")

    if args.max_iterations < 1:
        parser.error("Max iterations must be at least 1")

    # Print startup banner
    print("=" * 80)
    print("Dual-Claude Autonomous Development System")
    print("=" * 80)
    print()

    # Start orchestrator (choose simple or interactive mode)
    if args.simple:
        orchestrator = OrchestratorSimple(
            goal=args.goal,
            log_file=args.log_file,
            max_iterations=args.max_iterations,
            verbose=args.verbose or args.debug,
            model=args.model,
            debug=args.debug,
            project_dir=args.project_dir,
            clean=args.clean
        )
    else:
        orchestrator = Orchestrator(
            goal=args.goal,
            log_file=args.log_file,
            max_iterations=args.max_iterations,
            verbose=args.verbose or args.debug,
            debug=args.debug
        )

    try:
        orchestrator.run()
    except KeyboardInterrupt:
        print("\n\nReceived interrupt signal, shutting down...")
        orchestrator.shutdown()
        sys.exit(0)
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        orchestrator.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    main()
