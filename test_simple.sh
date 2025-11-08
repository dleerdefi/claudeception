#!/bin/bash
#
# Simple end-to-end test for Dual-Claude Orchestrator
# Tests with a very simple goal that should complete quickly
#

echo "=========================================="
echo "Dual-Claude Orchestrator - Simple Test"
echo "=========================================="
echo ""

# Clean up from previous runs
echo "Cleaning up previous test artifacts..."
rm -f test-conversation.jsonl
rm -rf dual-claude-pm dual-claude-worker
echo ""

# Simple test goal
GOAL="create a file called hello.txt containing the text 'Hello World'"

echo "Test Goal: $GOAL"
echo "Max Iterations: 3"
echo "Timeout: 2 minutes"
echo ""

echo "Starting test run..."
echo "TIP: Open another terminal and run: python monitor.py --log-file test-conversation.jsonl"
echo ""

# Run with timeout to prevent hanging forever
timeout 120 python3 -m dual_claude.cli "$GOAL" \
    --log-file test-conversation.jsonl \
    --max-iterations 3 \
    --verbose

EXIT_CODE=$?

echo ""
echo "=========================================="
echo "Test Results"
echo "=========================================="

if [ $EXIT_CODE -eq 124 ]; then
    echo "❌ TIMEOUT: Test did not complete within 2 minutes"
    echo ""
    echo "Last few log entries:"
    tail -5 test-conversation.jsonl
    exit 1
elif [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Test completed successfully (exit code 0)"
    echo ""

    # Check if file was created
    if [ -f "dual-claude-worker/hello.txt" ]; then
        echo "✅ hello.txt was created!"
        echo "Contents:"
        cat dual-claude-worker/hello.txt
    else
        echo "⚠️  Test completed but hello.txt not found in dual-claude-worker/"
        echo "Files created:"
        ls -la dual-claude-worker/
    fi

    echo ""
    echo "Conversation log entries: $(wc -l < test-conversation.jsonl)"
    exit 0
else
    echo "❌ Test failed with exit code: $EXIT_CODE"
    echo ""
    echo "Last few log entries:"
    tail -10 test-conversation.jsonl | jq -r '"\(.timestamp) [\(.speaker)] \(.content | .[0:100])"' 2>/dev/null || tail -10 test-conversation.jsonl
    exit 1
fi
