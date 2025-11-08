# Debugging Guide: How to Tell If It's Working

## Quick Check: Is It Actually Running?

### Method 1: Real-Time Monitor (Recommended)

Open **two terminals**:

**Terminal 1 - Run the monitor:**
```bash
python monitor.py
```

**Terminal 2 - Run the orchestrator:**
```bash
dual-claude "create a file hello.txt with 'Hello World'" --verbose
```

The monitor will show you:
- ✅ Every message between PM and Worker
- ⏳ Heartbeat messages (every 10s if waiting)
- ⚠️ Warning if no activity for >60s
- ❌ Error messages with context

### Method 2: Watch the Log File

```bash
# In one terminal
dual-claude "your goal" --verbose

# In another terminal
tail -f conversation.jsonl | jq -r '"\(.timestamp) [\(.speaker)] \(.content | .[0:80])"'
```

### Method 3: Simple Test Script

```bash
./test_simple.sh
```

This runs a 2-minute test with a very simple goal and reports success/failure.

---

## Common Hang Points

### 🔴 Hang 1: Worker Never Responds (Most Common)

**Symptom:**
```
15:30:05 [SYSTEM] Starting PM Claude...
15:30:08 [SYSTEM] Starting Worker Claude...
15:30:15 [SYSTEM] ━━━ Iteration 1 ━━━
15:30:17 [WORKER] Describing implementation plan...
[NOTHING HAPPENS FOR MINUTES]
```

**Diagnosis:**
```bash
# Check if Worker subprocess is even running
ps aux | grep claude | grep -v grep
```

**Possible Causes:**
1. Claude Code CLI not properly installed
2. Worker is waiting for human input instead of describing plan
3. Worker encountered an error and is stuck
4. Subprocess failed to start

**Fix:**
```bash
# Test Claude Code manually first
claude code

# If that works, try with debug mode
dual-claude "your goal" --debug
```

### 🔴 Hang 2: PM Never Responds

**Symptom:**
```
15:30:25 [WORKER] Proposed plan:
1. Create hello.txt
...
15:30:26 [PM] Reviewing plan...
[NOTHING HAPPENS]
```

**Diagnosis:**
- Worker created a plan
- PM received it
- PM is not responding

**Possible Causes:**
1. PM prompt is unclear
2. PM is stuck in a loop
3. PM subprocess crashed

**Fix:**
```bash
# Check PM subprocess
ps aux | grep -i claude

# Run with debug to see PM's raw output
dual-claude "your goal" --debug
```

### 🔴 Hang 3: Execution Never Completes

**Symptom:**
```
15:30:35 [PM] ✅ APPROVED (auto-execute)
15:30:35 [SYSTEM] → Instructing Worker to execute automatically
15:30:36 [WORKER] Executing plan...
[WAITS FOREVER]
```

**Diagnosis:**
- PM approved
- Worker is executing
- Never finishes

