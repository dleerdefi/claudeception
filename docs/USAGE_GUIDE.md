# Usage Guide: Dual-Claude Orchestrator

## How It Works - The Complete Flow

### Your Question Answered: Yes!

> "I input 'build me a calendar web app' and Claude Code A proposes plan, then Claude Code B approves plan, rinse and repeat until calendar web app is finished?"

**YES, exactly!** Here's the detailed flow:

---

## Step-by-Step Example

### 1. You Run the Command

```bash
dual-claude "build me a calendar web app"
```

### 2. System Initialization

The orchestrator:
- ✅ Creates two separate working directories:
  - `./dual-claude-worker/` - Where Worker Claude writes code
  - `./dual-claude-pm/` - Where PM Claude operates
- ✅ Spawns two independent Claude Code instances
- ✅ Gives them their roles:
  - **Worker Claude**: "You're a senior engineer, describe implementation plans"
  - **PM Claude**: "You're a technical architect, review plans and make decisions"

### 3. Iteration Loop Begins

#### **Iteration 1:**

**Worker Claude:**
```
I'll build a calendar web app. Here's my plan:

1. Set up a React project with Vite
2. Install date-fns for date handling
3. Create CalendarGrid component
4. Implement month navigation
5. Add event storage with localStorage
6. Style with Tailwind CSS
7. Write tests

[Waits for instruction...]
```

**Orchestrator:**
```
→ Extracting plan from Worker
→ Sending plan to PM for review...
```

**PM Claude:**
```
APPROVE_AUTO - This is a solid plan. React with Vite is modern and fast,
date-fns is lightweight, localStorage is appropriate for a simple calendar.
The steps are well-ordered and include testing. Approved for automatic execution.
```

**Orchestrator:**
```
✅ PM Decision: APPROVE_AUTO
→ Instructing Worker to execute automatically
```

**Worker Claude:**
```
Executing plan...

[Creates files, writes code, runs tests...]

✓ Created project structure
✓ Installed dependencies
✓ Built CalendarGrid component
✓ Implemented month navigation
✓ Added event handling
✓ Styled with Tailwind
✓ Tests passing (12/12)

Calendar web app basic version complete!
```

#### **Iteration 2:**

**Worker Claude:**
```
The basic calendar is done. Here's my next plan to enhance it:

1. Add recurring events functionality
2. Implement event categories with colors
3. Add export to .ics format
4. Create mobile-responsive design
5. Add keyboard navigation

[Waits for instruction...]
```

**Orchestrator:**
```
→ Sending plan to PM...
```

**PM Claude:**
```
REVISE - Good ideas, but let's refine:
- Recurring events are complex; start with simple repeat patterns
- Event categories are good
- .ics export is nice-to-have, but may be overkill
- Mobile responsive should have been in iteration 1
- Keyboard navigation is important for accessibility

Please revise: Focus on mobile responsive, event categories, and basic
recurring events (daily/weekly/monthly only). Skip .ics for now.
```

**Orchestrator:**
```
🔄 PM Decision: REVISE
→ Sending revision request to Worker
```

**Worker Claude:**
```
Understood! Here's my revised plan:

1. Make existing calendar mobile-responsive
2. Add event categories (work, personal, important) with color coding
3. Implement basic recurring events (daily/weekly/monthly)
4. Add keyboard shortcuts (arrow keys, Enter, Escape)

[Waits for instruction...]
```

**PM Claude:**
```
APPROVE_AUTO - Much better! This is focused and addresses the key issues.
Mobile responsive should have been included initially, good catch.
The scope is now manageable and provides real value.
```

**Worker Claude:**
```
Executing revised plan...

✓ Added responsive breakpoints
✓ Created category system
✓ Implemented recurring events
✓ Added keyboard navigation
✓ Updated tests (18/18 passing)

Enhanced calendar complete!
```

### 4. Process Continues

This **plan → review → execute** cycle repeats until:
- ✅ Calendar web app is fully functional
- ✅ PM determines no more work is needed
- ⏰ Max iterations reached (default: 20)
- ⛔ PM rejects a fundamentally flawed plan

---

## What You See in Your Terminal

```
════════════════════════════════════════════════════════════════════════════════
Dual-Claude Autonomous Development System
════════════════════════════════════════════════════════════════════════════════

🤖 Dual-Claude Autonomous Builder
Goal: build me a calendar web app

PM Claude: Reviews and approves plans
Worker Claude: Creates and executes plans
System: Orchestrator status

15:30:05 [SYSTEM] Starting PM Claude...
15:30:08 [SYSTEM] Starting Worker Claude...
15:30:15 [SYSTEM] ━━━ Iteration 1 ━━━
15:30:17 [WORKER] Describing implementation plan...
15:30:25 [SYSTEM] ✓ Worker described plan without menu
15:30:25 [WORKER] Proposed plan:
1. Set up a React project with Vite
2. Install date-fns for date handling
3. Create CalendarGrid component
...

15:30:26 [PM] Reviewing plan...
15:30:35 [PM] APPROVE_AUTO - This is a solid plan. React with Vite is modern...
15:30:35 [PM] ✅ APPROVED (auto-execute)
15:30:35 [SYSTEM] → Instructing Worker to execute automatically
15:30:36 [WORKER] Executing plan...
15:35:42 [WORKER] Completed: ✓ Created project structure...

15:35:45 [SYSTEM] ━━━ Iteration 2 ━━━
...
```

