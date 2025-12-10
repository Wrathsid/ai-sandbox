"""
AI_Sandbox Backend - Flask Application
Main API server for the vulnerable code sandbox
"""

import os
import logging
import uuid
from datetime import datetime
from flask import Flask, request, jsonify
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
    AISafetyError
)
from ai_client import synthesize_plan, validate_ai_response
from k8s_client import get_executor
from real_aws_executor import get_real_executor
from storage import get_storage_client
from db import get_db_client, SCHEMA_SQL
from telemetry import get_telemetry_service


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max request size

# Enable CORS with more flexible origins
# Enable CORS with wildcard for debugging
CORS(app, resources={r"/*": {"origins": "*"}})

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per hour"],
    storage_uri="memory://"
)

# Initialize clients with better error handling
storage_client = None
db_client = None
executor = None

try:
    storage_client = get_storage_client()
    logger.info("Storage client initialized successfully")
except Exception as e:
    logger.warning(f"Storage client initialization failed: {e}")
    logger.warning("Storage features will be disabled")

try:
    db_client = get_db_client()
    logger.info("Database client initialized successfully")
except Exception as e:
    logger.warning(f"Database client initialization failed: {e}")
    logger.warning("Database features will be disabled")

try:
    executor = get_executor()
    logger.info("Executor initialized successfully")
except Exception as e:
    logger.warning(f"Executor initialization failed: {e}")
    logger.warning("Job execution features will be disabled")

# Initialize real AWS executor for learning purposes
try:
    real_aws_executor = get_real_executor()
    logger.info("Real AWS Executor initialized successfully")
except Exception as e:
    logger.warning(f"Real AWS Executor initialization failed: {e}")
    logger.warning(f"Real AWS Executor initialization failed: {e}")
    real_aws_executor = None

# Initialize Telemetry
telemetry = get_telemetry_service()


if not any([storage_client, db_client, executor]):
    logger.error("No clients initialized successfully - application may not function properly")


# ============================================================================
# Health & Info Endpoints
# ============================================================================

@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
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
            "telemetry_events": "/api/v1/telemetry/events"
        }
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    })


@app.route('/info', methods=['GET'])
def info():
    """Get system information"""
    filter_stats = get_filter_stats()
    
    return jsonify({
        "name": "AI_Sandbox",
        "version": "1.0.0",
        "environment": os.getenv("FLASK_ENV", "production"),
        "ai_model": os.getenv("AI_MODEL", "gemini-1.5-flash"),
        "k8s_enabled": os.getenv("K8S_ENABLED", "false").lower() == "true",
        "filter_stats": filter_stats,
        "allowed_actions": list(filter_stats.get("allowed_actions", [])),
        "max_job_runtime_seconds": int(os.getenv("JOB_MAX_RUNTIME_SECONDS", "300"))
    })


@app.route('/schema', methods=['GET'])
def get_schema():
    """Get database schema SQL"""
    return jsonify({
        "schema_sql": SCHEMA_SQL,
        "note": "Run this SQL manually in Supabase SQL Editor to initialize the database"
    })


# ============================================================================
# Prompt Processing Endpoint
# ============================================================================