**Possible Causes:**
1. Worker is actually working (be patient!)
2. Worker encountered an error mid-execution
3. Worker is waiting for user input (shouldn't happen)

**Fix:**
- Wait for heartbeat messages: `⏳ Still waiting for Worker... (30s elapsed, 570s remaining)`
- If >5 minutes with complex task, probably working
- If simple task >1 minute, likely hung

---

## Debugging Flags

### --verbose
Shows additional information:
- Output lengths
- Plan extraction details
- Decision parsing

```bash
dual-claude "your goal" --verbose
```

### --debug
Shows EVERYTHING:
- Raw subprocess output
- Every readline() call
- Full Worker and PM responses

⚠️ **Very verbose!** Use only when troubleshooting.

```bash
dual-claude "your goal" --debug
```

### --max-iterations
Limit iterations to prevent runaway loops:

```bash
dual-claude "your goal" --max-iterations 3
```

---

## Understanding the Conversation Log

Each line in `conversation.jsonl`:

```json
{
  "timestamp": "2025-11-07T15:30:35.123456",
  "speaker": "pm|worker|system",
  "type": "startup|plan|decision|execution|error|progress",
  "content": "...",
  "metadata": {}
}
```

### Key Event Types

| Type | Meaning | Good/Bad |
|------|---------|----------|
| `startup` | Claude instance started | ✅ Normal |
| `iteration_start` | New iteration beginning | ✅ Normal |
| `plan` | Worker described a plan | ✅ Normal |
| `review_request` | PM was asked to review | ✅ Normal |
| `decision` | PM made a decision | ✅ Normal |
| `execution_complete` | Worker finished executing | ✅ Normal |
| `progress` | Heartbeat during long wait | ⚠️ Long operation |
| `timeout` | Something timed out | ❌ Problem |
| `error` | An error occurred | ❌ Problem |
| `shutdown` | System shutting down | ✅ Normal end |

### Healthy Log Sequence

```jsonl
{"type": "startup", "speaker": "system", "content": "Starting PM Claude"}
{"type": "startup", "speaker": "system", "content": "Starting Worker Claude"}
{"type": "iteration_start", "speaker": "system", "content": "Iteration 1"}
{"type": "plan", "speaker": "worker", "content": "1. Create file..."}
{"type": "review_request", "speaker": "pm", ...}
{"type": "decision", "speaker": "pm", "content": "APPROVE_AUTO - ..."}
{"type": "execution_complete", "speaker": "worker", ...}
{"type": "iteration_start", "speaker": "system", "content": "Iteration 2"}
...
{"type": "shutdown", "speaker": "system", ...}
```

### Unhealthy Log Sequence (Hanging)

```jsonl
{"type": "startup", "speaker": "system", "content": "Starting PM Claude"}
{"type": "startup", "speaker": "system", "content": "Starting Worker Claude"}
{"type": "iteration_start", "speaker": "system", "content": "Iteration 1"}
[NOTHING MORE]
```

**This means:** Worker never created a plan

---

## Manual Inspection

### Check Working Directories

```bash
# See if any code was created
ls -la dual-claude-worker/

# See if PM did anything
ls -la dual-claude-pm/
```

If `dual-claude-worker/` is empty after several minutes, nothing has been executed yet.

### Check Running Processes

```bash
# See if Claude subprocesses are running
ps aux | grep claude | grep -v grep

# You should see something like:
# dleer.ious  12345  ... claude code
# dleer.ious  12346  ... claude code
```

If you see no Claude processes, they crashed or failed to start.

### Manual Claude Code Test

```bash
# Test if Claude Code works at all
cd dual-claude-worker
claude code
# Type: "create a file test.txt with 'test'"
# See if it works
```

If this doesn't work, Claude Code CLI has an issue independent of the orchestrator.

---

## Force Recovery

### Kill Hanging Processes

```bash
# Find Claude processes
ps aux | grep claude | grep -v grep

# Kill them
pkill -f "claude code"
```

### Clean State

```bash
# Remove working directories
rm -rf dual-claude-pm dual-claude-worker

# Remove log
rm conversation.jsonl

# Start fresh
dual-claude "your goal" --verbose
```

---

## Getting Help

### Collect Debug Info

When asking for help, provide:

1. **Command you ran:**
   ```
   dual-claude "build me a calendar app" --verbose
   ```

2. **Last 20 lines of log:**
   ```bash
   tail -20 conversation.jsonl
   ```

3. **System info:**
   ```bash
   python3 --version
   which claude
   claude --version  # if available
   ```

4. **Process status:**
   ```bash
   ps aux | grep claude | grep -v grep
   ```

---

## Expected Behavior

### First Iteration (Fast: <30 seconds)
1. Worker describes plan (~5-10s)
2. PM reviews plan (~5-10s)
3. PM makes decision (~2s)
4. Worker receives decision (~1s)

### Execution (Variable: 10s - 10 minutes)
- Simple task (create 1 file): 10-30 seconds
- Medium task (create project structure): 1-3 minutes
- Complex task (full app with tests): 5-10 minutes

### Heartbeat Messages
If you see `⏳ Still waiting for Worker... (30s elapsed, 570s remaining)` every 10 seconds, **the system is working**, just slow.

If you see NO messages for >60 seconds after "Iteration 1", **the system is hung**.

---

## FAQ

### Q: How do I know if it's working vs. hung?

**A:** Look for heartbeat messages every 10 seconds. If you see them, it's working. If silent for >60s, it's hung.

### Q: How long should a simple task take?

**A:** Creating a single file: ~30 seconds total (plan + execute)

### Q: The monitor says "No activity for 60s"

**A:** System is likely hung. Check `conversation.jsonl` last entry to see where it stopped.

### Q: Can I interrupt safely?

**A:** Yes! Press `Ctrl+C` once for graceful shutdown, twice to force kill.

### Q: What if Worker keeps creating approval menus?

**A:** This is okay! You should see: `⚠️ Worker created approval menu (will intercept)`. The orchestrator handles it automatically.

### Q: PM keeps rejecting plans

**A:** Make your goal more specific. Instead of "build an app", try "create a Python script that prints 'Hello World'".

---

## Success Indicators

✅ **Working Correctly:**
- New log entries every 5-60 seconds
- Heartbeat messages if waiting
- Files appearing in `dual-claude-worker/`
- Progress through iterations

❌ **Hung:**
- No log entries for >60 seconds
- No heartbeat messages
- No process activity (check with `ps`)
- Empty working directories after >5 minutes

---

## Next Steps After Fixing

Once you confirm it's working:

1. Try the simple test: `./test_simple.sh`
2. Try a slightly more complex goal
3. Monitor with `monitor.py` to see the workflow
4. Check the generated code in `dual-claude-worker/`

Remember: **The first run might be slow** as Claude instances initialize. Subsequent runs should be faster.
