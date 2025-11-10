#!/bin/bash
# Job execution wrapper script
# Runs user tasks with safety constraints

set -e

# Configuration
MAX_RUNTIME=${MAX_RUNTIME:-300}
OUTPUT_DIR=${OUTPUT_DIR:-/workspace/output}
LOG_FILE=${LOG_FILE:-/workspace/execution.log}

# Ensure we're not running as root
if [ "$EUID" -eq 0 ]; then
    echo "ERROR: This script should not be run as root" >&2
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Log start
echo "========================================" | tee -a "$LOG_FILE"
echo "Job Execution Started: $(date)" | tee -a "$LOG_FILE"
echo "User: $(whoami) (UID: $UID)" | tee -a "$LOG_FILE"
echo "Working Directory: $(pwd)" | tee -a "$LOG_FILE"
echo "Max Runtime: ${MAX_RUNTIME}s" | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Execute task with timeout
if [ -f "/workspace/script.sh" ]; then
    echo "Executing user script..." | tee -a "$LOG_FILE"
    
    # Run with timeout
    if timeout "$MAX_RUNTIME" bash /workspace/script.sh >> "$LOG_FILE" 2>&1; then
        EXIT_CODE=0
        echo "" | tee -a "$LOG_FILE"
        echo "✅ Script execution successful" | tee -a "$LOG_FILE"
    else
        EXIT_CODE=$?
        echo "" | tee -a "$LOG_FILE"
        echo "❌ Script execution failed with exit code: $EXIT_CODE" | tee -a "$LOG_FILE"
        
        if [ $EXIT_CODE -eq 124 ]; then
            echo "ERROR: Execution timed out after ${MAX_RUNTIME}s" | tee -a "$LOG_FILE"
        fi
    fi
else
    echo "ERROR: Script file not found at /workspace/script.sh" | tee -a "$LOG_FILE"
    EXIT_CODE=1
fi

# Log completion
echo "" | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo "Job Execution Completed: $(date)" | tee -a "$LOG_FILE"
echo "Exit Code: $EXIT_CODE" | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"

# Exit with script exit code
exit $EXIT_CODE

