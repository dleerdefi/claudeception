# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Dual-Claude Autonomous Development System** - Two Claude Code instances collaborate autonomously: a Worker proposes implementation plans, and a PM reviews/approves them without human intervention.

## Critical Commands

```bash
# Installation
pip install -e .

# Basic usage (IMPORTANT: Always use --simple mode, standard mode is broken)
dual-claude "build a calendar web app" --simple

# Start fresh (removes existing files in project directory)
dual-claude "your goal" --simple --clean

# With real-time monitoring (recommended for development)
# Terminal 1:
python monitor.py
# Terminal 2:
dual-claude "your goal" --simple --verbose

# Run tests
pytest tests/
./test_simple.sh
```

## Architecture: Two Execution Modes

### --simple Mode (WORKING - USE THIS)
- Uses `claude_simple.py` + `orchestrator_simple.py`
- Stateless: Each Claude Code call uses `--print` mode
- Command: `claude --print --model sonnet --dangerously-skip-permissions "prompt"`
- Each call is independent (no conversation history)
- Reliable but creates minimal projects

### Standard Mode (BROKEN - DO NOT USE)
- Uses `claude_interceptor.py` + `orchestrator.py`
- Stateful: Uses pexpect to maintain interactive sessions
- Pattern matching with `pexpect.expect()`
- Known issues with type concatenation and hanging
- Was experimental, never fully worked

## Critical Implementation Details

### The Command Structure Bug (SOLVED)

**WRONG:**
```python
cmd = ['claude', 'code', '--print', prompt]  # "code" is treated as an argument!
```

**CORRECT:**
```python
cmd = ['claude', '--print', prompt]  # Just 'claude', not 'claude code'
```

The word "code" is a command argument in Claude CLI, not part of the executable name. This was the breakthrough that made the system work.

### Tool Permissions Pattern

**Rules:**
1. Tools must be space-separated in a SINGLE argument
2. `--allowedTools` must come BEFORE `--dangerously-skip-permissions`

**Example:**
```python
# WRONG:
cmd.extend(['--allowedTools', 'Read', 'Glob', 'Grep'])  # Three separate args

# CORRECT:
cmd.extend(['--allowedTools', 'Read Glob Grep'])  # One space-separated arg
cmd.append('--dangerously-skip-permissions')
```