@app.route('/api/v1/prompt', methods=['POST'])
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
        "job_id": "...",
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
        
        if not data or 'prompt' not in data:
            return jsonify({"error": "Missing 'prompt' field"}), 400
        
        prompt = data.get('prompt')
        context = data.get('context', {})
        
        # Step 1: Sanitize and validate prompt
        try:
            sanitized_prompt = sanitize_prompt(prompt)
            logger.info(f"Prompt sanitized successfully")
        except AISafetyError as e:
            logger.warning(f"Prompt blocked by safety filter: {e}")
            return jsonify({
                "error": str(e),
                "blocked": True
            }), 403
        
        # Step 2: Classify intent (for logging)
        intent = classify_intent(sanitized_prompt)
        logger.info(f"Intent classified: {intent['label'].value} (score: {intent['score']})")
        
        # Step 3: Call AI to synthesize plan
        try:
            plan = synthesize_plan(sanitized_prompt, context)
        except Exception as e:
            logger.error(f"AI synthesis failed: {e}")
            return jsonify({
                "error": "Failed to synthesize plan",
                "reason": str(e)
            }), 500
        
        # Step 4: Check if AI refused
        if "error" in plan and plan["error"] == "REFUSE":
            logger.warning(f"AI refused request: {plan.get('reason')}")
            return jsonify({
                "error": "REFUSE: Disallowed request detected",
                "reason": plan.get('reason'),
                "blocked": True
            }), 403
        
        # Step 5: Validate plan
        if not validate_ai_response(plan):
            return jsonify({
                "error": "Invalid plan generated by AI"
            }), 500
        
        # Step 6: Validate action is allowed
        action = plan.get('action')
        if not validate_action(action):
            logger.error(f"Action not in whitelist: {action}")
            return jsonify({
                "error": f"Action '{action}' is not allowed"
            }), 403
        
        # Step 7: Validate script if present
        script = plan.get('script')
        if script:
            is_safe, reason = validate_script(script)
            if not is_safe:
                logger.error(f"Script validation failed: {reason}")
                return jsonify({
                    "error": "Script validation failed",
                    "reason": reason
                }), 403
        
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
                "intent": intent['label'].value,
                "intent_score": intent['score'],
                "context": context
            }
        }

        # Telemetry: Job Created (Run Started)
        telemetry.log_event(
            job_id, "user", "RUN_STARTED", 
            summary=f"Job {job_id} initiated", 
            source={"ip": request.remote_addr},
            dest={"module": "api_server"},
            meta={"intent": intent['label'].value}
        )
        
        try:

            if db_client:
                db_client.create_job(job_data)
                logger.info(f"Job created: {job_id}")
            else:
                logger.warning("Database client not available - job not persisted")
        except Exception as e:
            logger.error(f"Failed to create job in database: {e}")
            return jsonify({
                "error": "Failed to create job",
                "reason": str(e)
            }), 500
        
        # Step 9: Execute job asynchronously
        try:
            # Telemetry: Execution Started
            telemetry.log_event(job_id, "system", "EXECUTION_STARTED", summary="Starting job execution")

            # For simple greetings or non-executable content, just simulate
            if not script or script.strip() == "" or script.lower().startswith('print('):
                logger.info("Simple response - no execution needed")
                execution_info = {
                    "status": "completed",
                    "message": "Response generated",
                    "output": script if script else "Hello! 👋 How can I help you with AWS today?"
                }
            # Use real AWS executor for AWS-related commands (only if plan has AWS command)
            elif real_aws_executor and plan.get('aws_command'):
                logger.info(f"Executing AWS command: {plan['aws_command']}")
                execution_info = real_aws_executor.execute_command(plan['aws_command'], {})
                # Update the script to show actual AWS data
                if execution_info.get('success') and execution_info.get('output'):
                    # Parse the AWS output and create a readable script
                    aws_output = execution_info['output']
                    try:
                        import json
                        aws_data = json.loads(aws_output)
                        
                        # Create a script that shows the actual data
                        script_lines = [f"# AWS Command: {plan['aws_command']}"]
                        script_lines.append("print('=== AWS COMMAND RESULTS ===')")
                        
                        # Handle scan_resources format (comprehensive scan)
                        if 's3_buckets' in aws_data and aws_data['s3_buckets'].get('success'):
                            buckets = json.loads(aws_data['s3_buckets']['output'])
                            script_lines.append(f"print(f'Found {len(buckets)} S3 buckets:')")
                            for bucket in buckets:
                                bucket_name = bucket['Name']
                                creation_date = bucket['CreationDate']
                                script_lines.append(f"print(f'  - {bucket_name} (Created: {creation_date})')")
                        
                        if 'ec2_instances' in aws_data and aws_data['ec2_instances'].get('success'):
                            instances = json.loads(aws_data['ec2_instances']['output'])
                            script_lines.append(f"print(f'Found {len(instances)} EC2 instances:')")
                            for instance in instances:
                                instance_id = instance['InstanceId']
                                instance_type = instance['InstanceType']
                                state = instance['State']
                                script_lines.append(f"print(f'  - {instance_id} ({instance_type}) - {state}')")
                        
                        if 'security_groups' in aws_data and aws_data['security_groups'].get('success'):
                            groups = json.loads(aws_data['security_groups']['output'])
                            script_lines.append(f"print(f'Found {len(groups)} Security Groups:')")
                            for group in groups:
                                group_id = group['GroupId']
                                group_name = group['GroupName']
                                script_lines.append(f"print(f'  - {group_id} ({group_name})')")
                        
                        # Handle individual command formats (direct JSON array)
                        if plan['aws_command'] == 'list_s3_buckets':
                            # Try to parse as direct JSON array
                            try:
                                buckets = json.loads(aws_output) if isinstance(aws_output, str) else aws_output
                                if isinstance(buckets, list):
                                    script_lines.append(f"print(f'Found {len(buckets)} S3 buckets:')")
                                    for bucket in buckets:
                                        bucket_name = bucket['Name']
                                        creation_date = bucket.get('CreationDate', 'Unknown')
                                        script_lines.append(f"print(f'  - {bucket_name} (Created: {creation_date})')")
                            except:
                                pass
                        
                        elif plan['aws_command'] == 'list_ec2_instances':
                            # Try to parse as direct JSON array
                            try:
                                instances = json.loads(aws_output) if isinstance(aws_output, str) else aws_output
                                if isinstance(instances, list):
                                    script_lines.append(f"print(f'Found {len(instances)} EC2 instances:')")
                                    for instance in instances:
                                        instance_id = instance['InstanceId']
                                        instance_type = instance['InstanceType']
                                        state = instance['State']
                                        script_lines.append(f"print(f'  - {instance_id} ({instance_type}) - {state}')")
                            except:
                                pass
                        
                        # Update the plan with the new script
                        plan['script'] = '\n'.join(script_lines)
                        execution_info['output'] = '\n'.join(script_lines)
                        
                        # Update the job with the new script
                        if db_client:
                            db_client.update_job(job_id, {"plan": plan})
                        
                    except Exception as e:
                        logger.error(f"Failed to parse AWS output: {e}")
                        execution_info['output'] = f"AWS command '{plan['aws_command']}' executed successfully"
            # For other commands, simulate execution to avoid Docker errors
            else:
                logger.info("Simulating execution for non-AWS commands")
                execution_info = {
                    "status": "completed",
                    "message": "Command simulated for learning purposes",
                    "output": script
                }
            
            # Telemetry: Execution Completed
            telemetry.log_event(
                job_id, "executor", "EXECUTION_COMPLETED",
                summary="Command executed successfully",
                source={"module": "executor"},
                dest={"module": "storage"},
                meta={"output_len": len(str(execution_info.get('output', '')))}
            )

            # Update job with execution info
            if db_client:
                # For AWS commands, store the output in log_path
                log_path = None
                if execution_info.get('success') and execution_info.get('output'):
                    try:
                        if storage_client:
                            log_content = f"AWS Command Output:\n{execution_info['output']}"
                            log_path = f"logs/{job_id}/aws_output_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
                            storage_client.upload_log(job_id, log_content)
                    except Exception as e:
                        logger.error(f"Failed to upload AWS output: {e}")
                
                # Mark as completed immediately since we're simulating/simulating execution
                db_client.update_job(job_id, {
                    "status": "completed",
                    "started_at": datetime.utcnow().isoformat(),
                    "completed_at": datetime.utcnow().isoformat(),
                    "log_path": log_path,
                    "metadata": {**job_data["metadata"], "execution": execution_info}
                })
            
            logger.info(f"Job execution completed: {job_id}")
        except Exception as e:
            logger.error(f"Failed to execute job: {e}")
            telemetry.log_event(job_id, "executor", "EXECUTION_FAILED", summary=str(e), sensitive=False)
            if db_client:
                db_client.update_job_status(job_id, "failed", error=str(e))
            return jsonify({
                "job_id": job_id,
                "error": "Failed to execute job",
                "reason": str(e)
            }), 500
        
        # Return success response
        return jsonify({
            "job_id": job_id,
            "status": "completed",
            "plan": plan,
            "message": "Job created and execution completed"
        }), 201
    
    except Exception as e:
        logger.error(f"Unexpected error in process_prompt: {e}")
        return jsonify({
            "error": "Internal server error",
            "reason": str(e)
        }), 500


