# Dual-Claude Autonomous Development System

**Two Claude Code agents collaborating autonomously to build software projects.**

A Python orchestration system where Claude Code acts as both Project Manager (reviewing plans) and Worker (writing code), eliminating the need for human approval at every step.

## Quick Start

```bash
# Install
pip install -e .

# Test it works
./test_simple.sh

# Run with real-time monitoring (recommended)
# Terminal 1:
python monitor.py

# Terminal 2:
dual-claude "build me a calendar web app" --verbose

# Or run directly
dual-claude "build me a calendar web app"
```

**📖 Important Documentation:**
- **[HOW_TO_TEST.md](HOW_TO_TEST.md)** ← Start here! Learn how to verify it's working
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - Command cheat sheet
- **[CLAUDE.md](CLAUDE.md)** - Developer guide for working on this codebase
- **[docs/USAGE_GUIDE.md](docs/USAGE_GUIDE.md)** - Complete usage examples
- **[docs/DEBUGGING.md](docs/DEBUGGING.md)** - Troubleshooting guide

**🗺️ Roadmap:**
- **[spec/HYBRID_MODE_ENHANCEMENT.md](spec/HYBRID_MODE_ENHANCEMENT.md)** - Planned enhancements for full Claude Code capabilities

## Overview

Instead of you approving every Claude Code plan, this system has **two Claude instances work together**:

- **Worker Claude**: Proposes implementation plans and writes code
- **PM Claude**: Reviews plans and autonomously decides whether to approve, reject, or request revisions
- **Orchestrator**: Routes communication between them and shows you real-time progress

The result: **Fully autonomous software development** where AI agents collaborate without human intervention.

## Architecture

```
┌─────────────────────────────────────────────────┐
│         Orchestrator (Main Controller)          │
│  • Spawns PM Claude subprocess                  │
│  • Spawns Worker Claude subprocess              │
│  • Manages communication routing                │
│  • Detects approval menus                       │
│  • Logs all interactions                        │
└─────────────────────────────────────────────────┘
         ↓                              ↓
┌──────────────────┐          ┌──────────────────┐
│  PM Claude       │          │  Worker Claude   │
│  Reviews plans   │←────────→│  Creates plans   │
│  Makes decisions │          │  Executes code   │
└──────────────────┘          └──────────────────┘
```

## Installation

### Prerequisites

- Python 3.10 or higher
- Claude Code CLI installed and configured

### Install from source

```bash
git clone <repository-url>
cd dual-claude-orchestrator
pip install -e .
```

## Usage

### Basic usage

```bash
# Use --simple mode (recommended, stable)
dual-claude "Create a REST API for user management" --simple

# Start fresh with clean directory
dual-claude "Build a todo app" --simple --clean
```

### With options

```bash
dual-claude "Build a blog app" --simple --verbose --log-file session.log --max-iterations 10
```

### Execution Modes

**`--simple`** (Recommended, Default)
- Uses `claude --print` for stateless, reliable execution
- Fast and predictable
- Creates comprehensive projects with proper structure
- Limited observability during execution

**Standard Mode** (Experimental)
- Uses interactive pexpect-based sessions
- Currently undergoing improvements
- Will support `/init`, MCP, and advanced features
- See [spec/HYBRID_MODE_ENHANCEMENT.md](spec/HYBRID_MODE_ENHANCEMENT.md) for planned enhancements

### Command-line options

- `goal` (required): High-level project goal
- `--simple`: Use simple mode with --print (recommended)
- `--clean`: Start with empty directory (removes existing files)
- `--verbose, -v`: Enable verbose logging with detailed output
- `--model`: Claude model to use (default: "sonnet" for Sonnet 4.5)
- `--project-dir`: Custom project directory (default: auto-generated)
- `--log-file`: Path to conversation log file (default: `conversation.jsonl`)
- `--max-iterations`: Maximum number of plan-review-execute iterations (default: 20)

## How It Works

1. **Initialization**: Orchestrator spawns two Claude Code instances in separate working directories
2. **Planning**: Worker Claude creates a detailed implementation plan
3. **Review**: PM Claude reviews the plan and makes a decision:
   - `APPROVE_AUTO`: Execute all steps automatically
   - `APPROVE_MANUAL`: Execute with step-by-step verification
   - `REJECT`: Stop execution (plan is flawed)
   - `REVISE`: Request improvements with specific feedback
4. **Execution**: Based on PM's decision, Worker executes the plan
5. **Iteration**: Process repeats until project is complete or max iterations reached

## Output

The system provides:

- **Real-time TUI**: Color-coded output showing both agents' activities
- **Conversation logs**: JSONL format with all interactions and timestamps
- **Error handling**: Graceful degradation with informative error messages

### Example session

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 Dual-Claude Autonomous Builder
Goal: Create a REST API for a blog...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

12:30:05 [SYSTEM] Starting PM Claude...
12:30:08 [SYSTEM] Starting Worker Claude...
12:30:15 [SYSTEM] ━━━ Iteration 1 ━━━
12:30:20 [WORKER] Creating implementation plan...
12:30:45 [WORKER] Proposed plan:
  1. Initialize Express.js project
  2. Set up PostgreSQL with Prisma
  3. Create authentication with JWT
  ...