See [claude_simple.py:44-49](dual_claude/claude_simple.py#L44-49) for implementation.

### Dual-Claude Pattern: Shared Directory

**Key Insight:** PM and Worker must work in the SAME directory so PM can review actual code.

```python
# Both instances share worker_dir
self.pm = ClaudeSimple("PM", str(self.worker_dir),
                       allowed_tools=["Read", "Glob", "Grep"])  # Read-only
self.worker = ClaudeSimple("Worker", str(self.worker_dir),
                           allowed_tools=None)  # Full access
```

This allows PM to use `Glob` to find files and `Read` to examine code before approving plans.

### Project Isolation: Auto-Generated Directories

**Problem:** All projects were created in `dual-claude-worker/`, causing conflicts.

**Solution:** Auto-generate unique directories:

```python
def _generate_project_dir(self, goal: str) -> Path:
    # Sanitize goal: "build a spin wheel" → "build-a-spin-wheel"
    safe_name = re.sub(r'[^\w\s-]', '', goal).strip().replace(' ', '-')[:40]

    # Add timestamp to prevent collisions
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return Path(f"./projects/{safe_name}_{timestamp}")
```

Result: `./projects/build-a-spin-wheel_20251107_195135/`

See [orchestrator_simple.py:70-86](dual_claude/orchestrator_simple.py#L70-86).

### Rejection Learning: Context Tracking

**Problem:** Worker kept proposing same rejected plan (stateless in --print mode).

**Solution:** Track rejection context in orchestrator:

```python
class OrchestratorSimple:
    def __init__(self, ...):
        self.last_rejection_reason: Optional[str] = None

    def _run_iteration(self):
        # Include rejection context in Worker prompt
        if self.last_rejection_reason:
            worker_prompt = f"""PREVIOUS PLAN WAS REJECTED

PM's Rejection Reason:
{self.last_rejection_reason}

You MUST create a DIFFERENT plan that addresses the PM's concerns.
...
"""
```

When PM rejects, save the reason. Next iteration, Worker sees why and can adjust.

See [orchestrator_simple.py:54-55](dual_claude/orchestrator_simple.py#L54-55) and [orchestrator_simple.py:183-199](dual_claude/orchestrator_simple.py#L183-199).

### PM Override Logic: Replacing Unrelated Projects

**Problem:** PM rejected new projects because unrelated files existed in directory.

**Solution:** PM prompt explicitly allows replacing unrelated code:

```
IMPORTANT CONTEXT ABOUT EXISTING FILES:
- The current goal is: "{self.goal}"
- If existing code is for a DIFFERENT project/goal, you may APPROVE a plan that replaces it
- Only REJECT if:
  * Plan won't achieve the stated goal
  * Plan has security/quality issues
  * Plan conflicts with the CURRENT goal (not a previous unrelated goal)
```

See [orchestrator_simple.py:236-242](dual_claude/orchestrator_simple.py#L236-242).

## File Structure

```
dual_claude/
├── cli.py                      # Entry point, argument parsing
├── orchestrator_simple.py      # Main coordination (--simple mode) ✅
├── claude_simple.py            # Manages stateless --print calls ✅
├── orchestrator.py             # Legacy pexpect-based coordination ❌
├── claude_interceptor.py       # Legacy pexpect wrapper ❌
├── claude_interactive.py       # Experimental conversation mode (unused)
├── parser.py                   # Output parsing for plan extraction
├── logger.py                   # JSONL conversation logging
├── tui.py                      # Rich terminal UI
├── ansi_utils.py              # ANSI escape code utilities
└── config.py                   # Configuration constants

tests/                          # pytest test suite
monitor.py                      # Real-time log monitoring
test_simple.sh                 # Quick end-to-end test
```

## Key Workflows

### Adding a New CLI Flag

1. Add argument in [cli.py](dual_claude/cli.py)
2. Pass to `OrchestratorSimple.__init__()`
3. Store as instance variable
4. Use in orchestration logic

Example: The `--clean` flag implementation in [cli.py:57-61](dual_claude/cli.py#L57-61).

### Modifying PM/Worker Prompts

**PM Prompt:** [orchestrator_simple.py:220-255](dual_claude/orchestrator_simple.py#L220-255)
**Worker Prompt:** [orchestrator_simple.py:183-212](dual_claude/orchestrator_simple.py#L183-212)

Both use f-strings with `self.goal` and can reference existing code via tools.

### Debugging Infinite Loops

Use `monitor.py` to see real-time conversation:

```bash
python monitor.py --log-file conversation.jsonl
```

Check for patterns:
- PM rejecting same plan repeatedly → Missing rejection context
- Worker proposing same plan → Not receiving rejection feedback
- Files accumulating → Missing project isolation

## Testing Strategy

```bash
# Unit tests (parser, interceptor logic)
pytest tests/

# Integration test (full end-to-end)
./test_simple.sh

# Manual testing with monitoring
python monitor.py &
dual-claude "create test.txt with 'hello'" --simple --verbose
```

## Known Limitations

1. **Only --simple mode works** - Standard pexpect-based mode has unresolved issues
2. **Minimal project output** - --print mode creates basic files, not comprehensive projects with README/docs
3. **No /init support** - Can't use Claude Code's project scaffolding slash commands in --print mode
4. **Stateless Worker** - No conversation continuity between iterations
5. **Pattern matching fragility** - Decision parsing uses regex, may break if Claude's output format changes

## Future Enhancements

- Interactive mode for `/init` command support (see `claude_interactive.py`)
- Stricter completion checks (production-ready vs just working)
- Multi-iteration polish (README, docs, tests)
- Human override commands (`/pause`, `/inject`)
- Session persistence

## Common Pitfalls

1. **Don't use standard mode** - Only `--simple` works reliably
2. **Don't skip --dangerously-skip-permissions** - Required for autonomous operation
3. **Don't use subprocess.Popen for interactive TUIs** - Use pexpect if needed
4. **Don't forget project isolation** - Always specify or auto-generate project directories
5. **Check conversation.jsonl for debugging** - JSONL logs show exact PM/Worker exchange

## External Dependencies

- Python 3.10+
- `rich` >= 13.0.0 (terminal UI)
- `pytest` >= 7.0.0 (testing)
- Claude Code CLI installed and in PATH

## Documentation

- [README.md](README.md) - Project overview and installation
- [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - Command cheat sheet
- [HOW_TO_TEST.md](HOW_TO_TEST.md) - Testing and verification
- [DEBUGGING.md](DEBUGGING.md) - Troubleshooting guide
- [USAGE_GUIDE.md](USAGE_GUIDE.md) - Detailed usage examples
- [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) - Development history