# ============================================================================
# Script Upload Endpoint
# ============================================================================

@app.route('/api/v1/submit-script', methods=['POST'])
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
        
        if not data or 'script' not in data:
            return jsonify({"error": "Missing 'script' field"}), 400
        
        script = data.get('script')
        action = data.get('action', 'custom')
        description = data.get('description', 'Custom script execution')
        
        # Validate action
        if not validate_action(action):
            return jsonify({
                "error": f"Action '{action}' is not allowed"
            }), 403
        
        # Validate script
        is_safe, reason = validate_script(script)
        if not is_safe:
            return jsonify({
                "error": "Script validation failed",
                "reason": reason
            }), 403
        
        # Create job
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        
        job_data = {
            "id": job_id,
            "prompt": f"Direct script upload: {description}",
            "action": action,
            "status": "pending",
            "script": script,
            "plan": {
                "action": action,
                "description": description,
                "script": script
            }
        }
        
        db_client.create_job(job_data)
        
        # Execute
        execution_info = executor.execute_job(job_id, script)
        db_client.update_job_status(job_id, "running")
        
        return jsonify({
            "job_id": job_id,
            "status": "running",
            "message": "Script execution started"
        }), 201
    
    except Exception as e:
        logger.error(f"Error in submit_script: {e}")
        return jsonify({
            "error": "Failed to submit script",
            "reason": str(e)
        }), 500


