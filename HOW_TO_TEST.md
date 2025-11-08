# How to Test: Dual-Claude Orchestrator

## Your Question Answered

> "I cannot see further progress, how can I tell if it is actually working?"

**Answer:** Use the new monitoring and debugging tools!

---

## Quick Start: Test It Right Now

### Option 1: Simple Test Script (Easiest)

```bash
./test_simple.sh
```

This runs a 2-minute test with a very simple goal and tells you if it worked.

**What it does:**
- Runs: `dual-claude "create a file called hello.txt containing the text 'Hello World'"`
- Times out after 2 minutes if hung
- Checks if the file was actually created
- Reports success/failure

---

### Option 2: Real-Time Monitor (Best Visibility)

Open **TWO terminals**:

**Terminal 1:**
```bash
python monitor.py
```

**Terminal 2:**
```bash
dual-claude "create a file test.txt with 'Hello from dual-claude'" --verbose
```

**What you'll see in Terminal 1:**
```
🤖 Dual-Claude Progress Monitor
Watching: conversation.jsonl

15:30:05 [SYSTEM] Starting PM Claude...
15:30:08 [SYSTEM] Starting Worker Claude...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
15:30:15 [SYSTEM] ━━━ Iteration 1 ━━━
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

15:30:17 [WORKER] 📋 Plan:
  1. Create test.txt
  2. Write content 'Hello from dual-claude'

15:30:26 [PM] 🎯 Decision: APPROVE_AUTO - Simple task, looks good

15:30:27 [WORKER] Executing plan...
15:30:35 [WORKER] Completed: ✓ Created test.txt successfully

15:30:36 [SYSTEM] Orchestrator shutting down
```

**How to tell if it's working:**
- ✅ New messages every 5-60 seconds = Working
- ⏳ "Still waiting..." every 10 seconds = Working (just slow)
- ⚠️ "No activity for 60s" = Likely hung
- ❌ No messages for >60 seconds = Definitely hung

---

### Option 3: Just Watch the Log

```bash
# In one terminal
dual-claude "your goal here" --verbose

# In another terminal
tail -f conversation.jsonl | jq -r '"\(.timestamp | .[11:19]) [\(.speaker | ascii_upcase)] \(.content | .[0:80])"'
```

---

## What to Expect

### Timeline for Simple Task ("create a file"):

| Time | What's Happening | What You See |
|------|------------------|--------------|
| 0s | System starts | "Starting PM Claude..." |
| 3s | Both instances ready | "Starting Worker Claude..." |
| 5s | Iteration 1 begins | "━━━ Iteration 1 ━━━" |
| 10s | Worker creates plan | "Describing implementation plan..." |
| 15s | Worker outputs plan | "Proposed plan: 1. Create file..." |
| 17s | PM reviews | "Reviewing plan..." |
| 25s | PM decides | "✅ APPROVED (auto-execute)" |
| 27s | Worker executes | "Executing plan..." |
| 35s | Worker completes | "Completed: ✓ Created file..." |
| 36s | Shutdown | "Orchestrator shutting down" |

**Total: ~35 seconds for a simple task**

### Timeline for Complex Task ("build a web app"):

| Time | What's Happening |
|------|------------------|
| 0-30s | System start + Iteration 1 plan |
| 30s-1m | PM reviews complex plan |
| 1m-5m | Worker executes (creates files, installs deps) |
| 5m | Iteration 2 begins |
| ... | Repeats until complete or max iterations |

**Total: 5-30 minutes depending on complexity**

---

## Debugging Tools

### 1. Progress Monitor (`monitor.py`)
**Use when:** You want real-time visibility

**Shows:**
- Every message between PM and Worker
- Color-coded by speaker
- Warnings for hangs
- Timestamps

```bash
python monitor.py --log-file conversation.jsonl
```

### 2. Debug Flag (`--debug`)
**Use when:** System is hanging and you need to see raw output

**Shows:**
- Raw subprocess communication
- Exact output from Claude instances
- Every readline() call

⚠️ **Very verbose!**

```bash
dual-claude "your goal" --debug
```

### 3. Verbose Flag (`--verbose`)
**Use when:** You want more info but not everything

**Shows:**
- Output lengths
- Plan extraction details
- Decision parsing

```bash
dual-claude "your goal" --verbose
```

### 4. Test Script (`test_simple.sh`)
**Use when:** You want to quickly verify end-to-end

**Does:**
- Runs simple test with 2-minute timeout
- Checks if output file was created
- Reports success/failure

```bash
./test_simple.sh
```

---

## Common Scenarios

### ✅ Scenario 1: It's Working!

