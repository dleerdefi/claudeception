# Quick Reference Card

## One-Line Summary
**Two Claude Code instances collaborate autonomously: Worker proposes plans, PM approves them.**

---

## Installation
```bash
pip install -e .
```

---

## Basic Usage
```bash
dual-claude "your project goal here"
```

---

## The Flow

```
┌─────────────────────────────────────────────┐
│  1. You: "build me a calendar web app"      │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  2. Worker Claude: Creates implementation   │
│     plan with numbered steps                │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  3. Orchestrator: Extracts plan and sends   │
│     to PM for review                        │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  4. PM Claude: Reviews and decides:         │
│     ✅ APPROVE_AUTO    - Execute it all     │
│     ✅ APPROVE_MANUAL  - Step-by-step       │
│     ❌ REJECT          - Fundamentally bad  │
│     🔄 REVISE          - Needs changes      │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  5. Worker Claude: Executes (if approved)   │
│     or revises (if feedback given)          │
└─────────────────────────────────────────────┘
                    ↓
          Repeat until done!
```

---

## Command Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--verbose` | `-v` | Off | Show detailed output |
| `--log-file` | - | `conversation.jsonl` | Log file path |
| `--max-iterations` | - | `20` | Max plan-execute cycles |

---

## Examples

```bash
# Simple
dual-claude "create a todo app"

# Verbose mode
dual-claude "create a REST API" -v

# Custom settings
dual-claude "build a blog" --max-iterations 10 --log-file blog.jsonl
```

---

## File Output

```
your-directory/
├── dual-claude-worker/     ← Your actual code goes here
├── dual-claude-pm/         ← PM's workspace (usually empty)
└── conversation.jsonl      ← Full conversation log
```

---

## PM Decisions Explained

| Decision | Symbol | Meaning | What Happens |
|----------|--------|---------|--------------|
| APPROVE_AUTO | ✅ | Perfect plan | Worker executes all steps automatically |
| APPROVE_MANUAL | ✅ | Good but risky | Worker executes step-by-step |
| REJECT | ❌ | Fundamentally flawed | Worker stops, iteration ends |
| REVISE | 🔄 | Needs improvements | Worker gets feedback, creates new plan |

---

## Stopping the System

- `Ctrl+C` once: Graceful shutdown
- `Ctrl+C` twice: Force kill

---

## View Logs

```bash
# Pretty print entire log
cat conversation.jsonl | jq

# Just PM decisions
cat conversation.jsonl | jq 'select(.speaker=="pm" and .type=="decision")'

# Just Worker plans
cat conversation.jsonl | jq 'select(.speaker=="worker" and .type=="plan")'
```

---

## Good Project Goals

✅ **Clear and specific:**
- "Create a REST API for a todo app with JWT authentication"
- "Build a calculator web app using React"
- "Implement a Python script that scrapes weather data and emails daily reports"

❌ **Too vague:**
- "Make something cool"
- "Build a website"

❌ **Too complex:**
- "Refactor our entire production system"
- "Debug this 100k line codebase"

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Timeout errors | Increase timeout in `config.py` |
| Plans not detected | Check `conversation.jsonl` for raw output |
| Worker creates menus | Normal! Orchestrator intercepts them |
| PM keeps rejecting | Make goal more specific |

---

## Key Files

| File | Purpose |
|------|---------|
| `dual_claude/orchestrator.py` | Main coordination logic |
| `dual_claude/cli.py` | Command-line interface |
| `dual_claude/parser.py` | Plan extraction |
| `dual_claude/config.py` | Configuration & timeouts |
| `USAGE_GUIDE.md` | Detailed examples |

---

## What Makes This Special?

**Traditional Claude Code:**
```
You → Claude → You approve → Claude executes
```

**Dual-Claude Orchestrator:**
```
You → Worker Claude → PM Claude approves → Worker executes
      ↑_____________________________________|
                  (autonomous loop)
```

---

## Help

```bash
dual-claude --help
```

Full docs: [README.md](README.md) | [USAGE_GUIDE.md](USAGE_GUIDE.md)