12:30:50 [PM] Reviewing plan...
12:31:05 [PM] ✅ APPROVED (auto-execute)
12:31:10 [WORKER] Executing plan...
```

## Project Structure

```
dual-claude-orchestrator/
├── README.md
├── requirements.txt
├── setup.py
├── dual_claude/
│   ├── __init__.py
│   ├── cli.py                  # CLI entry point
│   ├── orchestrator.py         # Main coordination logic
│   ├── claude_interceptor.py   # Subprocess management
│   ├── ansi_utils.py          # ANSI code handling
│   ├── parser.py              # Output parsing
│   ├── logger.py              # Conversation logging
│   ├── tui.py                 # Terminal UI
│   └── config.py              # Configuration
├── tests/
│   ├── test_interceptor.py
│   ├── test_parser.py
│   └── test_orchestrator.py
└── examples/
    └── sample_session.log
```

## Testing

Run the test suite:

```bash
pytest tests/
```

Run with coverage:

```bash
pytest --cov=dual_claude tests/
```

## Configuration

Default configuration is defined in `dual_claude/config.py`:

```python
DEFAULT_CONFIG = {
    'max_iterations': 20,
    'worker_timeout': 600,  # 10 minutes
    'pm_timeout': 120,      # 2 minutes
    'log_file': 'conversation.jsonl',
    'pm_working_dir': './dual-claude-pm',
    'worker_working_dir': './dual-claude-worker',
    'verbose': False,
}
```

## Current Limitations

### --simple Mode
1. **No Real-time Observability**: Can't see tool calls during execution (600s silence)
2. **Stateless**: No memory between iterations
3. **No `/init` Command**: Can't use Claude Code's project scaffolding
4. **No MCP Access**: Can't integrate with external services
5. **No Web Search**: Limited to built-in knowledge

### Standard Mode (Experimental)
1. **Stability Issues**: Pattern matching can be fragile
2. **Command Bug Fixed**: Now uses `claude` instead of `claude code`
3. **Under Development**: See roadmap below for improvements

See [spec/HYBRID_MODE_ENHANCEMENT.md](spec/HYBRID_MODE_ENHANCEMENT.md) for detailed analysis and solutions.

## Roadmap

See **[spec/HYBRID_MODE_ENHANCEMENT.md](spec/HYBRID_MODE_ENHANCEMENT.md)** for comprehensive enhancement plan.

### Planned Enhancements

**Phase 1: Observability**
- [ ] Real-time streaming output for --simple mode
- [ ] Tool call visibility (see Read, Write, Bash commands as they happen)
- [ ] Progress indicators during execution

**Phase 2: Hybrid Mode**
- [ ] Use --print for planning, interactive for execution
- [ ] `/init` command support for comprehensive project scaffolding
- [ ] MCP server integration
- [ ] Web search capability

**Phase 3: Memory & Context**
- [ ] Session persistence across iterations
- [ ] Context files tracking previous work
- [ ] Automatic CLAUDE.md generation per project

**Phase 4: Advanced Features**
- [ ] Human override commands (`/pause`, `/inject`)
- [ ] Multiple Workers with one PM
- [ ] Cost tracking and optimization
- [ ] Multi-agent debate before decisions

## Contributing

Contributions are welcome! This project is in active development.

### Getting Started

1. Read [CLAUDE.md](CLAUDE.md) for codebase architecture and conventions
2. Check [spec/HYBRID_MODE_ENHANCEMENT.md](spec/HYBRID_MODE_ENHANCEMENT.md) for roadmap
3. Look for issues labeled `good-first-issue` or `help-wanted`

### Development Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes:
   - Add tests for new functionality
   - Update documentation as needed
   - Follow existing code style
4. Test your changes:
   ```bash
   pytest tests/
   ./test_simple.sh
   ```
5. Commit with clear messages
6. Push to your fork and submit a pull request

### Areas for Contribution

**High Priority:**
- Streaming output for observability (Phase 1)
- Hybrid mode implementation (Phase 2)
- Session context persistence (Phase 3)

**Testing & Documentation:**
- More comprehensive test coverage
- Usage examples and tutorials
- Video demos

**Bug Fixes:**
- Check GitHub issues
- Pattern matching improvements
- Error handling enhancements

### Code Style

- Follow PEP 8 for Python code
- Use type hints where appropriate
- Add docstrings for public functions
- Keep functions focused and testable

## License

MIT License - see LICENSE file for details

## Troubleshooting

### "Claude Code not found"

Ensure Claude Code CLI is installed and available in your PATH:

```bash
which claude
```

### "Timeout waiting for prompt"

Increase timeout values in config or use `--verbose` to see detailed output.

### "Failed to extract plan"

The system uses pattern matching to detect plans. If Worker Claude's output format changes, patterns in `config.py` may need updating.

## Support

For issues, questions, or contributions, please open an issue on GitHub.
