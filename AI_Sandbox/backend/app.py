"""
AI_Sandbox Backend - Flask Application
Main API server for the vulnerable code sandbox
"""

import os
import sys
import logging
import uuid
import traceback
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Import our modules
from ai_filter import (
    sanitize_prompt,
    validate_action,
    validate_script,
    classify_intent,
    get_filter_stats,
    AISafetyError,
)
from ai_client import synthesize_plan, validate_ai_response
from k8s_client import get_executor
from real_aws_executor import get_real_executor
from storage import get_storage_client
from db import get_db_client, SCHEMA_SQL
from security_scanner import SecurityScanner
from report_generator import generate_pdf_report
import threading

# Configure logging - Ensure output goes to stdout for Docker/K8s
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv(
    "FLASK_SECRET_KEY", "dev-secret-key-change-in-production"
)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max request size

# Enable CORS with more flexible origins
# Enable CORS with wildcard for debugging
CORS(app, resources={r"/*": {"origins": "*"}})

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per hour"],
    storage_uri="memory://",
)

# Initialize clients
storage_client = None
db_client = None
executor = None

print("=" * 80, flush=True)
print("STARTING CLIENT INITIALIZATION", flush=True)
print("=" * 80, flush=True)

try:
    logger.info("1. Attempting to initialize storage client...")
    storage_client = get_storage_client()

    if storage_client:
        logger.info("Storage client initialized successfully")
        print("   SUCCESS: Storage client initialized", flush=True)
    else:
        logger.warning("Storage client is None!")
        print("   WARNING: Storage client is None!", flush=True)