**You see:**
```
15:30:17 [WORKER] Describing implementation plan...
15:30:25 [WORKER] Proposed plan: ...
15:30:27 [PM] Reviewing plan...
15:30:35 [PM] ✅ APPROVED (auto-execute)
15:30:36 [WORKER] Executing plan...
⏳ Still waiting for Worker... (10s elapsed, 590s remaining)
⏳ Still waiting for Worker... (20s elapsed, 580s remaining)
15:31:05 [WORKER] Completed: ...
```

**What this means:**
- Worker described a plan ✅
- PM reviewed and approved ✅
- Worker is executing (showing heartbeats) ✅
- Worker completed ✅

**Action:** Wait patiently, it's working!

---

### ❌ Scenario 2: Hung After "Iteration 1"

**You see:**
```
15:30:05 [SYSTEM] Starting PM Claude...
15:30:08 [SYSTEM] Starting Worker Claude...
15:30:15 [SYSTEM] ━━━ Iteration 1 ━━━
15:30:17 [WORKER] Describing implementation plan...
[SILENCE FOR >60 SECONDS]
```

**What this means:**
- Worker never described a plan
- Likely stuck waiting for something

**Action:**
```bash
# Check if Claude Code is actually running
ps aux | grep claude | grep -v grep

# If processes exist, try with debug
pkill -f "claude code"
dual-claude "your goal" --debug

# If no processes, Claude Code failed to start
claude code  # test manually
```

See [DEBUGGING.md](DEBUGGING.md) for more details.

---

### ⚠️ Scenario 3: Long Wait (>1 minute) But Still Heartbeats

**You see:**
```
15:30:36 [WORKER] Executing plan...
⏳ Still waiting for Worker... (10s elapsed, 590s remaining)
⏳ Still waiting for Worker... (20s elapsed, 580s remaining)
⏳ Still waiting for Worker... (30s elapsed, 570s remaining)
⏳ Still waiting for Worker... (60s elapsed, 540s remaining)
[CONTINUES...]
```

**What this means:**
- Worker is actually executing the plan
- Just taking a long time (complex task)

**Action:** Be patient! Heartbeats mean it's working.

---

### ❌ Scenario 4: Timeout Error

**You see:**
```
[ERROR] ❌ Worker did not produce prompt within 300s. Elapsed: 300s. Last output:
...
```

**What this means:**
- Worker took too long or got stuck
- Exceeded timeout (5 minutes default)

**Action:**
```bash
# For complex tasks, increase timeout in config
# Edit dual_claude/config.py:
# 'worker_timeout': 1200,  # 20 minutes instead of 10
```

---

## Verification Checklist

After a run, verify it actually worked:

### ✅ Check 1: Files Created

```bash
ls -la dual-claude-worker/
```

**Should see:** Files related to your goal

**If empty:** Nothing was executed (plan approved but not run, or plan rejected)

### ✅ Check 2: Log Complete

```bash
wc -l conversation.jsonl
```

**Should see:** At least 4-5 lines (startup, iteration, plan, decision, shutdown)

**If <3 lines:** System hung early

### ✅ Check 3: Final Entry is Shutdown

```bash
tail -1 conversation.jsonl | jq .type
```

**Should see:** `"shutdown"`

**If not:** System didn't complete cleanly

### ✅ Check 4: No Error Events

```bash
cat conversation.jsonl | jq 'select(.type=="error")'
```

**Should see:** (nothing)

**If errors shown:** Check what went wrong

---

## Running Your First Real Test

### Step 1: Clean Slate

```bash
rm -f conversation.jsonl
rm -rf dual-claude-pm dual-claude-worker
```

### Step 2: Start Monitor

**Terminal 1:**
```bash
python monitor.py
```

### Step 3: Run Simple Test

**Terminal 2:**
```bash
dual-claude "create a Python script hello.py that prints 'Hello World'" --verbose
```

### Step 4: Watch Terminal 1

You should see messages flowing every 5-30 seconds.

### Step 5: Verify Output

```bash
cat dual-claude-worker/hello.py
python dual-claude-worker/hello.py
```

**Expected:** Prints "Hello World"

---

## Troubleshooting

If it's not working, see [DEBUGGING.md](DEBUGGING.md) for:
- Common hang points
- How to diagnose issues
- How to collect debug info
- Manual recovery steps

---

## Summary

**To tell if it's working:**

1. ✅ **Run monitor.py** - See messages flowing
2. ✅ **Look for heartbeats** - "Still waiting..." every 10s means it's working
3. ✅ **Check for files** - Look in dual-claude-worker/
4. ✅ **Check log growth** - conversation.jsonl should keep growing

**If silent for >60 seconds:** It's hung, see DEBUGGING.md

**If heartbeats every 10s:** It's working, be patient!

---

## Next Steps

Once you confirm it works with a simple task:

1. Try increasingly complex goals
2. Use monitor.py to observe the PM ↔ Worker collaboration
3. Check generated code quality in dual-claude-worker/
4. Experiment with different max-iterations settings
5. Share your success! 🎉
