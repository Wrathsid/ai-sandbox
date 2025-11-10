#!/bin/bash
# Direct Docker job execution fallback
# Used when Kubernetes is not available

set -e

JOB_ID=${1:-"test-job"}
SCRIPT_FILE=${2:-"/dev/stdin"}
MEMORY_LIMIT=${3:-"256m"}
CPU_LIMIT=${4:-"0.5"}
TIMEOUT=${5:-"300"}

echo "=========================================="
echo "AI_Sandbox Direct Job Execution"
echo "=========================================="
echo "Job ID: $JOB_ID"
echo "Memory Limit: $MEMORY_LIMIT"
echo "CPU Limit: $CPU_LIMIT"
echo "Timeout: ${TIMEOUT}s"
echo "=========================================="
echo ""

# Create temp directory for job
JOB_DIR="/tmp/ai-sandbox-jobs/$JOB_ID"
mkdir -p "$JOB_DIR"

# Copy or read script
if [ "$SCRIPT_FILE" == "/dev/stdin" ]; then
    cat > "$JOB_DIR/script.sh"
else
    cp "$SCRIPT_FILE" "$JOB_DIR/script.sh"
fi

chmod +x "$JOB_DIR/script.sh"

# Create log file
LOG_FILE="$JOB_DIR/execution.log"

echo "Starting job execution..."
echo "Logs: $LOG_FILE"
echo ""

# Run in Docker with strict security constraints
docker run \
    --name "ai-sandbox-$JOB_ID" \
    --rm \
    --network none \
    --memory="$MEMORY_LIMIT" \
    --cpus="$CPU_LIMIT" \
    --security-opt no-new-privileges \
    --cap-drop ALL \
    --read-only \
    --user 1000:1000 \
    -v "$JOB_DIR:/workspace:ro" \
    -v "$JOB_DIR/output:/output:rw" \
    -w /workspace \
    python:3.11-slim \
    timeout "$TIMEOUT" bash /workspace/script.sh \
    > "$LOG_FILE" 2>&1

EXIT_CODE=$?

echo ""
echo "=========================================="
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Job completed successfully"
else
    echo "❌ Job failed with exit code: $EXIT_CODE"
fi
echo "=========================================="
echo ""
echo "Logs saved to: $LOG_FILE"
echo "Output directory: $JOB_DIR/output"
echo ""

# Display logs
echo "Last 20 lines of logs:"
tail -n 20 "$LOG_FILE"

exit $EXIT_CODE