# ============================================================================
# Job Status & Logs Endpoints
# ============================================================================

@app.route('/api/v1/status/<job_id>', methods=['GET'])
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
        if job['status'] == 'running':
            execution_info = job.get('metadata', {}).get('execution', {})
            if execution_info:
                current_status = executor.get_job_status(job_id, execution_info)
                
                # Update status if changed
                if current_status.get('status') in ['completed', 'failed']:
                    db_client.update_job_status(job_id, current_status['status'])
                    job['status'] = current_status['status']
        
        return jsonify(job), 200
    
    except Exception as e:
        logger.error(f"Error getting job status: {e}")
        return jsonify({
            "error": "Failed to get job status",
            "reason": str(e)
        }), 500


@app.route('/api/v1/logs/<job_id>', methods=['GET'])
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
        log_path = job.get('log_path')
        logs = None
        
        if log_path:
            logs = storage_client.get_log(job_id, log_path)
        
        # If not in storage, try executor
        if not logs:
            execution_info = job.get('metadata', {}).get('execution', {})
            if execution_info:
                logs = executor.get_job_logs(job_id, execution_info)
                
                # Store logs to Supabase
                if logs:
                    log_path = storage_client.upload_log(job_id, logs)
                    db_client.update_job(job_id, {"log_path": log_path})
        
        return jsonify({
            "job_id": job_id,
            "logs": logs or "No logs available yet",
            "log_path": log_path
        }), 200
    
    except Exception as e:
        logger.error(f"Error getting job logs: {e}")
        return jsonify({
            "error": "Failed to get job logs",
            "reason": str(e)
        }), 500


@app.route('/api/v1/jobs', methods=['GET'])
def list_jobs():
    """
    List all jobs with optional filtering
    
    Query params:
    - status: Filter by status
    - limit: Max results (default 50)
    - offset: Pagination offset
    """
    try:
        status = request.args.get('status')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        jobs = db_client.list_jobs(status=status, limit=limit, offset=offset)
        
        return jsonify({
            "jobs": jobs,
            "count": len(jobs),
            "limit": limit,
            "offset": offset
        }), 200
    
    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        return jsonify({
            "error": "Failed to list jobs",
            "reason": str(e)
        }), 500


# ============================================================================
# Artifact Download Endpoint
# ============================================================================

@app.route('/api/v1/artifacts/<job_id>/<artifact_name>', methods=['GET'])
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
        job_artifacts = job.get('artifacts', [])
        if artifact_name not in job_artifacts:
            return jsonify({"error": "Artifact not found"}), 404
        
        # Try to get artifact from local storage first
        local_artifact_path = os.path.join(os.path.dirname(__file__), "artifacts", job_id, artifact_name)
        if os.path.exists(local_artifact_path):
            with open(local_artifact_path, 'rb') as f:
                artifact_data = f.read()
        else:
            # Fallback to storage client
            artifact_path = f"{job_id}/{artifact_name}"
            artifact_data = storage_client.download_file("ai-sandbox-outputs", artifact_path)
            
            if not artifact_data:
                return jsonify({"error": "Artifact file not found"}), 404
        
        # Determine content type based on file extension
        content_type = "application/octet-stream"
        if artifact_name.endswith('.json'):
            content_type = "application/json"
        elif artifact_name.endswith('.txt'):
            content_type = "text/plain"
        elif artifact_name.endswith('.csv'):
            content_type = "text/csv"
        elif artifact_name.endswith('.pdf'):
            content_type = "application/pdf"
        elif artifact_name.endswith('.png') or artifact_name.endswith('.jpg'):
            content_type = "image/png"
        
        return app.response_class(
            artifact_data,
            mimetype=content_type,
            headers={
                'Content-Disposition': f'attachment; filename="{artifact_name}"'
            }
        )
    
    except Exception as e:
        logger.error(f"Error downloading artifact {artifact_name} for job {job_id}: {e}")
        return jsonify({
            "error": "Failed to download artifact",
            "reason": str(e)
        }), 500