except Exception as e:
    logger.error(f"Storage client initialization failed: {e}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    logger.warning("Storage features will be disabled")
    storage_client = None

try:
    print("2. Attempting to initialize database client...", flush=True)
    db_client = get_db_client()
    print(f"   DB client result: {db_client}", flush=True)
    print(f"   DB client type: {type(db_client)}", flush=True)
    if db_client:
        print(
            f"   DB client has connection_pool: {hasattr(db_client, 'connection_pool')}",
            flush=True,
        )
        if hasattr(db_client, "connection_pool"):
            print(f"   connection_pool value: {db_client.connection_pool}", flush=True)
        logger.info("Database client initialized successfully")
        print("   SUCCESS: Database client initialized", flush=True)
    else:
        print("   WARNING: Database client is None!", flush=True)
except Exception as e:
    print(f"   ERROR initializing database: {e}", flush=True)
    logger.error(f"Database client initialization failed: {e}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    logger.warning("Database features will be disabled")
    db_client = None

try:
    print("3. Attempting to initialize executor...", flush=True)
    executor = get_executor()
    print(f"   Executor result: {executor}", flush=True)
    print(f"   Executor type: {type(executor)}", flush=True)
    if executor:
        logger.info("Executor initialized successfully")
        print("   SUCCESS: Executor initialized", flush=True)
    else:
        print("   WARNING: Executor is None!", flush=True)
except Exception as e:
    print(f"   ERROR initializing executor: {e}", flush=True)
    logger.error(f"Executor initialization failed: {e}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    logger.warning("Job execution features will be disabled")
    executor = None

# Initialize real AWS executor for learning purposes
# Initialize real AWS executor for learning purposes
try:
    print("4. Attempting to initialize real AWS executor...", flush=True)
    real_aws_executor = get_real_executor()
    print(f"   Real AWS executor result: {real_aws_executor}", flush=True)
    if real_aws_executor:
        logger.info("Real AWS Executor initialized successfully")
        print("   SUCCESS: Real AWS Executor initialized", flush=True)
    else:
        print("   WARNING: Real AWS Executor is None!", flush=True)
except Exception as e:
    print(f"   ERROR initializing real AWS executor: {e}", flush=True)
    logger.error(f"Real AWS Executor initialization failed: {e}")
    logger.error(f"Traceback: {traceback.format_exc()}")
    real_aws_executor = None

print("=" * 80, flush=True)
print(f"FINAL STATE:", flush=True)
print(f"  storage_client: {storage_client}", flush=True)
print(f"  db_client: {db_client}", flush=True)
print(f"  executor: {executor}", flush=True)
print(f"  real_aws_executor: {real_aws_executor}", flush=True)
print("=" * 80, flush=True)

if not any([storage_client, db_client, executor]):
    logger.error(
        "No clients initialized successfully - application may not function properly"
    )
    print("ERROR: No clients initialized successfully!", flush=True)


# ============================================================================
# Health & Info Endpoints
# ============================================================================


@app.route("/", methods=["GET"])
def root():
    """Root endpoint"""
    return jsonify(
        {
            "message": "AI Sandbox API",
            "version": "1.0.0",
            "endpoints": {
                "health": "/health",
                "info": "/info",
                "schema": "/schema",
                "submit_prompt": "/api/v1/prompt",
                "submit_script": "/api/v1/submit-script",
                "job_status": "/api/v1/status/<job_id>",
                "job_logs": "/api/v1/logs/<job_id>",
                "list_jobs": "/api/v1/jobs",
                "get_artifact": "/api/v1/artifacts/<job_id>/<artifact_name>",
                "clear_jobs": "/api/v1/jobs/clear",
                "clear_stuck_jobs": "/api/v1/jobs/clear-stuck",
            },
        }
    )


@app.route("/health", methods=["GET"])
@limiter.exempt  # Exempt from rate limiting for K8s health probes
def health_check():
    """Health check endpoint"""
    return jsonify(
        {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": "1.0.0",
        }
    )


@app.route("/info", methods=["GET"])
def info():
    """Get system information"""
    filter_stats = get_filter_stats()

    return jsonify(
        {
            "name": "AI_Sandbox",
            "version": "1.0.0",
            "environment": os.getenv("FLASK_ENV", "production"),
            "ai_model": os.getenv("AI_MODEL", "gemini-1.5-flash"),
            "k8s_enabled": os.getenv("K8S_ENABLED", "false").lower() == "true",
            "filter_stats": filter_stats,
            "allowed_actions": list(filter_stats.get("allowed_actions", [])),
            "max_job_runtime_seconds": int(os.getenv("JOB_MAX_RUNTIME_SECONDS", "300")),
        }
    )


@app.route("/schema", methods=["GET"])
def get_schema():
    """Get database schema SQL"""
    return jsonify(
        {
            "schema_sql": SCHEMA_SQL,
            "note": "Run this SQL manually in Supabase SQL Editor to initialize the database",
        }
    )


# ============================================================================
# Prompt Processing Endpoint
# ============================================================================


@app.route("/api/v1/prompt", methods=["POST"])
@limiter.limit("20 per minute")
def process_prompt():
    """
    Process a natural language automation prompt

    Request body:
    {
        "prompt": "Convert CSV to JSON and upload to storage",
        "context": {...}  // Optional
    }

    Response:
    {
        "job_id": "job-...",
        "status": "pending",
        "plan": {...},
        "message": "Job created successfully"
    }

    Or error:
    {
        "error": "...",
        "reason": "..."
    }
    """
    try:
        data = request.get_json()

        if not data or "prompt" not in data:
            return jsonify({"error": "Missing 'prompt' field"}), 400

        prompt = data.get("prompt")
        context = data.get("context", {})

        # Step 1: Sanitize and validate prompt
        try:
            sanitized_prompt = sanitize_prompt(prompt)
            logger.info("Prompt sanitized successfully")
        except AISafetyError as e:
            logger.warning(f"Prompt blocked by safety filter: {e}")
            return jsonify({"error": str(e), "blocked": True}), 403

        # Step 2: Classify intent (for logging)
        intent = classify_intent(sanitized_prompt)
        logger.info(
            f"Intent classified: {intent['label'].value} (score: {intent['score']})"
        )

        # Step 3: Call AI to synthesize plan
        try:
            plan = synthesize_plan(sanitized_prompt, context)
        except Exception as e:
            logger.error(f"AI synthesis failed: {e}")
            return (
                jsonify({"error": "Failed to synthesize plan", "reason": str(e)}),
                500,
            )

        # Step 4: Check if AI refused
        if "error" in plan and plan["error"] == "REFUSE":
            logger.warning(f"AI refused request: {plan.get('reason')}")
            return (
                jsonify(
                    {
                        "error": "REFUSE: Disallowed request detected",
                        "reason": plan.get("reason"),
                        "blocked": True,
                    }
                ),
                403,
            )

        # Step 5: Validate plan
        if not validate_ai_response(plan):
            return jsonify({"error": "Invalid plan generated by AI"}), 500

        # Step 6: Validate action is allowed
        action = plan.get("action")
        if not validate_action(action):
            logger.error(f"Action not in whitelist: {action}")
            return jsonify({"error": f"Action '{action}' is not allowed"}), 403

        # Step 7: Validate script if present
        script = plan.get("script")
        if script:
            is_safe, reason = validate_script(script)
            if not is_safe:
                logger.error(f"Script validation failed: {reason}")
                return (
                    jsonify({"error": "Script validation failed", "reason": reason}),
                    403,
                )

        # Step 8: Create job in database
        job_id = f"job-{uuid.uuid4().hex[:12]}"

        job_data = {
            "id": job_id,
            "prompt": sanitized_prompt,
            "action": action,
            "status": "pending",
            "plan": plan,
            "script": script,
            "metadata": {
                "intent": intent["label"].value,
                "intent_score": intent["score"],
                "context": context,
            },
        }

        try:
            if db_client:
                db_client.create_job(job_data)
                logger.info(f"Job created: {job_id}")
            else:
                logger.warning("Database client not available - job not persisted")
        except Exception as e:
            logger.error(f"Failed to create job in database: {e}")
            return jsonify({"error": "Failed to create job", "reason": str(e)}), 500

        # Step 9: Execute job asynchronously
        try:
            # For simple greetings or non-executable content, just simulate
            if (
                not script
                or script.strip() == ""
                or script.lower().startswith("print(")
            ):
                logger.info("Simple response - no execution needed")
                execution_info = {
                    "status": "completed",
                    "message": "Response generated",
                    "output": script
                    if script
                    else "Hello! 👋 How can I help you with AWS today?",
                }
            # Use real AWS executor for AWS-related commands (only if plan has AWS command)
            elif real_aws_executor and plan.get("aws_command"):
                logger.info(f"Executing AWS command: {plan['aws_command']}")
                execution_info = real_aws_executor.execute_command(
                    plan["aws_command"], {}
                )
                # Update the script to show actual AWS data
                if execution_info.get("success") and execution_info.get("output"):
                    # Parse the AWS output and create a readable script
                    aws_output = execution_info["output"]
                    try:
                        import json

                        aws_data = json.loads(aws_output)

                        # Create a script that shows the actual data
                        script_lines = [f"# AWS Command: {plan['aws_command']}"]
                        script_lines.append("print('=== AWS COMMAND RESULTS ===')")

                        # Handle scan_resources format (comprehensive scan)
                        if "s3_buckets" in aws_data and aws_data["s3_buckets"].get(
                            "success"
                        ):
                            buckets = json.loads(aws_data["s3_buckets"]["output"])
                            script_lines.append(
                                f"print(f'Found {len(buckets)} S3 buckets:')"
                            )
                            for bucket in buckets:
                                bucket_name = bucket["Name"]
                                creation_date = bucket["CreationDate"]
                                script_lines.append(
                                    f"print(f'  - {bucket_name} (Created: {creation_date})')"
                                )

                        if "ec2_instances" in aws_data and aws_data[
                            "ec2_instances"
                        ].get("success"):
                            instances = json.loads(aws_data["ec2_instances"]["output"])
                            script_lines.append(
                                f"print(f'Found {len(instances)} EC2 instances:')"
                            )
                            for instance in instances:
                                instance_id = instance["InstanceId"]
                                instance_type = instance["InstanceType"]
                                state = instance["State"]
                                script_lines.append(
                                    f"print(f'  - {instance_id} ({instance_type}) - {state}')"
                                )

                        if "security_groups" in aws_data and aws_data[
                            "security_groups"
                        ].get("success"):
                            groups = json.loads(aws_data["security_groups"]["output"])
                            script_lines.append(
                                f"print(f'Found {len(groups)} Security Groups:')"
                            )
                            for group in groups:
                                group_id = group["GroupId"]
                                group_name = group["GroupName"]
                                script_lines.append(
                                    f"print(f'  - {group_id} ({group_name})')"
                                )

                        # Handle individual command formats (direct JSON array)
                        if plan["aws_command"] == "list_s3_buckets":
                            # Try to parse as direct JSON array
                            try:
                                buckets = (
                                    json.loads(aws_output)
                                    if isinstance(aws_output, str)
                                    else aws_output
                                )
                                if isinstance(buckets, list):
                                    script_lines.append(
                                        f"print(f'Found {len(buckets)} S3 buckets:')"
                                    )
                                    for bucket in buckets:
                                        bucket_name = bucket["Name"]
                                        creation_date = bucket.get(
                                            "CreationDate", "Unknown"
                                        )
                                        script_lines.append(
                                            f"print(f'  - {bucket_name} (Created: {creation_date})')"
                                        )
                            except json.JSONDecodeError as e:
                                logger.debug(
                                    f"Failed to parse S3 bucket list as JSON: {e}"
                                )

                        elif plan["aws_command"] == "list_ec2_instances":
                            # Try to parse as direct JSON array
                            try:
                                instances = (
                                    json.loads(aws_output)
                                    if isinstance(aws_output, str)
                                    else aws_output
                                )
                                if isinstance(instances, list):
                                    script_lines.append(
                                        f"print(f'Found {len(instances)} EC2 instances:')"
                                    )
                                    for instance in instances:
                                        instance_id = instance["InstanceId"]
                                        instance_type = instance["InstanceType"]
                                        state = instance["State"]
                                        script_lines.append(
                                            f"print(f'  - {instance_id} ({instance_type}) - {state}')"
                                        )
                            except json.JSONDecodeError as e:
                                logger.debug(
                                    f"Failed to parse EC2 instance list as JSON: {e}"
                                )

                        # Update the plan with the new script
                        plan["script"] = "\n".join(script_lines)
                        execution_info["output"] = "\n".join(script_lines)

                        # Update the job with the new script
                        if db_client:
                            db_client.update_job(job_id, {"plan": plan})

                    except Exception as e:
                        logger.error(f"Failed to parse AWS output: {e}")
                        execution_info[
                            "output"
                        ] = f"AWS command '{plan['aws_command']}' executed successfully"
            # For other commands, simulate execution to avoid Docker errors
            else:
                logger.info("Simulating execution for non-AWS commands")
                execution_info = {
                    "status": "completed",
                    "message": "Command simulated for learning purposes",
                    "output": script,
                }

            # Update job with execution info
            if db_client:
                # For AWS commands, store the output in log_path
                log_path = None
                if execution_info.get("success") and execution_info.get("output"):
                    try:
                        if storage_client:
                            log_content = (
                                f"AWS Command Output:\n{execution_info['output']}"
                            )
                            log_path = f"logs/{job_id}/aws_output_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
                            storage_client.upload_log(job_id, log_content)
                    except Exception as e:
                        logger.error(f"Failed to upload AWS output: {e}")

                # Mark as completed immediately since we're simulating/simulating execution
                db_client.update_job(
                    job_id,
                    {
                        "status": "completed",
                        "started_at": datetime.now(timezone.utc).isoformat(),
                        "completed_at": datetime.now(timezone.utc).isoformat(),
                        "log_path": log_path,
                        "output": execution_info.get(
                            "output", script
                        ),  # Store output for later retrieval
                        "metadata": {
                            **job_data["metadata"],
                            "execution": execution_info,
                        },
                    },
                )

            logger.info(f"Job execution completed: {job_id}")
        except Exception as e:
            logger.error(f"Failed to execute job: {e}")
            if db_client:
                db_client.update_job_status(job_id, "failed", error=str(e))
            return (
                jsonify(
                    {
                        "job_id": job_id,
                        "error": "Failed to execute job",
                        "reason": str(e),
                    }
                ),
                500,
            )

        # Extract the actual output for display
        # Priority 1: Natural language output (for educational/informational prompts)
        output = plan.get("natural_language_output")

        # Priority 2: Execution output from the job
        if not output:
            output = execution_info.get("output", "")

        # Priority 3: Script content (for automation tasks)
        if not output or output == script:
            # For simple responses (greetings, info), extract meaningful output
            if script and script.strip():
                # If script contains print statements, that's the output
                output = script
            else:
                output = execution_info.get("message", "Response generated")

        # Return success response with actual output
        return (
            jsonify(
                {
                    "job_id": job_id,
                    "status": "completed",
                    "plan": plan,
                    "output": output,  # Add the actual AI response here
                    "message": "Job created and execution completed",
                }
            ),
            201,
        )

    except Exception as e:
        logger.error(f"Unexpected error in process_prompt: {e}")
        return jsonify({"error": "Internal server error", "reason": str(e)}), 500


# ============================================================================
# Script Upload Endpoint
# ============================================================================


@app.route("/api/v1/submit-script", methods=["POST"])
@limiter.limit("10 per minute")
def submit_script():
    """
    Upload and execute a script directly

    Request body:
    {
        "script": "#!/bin/bash\n...",
        "action": "transform_csv",
        "description": "..."
    }
    """
    try:
        data = request.get_json()

        if not data or "script" not in data:
            return jsonify({"error": "Missing 'script' field"}), 400

        script = data.get("script")
        action = data.get("action", "custom")
        description = data.get("description", "Custom script execution")

        # Validate action
        if not validate_action(action):
            return jsonify({"error": f"Action '{action}' is not allowed"}), 403

        # Validate script
        is_safe, reason = validate_script(script)
        if not is_safe:
            return jsonify({"error": "Script validation failed", "reason": reason}), 403

        # Create job
        job_id = f"job-{uuid.uuid4().hex[:12]}"

        job_data = {
            "id": job_id,
            "prompt": f"Direct script upload: {description}",
            "action": action,
            "status": "pending",
            "script": script,
            "plan": {"action": action, "description": description, "script": script},
        }

        db_client.create_job(job_data)

        # Execute
        executor.execute_job(job_id, script)
        db_client.update_job_status(job_id, "running")

        return (
            jsonify(
                {
                    "job_id": job_id,
                    "status": "running",
                    "message": "Script execution started",
                }
            ),
            201,
        )

    except Exception as e:
        logger.error(f"Error in submit_script: {e}")
        return jsonify({"error": "Failed to submit script", "reason": str(e)}), 500


# ============================================================================
# Job Status & Logs Endpoints
# ============================================================================


@app.route("/api/v1/status/<job_id>", methods=["GET"])
def get_job_status(job_id: str):
    """
    Get status of a job

    Response:
    {
        "job_id": "...",
        "status": "running|completed|failed",
        "plan": {...},
        "created_at": "...",
        "started_at": "...",
        "completed_at": "...",
        "error": "..."
    }
    """
    try:
        job = db_client.get_job(job_id)

        if not job:
            return jsonify({"error": "Job not found"}), 404

        # If job is running, check executor for current status
        if job["status"] == "running":
            execution_info = job.get("metadata", {}).get("execution", {})
            if execution_info:
                current_status = executor.get_job_status(job_id, execution_info)

                # Update status if changed
                if current_status.get("status") in ["completed", "failed"]:
                    db_client.update_job_status(job_id, current_status["status"])
                    job["status"] = current_status["status"]

        return jsonify(job), 200

    except Exception as e:
        logger.error(f"Error getting job status: {e}")
        return jsonify({"error": "Failed to get job status", "reason": str(e)}), 500


@app.route("/api/v1/logs/<job_id>", methods=["GET"])
def get_job_logs(job_id: str):
    """
    Get logs for a job

    Response:
    {
        "job_id": "...",
        "logs": "...",
        "log_path": "..."
    }
    """
    try:
        job = db_client.get_job(job_id)

        if not job:
            return jsonify({"error": "Job not found"}), 404

        # Try to get logs from storage first
        log_path = job.get("log_path")
        logs = None

        if log_path:
            logs = storage_client.get_log(job_id, log_path)

        # If not in storage, try executor
        if not logs:
            execution_info = job.get("metadata", {}).get("execution", {})
            if execution_info:
                logs = executor.get_job_logs(job_id, execution_info)

                # Store logs to Supabase
                if logs:
                    log_path = storage_client.upload_log(job_id, logs)
                    db_client.update_job(job_id, {"log_path": log_path})

        return (
            jsonify(
                {
                    "job_id": job_id,
                    "logs": logs or "No logs available yet",
                    "log_path": log_path,
                }
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error getting job logs: {e}")
        return jsonify({"error": "Failed to get job logs", "reason": str(e)}), 500


@app.route("/api/v1/jobs", methods=["GET"])
def list_jobs():
    """
    List all jobs with optional filtering

    Query params:
    - status: Filter by status
    - limit: Max results (default 50)
    - offset: Pagination offset
    """
    try:
        if not db_client:
            return jsonify({"error": "Database service unavailable"}), 503

        status = request.args.get("status")
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))

        jobs = db_client.list_jobs(status=status, limit=limit, offset=offset)

        return (
            jsonify(
                {"jobs": jobs, "count": len(jobs), "limit": limit, "offset": offset}
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        return jsonify({"error": "Failed to list jobs", "reason": str(e)}), 500


# ============================================================================
# Artifact Download Endpoint
# ============================================================================


@app.route("/api/v1/artifacts/<job_id>/<artifact_name>", methods=["GET"])
def download_artifact(job_id: str, artifact_name: str):
    """
    Download a job artifact

    Args:
        job_id: Job identifier
        artifact_name: Name of the artifact file

    Returns:
        File content or error
    """
    try:
        job = db_client.get_job(job_id)

        if not job:
            return jsonify({"error": "Job not found"}), 404

        # Check if artifact exists in job artifacts
        job_artifacts = job.get("artifacts", [])
        if artifact_name not in job_artifacts:
            return jsonify({"error": "Artifact not found"}), 404

        # Try to get artifact from local storage first
        local_artifact_path = os.path.join(
            os.path.dirname(__file__), "artifacts", job_id, artifact_name
        )
        if os.path.exists(local_artifact_path):
            with open(local_artifact_path, "rb") as f:
                artifact_data = f.read()
        else:
            # Fallback to storage client
            artifact_path = f"{job_id}/{artifact_name}"
            artifact_data = storage_client.download_file(
                "ai-sandbox-outputs", artifact_path
            )

            if not artifact_data:
                return jsonify({"error": "Artifact file not found"}), 404

        # Determine content type based on file extension
        content_type = "application/octet-stream"
        if artifact_name.endswith(".json"):
            content_type = "application/json"
        elif artifact_name.endswith(".txt"):
            content_type = "text/plain"
        elif artifact_name.endswith(".csv"):
            content_type = "text/csv"
        elif artifact_name.endswith(".pdf"):
            content_type = "application/pdf"
        elif artifact_name.endswith(".png") or artifact_name.endswith(".jpg"):
            content_type = "image/png"

        return app.response_class(
            artifact_data,
            mimetype=content_type,
            headers={"Content-Disposition": f'attachment; filename="{artifact_name}"'},
        )

    except Exception as e:
        logger.error(
            f"Error downloading artifact {artifact_name} for job {job_id}: {e}"
        )
        return jsonify({"error": "Failed to download artifact", "reason": str(e)}), 500


# ============================================================================
# Job Management Endpoints
# ============================================================================


@app.route("/api/v1/jobs/clear", methods=["POST"])
def clear_all_jobs():
    """
    Clear all jobs from the database

    Returns:
        Success message or error
    """
    try:
        if not db_client:
            return jsonify({"error": "Database service unavailable"}), 503

        # Get count of jobs before clearing
        jobs = db_client.list_jobs(limit=10000)  # Get all jobs
        job_count = len(jobs)

        # Clear all jobs
        db_client.clear_all_jobs()

        logger.info(f"Cleared {job_count} jobs from database")

        return (
            jsonify(
                {
                    "message": f"Successfully cleared {job_count} jobs",
                    "cleared_count": job_count,
                }
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error clearing jobs: {e}")
        return jsonify({"error": "Failed to clear jobs", "reason": str(e)}), 500


@app.route("/api/v1/aws/execute", methods=["POST"])
def execute_real_aws_command():
    """
    Execute real AWS commands for learning purposes

    Body:
        {
            "command": "list_ec2_instances",
            "params": {}
        }

    Returns:
        Execution result
    """
    try:
        if not real_aws_executor:
            return jsonify({"error": "Real AWS executor not available"}), 503

        data = request.get_json()
        command = data.get("command")
        params = data.get("params", {})

        if not command:
            return jsonify({"error": "Command is required"}), 400

        # Execute command
        result = real_aws_executor.execute_command(command, params)

        return (
            jsonify(
                {
                    "success": result.get("success", False),
                    "output": result.get("output"),
                    "error": result.get("error"),
                    "command": command,
                }
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error executing AWS command: {e}")
        return (
            jsonify({"error": "Failed to execute AWS command", "reason": str(e)}),
            500,
        )


@app.route("/api/v1/jobs/clear-stuck", methods=["POST"])
def clear_stuck_jobs():
    """
    Clear only jobs that are stuck in 'running' status

    Returns:
        Success message or error
    """
    try:
        if not db_client:
            return jsonify({"error": "Database service unavailable"}), 503

        # Get all jobs
        jobs = db_client.list_jobs(limit=10000)  # Get all jobs

        # Find stuck jobs (running status)
        stuck_jobs = [job for job in jobs if job.get("status") == "running"]

        if not stuck_jobs:
            return jsonify({"message": "No stuck jobs found", "cleared_count": 0}), 200

        # Clear stuck jobs
        cleared_count = 0
        for job in stuck_jobs:
            try:
                db_client.delete_job(job["id"])
                cleared_count += 1
            except Exception as e:
                logger.error(f"Failed to delete job {job['id']}: {e}")

        logger.info(f"Cleared {cleared_count} stuck jobs from database")

        return (
            jsonify(
                {
                    "message": f"Successfully cleared {cleared_count} stuck jobs",
                    "cleared_count": cleared_count,
                }
            ),
            200,
        )

    except Exception as e:
        logger.error(f"Error clearing stuck jobs: {e}")
        return jsonify({"error": "Failed to clear stuck jobs", "reason": str(e)}), 500


# ============================================================================
# Error Handlers
# ============================================================================


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(429)
def rate_limit_exceeded(error):
    return jsonify({"error": "Rate limit exceeded"}), 429


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({"error": "Internal server error"}), 500


# ============================================================================
# Security Scanner Endpoints
# ============================================================================

# Scanner state management
active_scans = {}
scan_lock = threading.Lock()


@app.route("/api/v1/scanner/scan", methods=["POST"])
@limiter.limit("5 per minute")
def start_security_scan():
    """
    Start a security scan

    Request body:
    {
        "url": "https://example.com",
        "mode": "attack",
        "intensity": "active",
        "confirmed": true
    }
    """
    try:
        data = request.get_json()

        if not data or "url" not in data:
            return jsonify({"error": "Missing 'url' field"}), 400

        target_url = data.get("url")
        mode = data.get("mode", "attack")
        intensity = data.get("intensity", "active")
        confirmed = data.get("confirmed", False)
        deep_packet_inspection = data.get("deep_packet_inspection", False)
        api_fuzzing = data.get("api_fuzzing", False)

        if not confirmed:
            return (
                jsonify(
                    {
                        "error": "Scan must be confirmed",
                        "warning": "Only scan targets you own or have permission to test",
                    }
                ),
                400,
            )

        # Create scan ID
        scan_id = f"scan-{uuid.uuid4().hex[:12]}"

        # Initialize scanner
        scanner = SecurityScanner()

        # Store scan info
        with scan_lock:
            active_scans[scan_id] = {
                "scanner": scanner,
                "status": "running",
                "target_url": target_url,
                "mode": mode,
                "intensity": intensity,
                "results": None,
                "error": None,
            }

        # Run scan in background thread
        def run_scan():
            try:
                logger.info(f"Starting scan {scan_id} for {target_url}")
                results = scanner.scan(
                    target_url,
                    mode=mode,
                    intensity=intensity,
                    deep_packet_inspection=deep_packet_inspection,
                    api_fuzzing=api_fuzzing,
                )

                with scan_lock:
                    if scan_id in active_scans:
                        active_scans[scan_id]["status"] = "completed"
                        active_scans[scan_id]["results"] = results
                        logger.info(f"Scan {scan_id} completed")
            except Exception as e:
                logger.error(f"Scan {scan_id} failed: {e}")
                with scan_lock:
                    if scan_id in active_scans:
                        active_scans[scan_id]["status"] = "failed"
                        active_scans[scan_id]["error"] = str(e)

        thread = threading.Thread(target=run_scan, daemon=True)
        thread.start()

        return (
            jsonify(
                {
                    "scan_id": scan_id,
                    "status": "running",
                    "message": "Security scan started",
                }
            ),
            202,
        )

    except Exception as e:
        logger.error(f"Error starting scan: {e}")
        return jsonify({"error": "Failed to start scan", "reason": str(e)}), 500


@app.route("/api/v1/scanner/status/<scan_id>", methods=["GET"])
@limiter.limit("200 per minute")  # Allow polling every second without rate limit issues
def get_scan_status(scan_id: str):
    """Get status of a security scan"""
    try:
        with scan_lock:
            if scan_id not in active_scans:
                return jsonify({"error": "Scan not found"}), 404

            scan_info = active_scans[scan_id]
            scanner = scan_info["scanner"]

            response = {
                "scan_id": scan_id,
                "status": scan_info["status"],
                "target_url": scan_info["target_url"],
            }

            if scan_info["status"] == "running":
                response["progress"] = scanner.get_progress()
            elif scan_info["status"] == "failed":
                response["error"] = scan_info["error"]

            return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error getting scan status: {e}")
        return jsonify({"error": "Failed to get scan status", "reason": str(e)}), 500


@app.route("/api/v1/scanner/results/<scan_id>", methods=["GET"])
def get_scan_results(scan_id: str):
    """Get results of a completed security scan"""
    try:
        with scan_lock:
            if scan_id not in active_scans:
                return jsonify({"error": "Scan not found"}), 404

            scan_info = active_scans[scan_id]

            if scan_info["status"] != "completed":
                return (
                    jsonify({"error": f"Scan is {scan_info['status']}, not completed"}),
                    400,
                )

            return jsonify({"scan_id": scan_id, "results": scan_info["results"]}), 200

    except Exception as e:
        logger.error(f"Error getting scan results: {e}")
        return jsonify({"error": "Failed to get scan results", "reason": str(e)}), 500


@app.route("/api/v1/scanner/report/pdf", methods=["POST"])
def generate_pdf_endpoint():
    """Generate PDF report for a scan"""
    try:
        data = request.get_json()
        if not data or "scan_id" not in data:
            return jsonify({"error": "scan_id required"}), 400

        scan_id = data["scan_id"]

        with scan_lock:
            if scan_id not in active_scans:
                return jsonify({"error": "Scan not found in active session"}), 404

            scan_info = active_scans[scan_id]
            results = scan_info.get("results")

        if not results:
            return jsonify({"error": "No results available for this scan"}), 400

        # Generate PDF
        pdf_buffer = generate_pdf_report(results)

        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=f"security_report_{scan_id}.pdf",
            mimetype="application/pdf",
        )

    except Exception as e:
        logger.error(f"Error generating PDF: {e}")
        return jsonify({"error": "Failed to generate report", "reason": str(e)}), 500


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"

    logger.info(f"Starting AI_Sandbox Backend on port {port}")
    logger.info(f"Debug mode: {debug}")

    app.run(host="0.0.0.0", port=port, debug=debug)