---

## PM Decision Types

The PM can make four types of decisions:

### ✅ APPROVE_AUTO
- **Meaning**: Plan is excellent, execute everything automatically
- **What happens**: Worker runs all steps without pausing
- **Use case**: Well-structured, safe plans

### ✅ APPROVE_MANUAL
- **Meaning**: Plan is good but needs verification at each step
- **What happens**: Worker executes step-by-step, orchestrator auto-approves each
- **Use case**: Plans that modify critical files or make risky changes

### ❌ REJECT
- **Meaning**: Plan is fundamentally flawed, stop execution
- **What happens**: Worker stops, iteration ends
- **Use case**: Security issues, wrong approach, or impossible tasks

### 🔄 REVISE
- **Meaning**: Plan needs specific improvements
- **What happens**: Worker receives feedback and creates a new plan
- **Use case**: Plan is on the right track but needs refinement

---

## File Organization

After running, you'll have:

```
your-project/
├── dual-claude-worker/        ← Worker's workspace (actual code goes here)
│   ├── package.json
│   ├── src/
│   │   ├── CalendarGrid.jsx
│   │   ├── App.jsx
│   │   └── ...
│   └── tests/
│
├── dual-claude-pm/            ← PM's workspace (empty, just for PM's process)
│
└── conversation.jsonl         ← Complete log of all interactions
```

**Your actual calendar web app will be in `dual-claude-worker/`**

---

## Command Options

```bash
# Basic usage
dual-claude "build me a calendar web app"

# Verbose mode (see detailed output)
dual-claude "build me a calendar web app" --verbose

# Custom log file
dual-claude "build me a calendar web app" --log-file my-calendar-session.jsonl

# Limit iterations
dual-claude "build me a calendar web app" --max-iterations 10

# Combine options
dual-claude "build me a calendar web app" -v --max-iterations 15
```

---

## What Makes This Different?

### Traditional Claude Code:
```
You: "Build a calendar app"
Claude: [Shows plan] "How would you like to proceed?"
You: [Approves]
Claude: [Executes]
```
👤 **You** make every decision

### Dual-Claude Orchestrator:
```
You: "Build a calendar app"
Worker Claude: [Describes plan]
PM Claude: [Reviews and approves]
Worker Claude: [Executes]
PM Claude: [Reviews next plan]
Worker Claude: [Executes]
...
```
🤖 **PM Claude** makes decisions **autonomously**

---

## When to Use This

### ✅ Good Use Cases:
- Multi-step projects with clear goals
- When you want to observe AI collaboration
- Learning how AI agents can work together
- Experimenting with autonomous development

### ⚠️ Not Ideal For:
- Quick one-off tasks (just use Claude Code directly)
- Projects requiring human judgment at every step
- Debugging existing complex codebases
- When you need fine-grained control

---

## Monitoring Progress

### Real-time: Watch the TUI
The terminal shows you exactly what both Claudes are doing

### Post-mortem: Check the logs
```bash
cat conversation.jsonl | jq
```

View all plans, decisions, and execution results

---

## Stopping the System

### Graceful Stop:
Press `Ctrl+C` - orchestrator shuts down both instances cleanly

### Force Stop:
Press `Ctrl+C` twice - kills all processes immediately

---

## Troubleshooting

### "Worker keeps creating approval menus"
- This is okay! The orchestrator intercepts them
- Look for `⚠️ Worker created approval menu (will intercept)` message
- Orchestrator handles it automatically

### "Plans not being extracted"
- Check `conversation.jsonl` to see raw output
- Worker might be using non-standard formatting
- May need to update plan extraction patterns

### "Timeout errors"
- Increase timeout in config.py:
  ```python
  'worker_timeout': 1200,  # 20 minutes instead of 10
  ```

### "PM keeps rejecting plans"
- Check if goal is too vague
- Try more specific goals: "Build a calendar web app with React, using functional components and hooks"

---

## Example Goals That Work Well

✅ **Good:**
- "Create a REST API for a todo app with authentication"
- "Build a calculator web app with React"
- "Implement a Python script that scrapes weather data"
- "Create a blog site with Next.js and Markdown support"

❌ **Too Vague:**
- "Make something cool"
- "Build a website"
- "Code please"

❌ **Too Complex for Autonomous:**
- "Refactor our entire microservices architecture"
- "Debug production issue in 50k line codebase"
- "Integrate with our custom internal APIs"

---

## Advanced: Reading the Logs

Each line in `conversation.jsonl`:

```json
{
  "timestamp": "2025-11-07T15:30:35.123456",
  "speaker": "pm",
  "type": "decision",
  "content": "APPROVE_AUTO - This plan...",
  "metadata": {}
}
```

Filter to see just PM decisions:
```bash
cat conversation.jsonl | jq 'select(.speaker=="pm" and .type=="decision")'
```

See all Worker plans:
```bash
cat conversation.jsonl | jq 'select(.speaker=="worker" and .type=="plan")'
```

---

## Summary

**You:** Provide the goal
**Worker Claude:** Proposes plans and executes approved work
**PM Claude:** Reviews plans and makes autonomous decisions
**Orchestrator:** Routes communication and manages the loop
**You:** Watch it happen (or check logs later)

The system keeps iterating until your calendar web app (or whatever you requested) is complete!