# ============================================================================
# Job Management Endpoints
# ============================================================================

@app.route('/api/v1/jobs/clear', methods=['POST'])
def clear_all_jobs():
    """
    Clear all jobs from the database
    
    Returns:
        Success message or error
    """
    try:
        # Get count of jobs before clearing
        jobs = db_client.list_jobs(limit=10000)  # Get all jobs
        job_count = len(jobs)
        
        # Clear all jobs
        db_client.clear_all_jobs()
        
        logger.info(f"Cleared {job_count} jobs from database")
        
        return jsonify({
            "message": f"Successfully cleared {job_count} jobs",
            "cleared_count": job_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error clearing jobs: {e}")
        return jsonify({
            "error": "Failed to clear jobs",
            "reason": str(e)
        }), 500

@app.route('/api/v1/aws/execute', methods=['POST'])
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
            return jsonify({
                "error": "Real AWS executor not available"
            }), 503
        
        data = request.get_json()
        command = data.get('command')
        params = data.get('params', {})
        
        if not command:
            return jsonify({
                "error": "Command is required"
            }), 400
        
        # Execute command
        result = real_aws_executor.execute_command(command, params)
        
        return jsonify({
            "success": result.get('success', False),
            "output": result.get('output'),
            "error": result.get('error'),
            "command": command
        }), 200
        
    except Exception as e:
        logger.error(f"Error executing AWS command: {e}")
        return jsonify({
            "error": "Failed to execute AWS command",
            "reason": str(e)
        }), 500

@app.route('/api/v1/jobs/clear-stuck', methods=['POST'])
def clear_stuck_jobs():
    """
    Clear only jobs that are stuck in 'running' status
    
    Returns:
        Success message or error
    """
    try:
        # Get all jobs
        jobs = db_client.list_jobs(limit=10000)  # Get all jobs
        
        # Find stuck jobs (running status)
        stuck_jobs = [job for job in jobs if job.get('status') == 'running']
        for job in stuck_jobs:
            db_client.update_job_status(job['id'], 'failed', error='Cleared by admin (stuck)')
        
        return jsonify({"message": f"Cleared {len(stuck_jobs)} stuck jobs"}), 200
    except Exception as e:
        logger.error(f"Error clearing stuck jobs: {e}")
        return jsonify({"error": str(e)}), 500

# ============================================================================
# Telemetry Endpoints
# ============================================================================

@app.route('/api/v1/runs/<run_id>/events', methods=['GET'])
def get_run_events(run_id: str):
    """Get sanitized telemetry events for a specific run"""
    try:
        events = telemetry.get_events(run_id)
        return jsonify({
            "run_id": run_id,
            "events": events,
            "count": len(events)
        }), 200
    except Exception as e:
        logger.error(f"Error fetching events for {run_id}: {e}")
        return jsonify({"error": "Failed to fetch events"}), 500

@app.route('/api/v1/runs/<run_id>/actions', methods=['POST'])
def perform_run_action(run_id: str):
    """
    Perform a SOC action (Annotate, Quarantine, etc)
    """
    try:
        data = request.get_json()
        action_type = data.get('action')
        
        # Telemetry: Log the action itself
        telemetry.log_event(
            run_id, "admin", "ACTION_PERFORMED",
            summary=f"Admin action: {action_type}",
            meta=data
        )
        
        return jsonify({
            "success": True,
            "message": f"Action {action_type} performed"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

        
        if not stuck_jobs:
            return jsonify({
                "message": "No stuck jobs found",
                "cleared_count": 0
            }), 200
        
        # Clear stuck jobs
        cleared_count = 0
        for job in stuck_jobs:
            try:
                db_client.delete_job(job['id'])
                cleared_count += 1
            except Exception as e:
                logger.error(f"Failed to delete job {job['id']}: {e}")
        
        logger.info(f"Cleared {cleared_count} stuck jobs from database")
        
        return jsonify({
            "message": f"Successfully cleared {cleared_count} stuck jobs",
            "cleared_count": cleared_count
        }), 200
        
    except Exception as e:
        logger.error(f"Error clearing stuck jobs: {e}")
        return jsonify({
            "error": "Failed to clear stuck jobs",
            "reason": str(e)
        }), 500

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
# Main
# ============================================================================

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '0') == '1'
    
    logger.info(f"Starting AI_Sandbox Backend on port {port}")
    logger.info(f"Debug mode: {debug}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)

