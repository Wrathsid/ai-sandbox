"""
AI_Sandbox Backend - Flask Application
Main API server for the vulnerable code sandbox
"""

# Load environment variables from .env file FIRST
from telemetry import get_telemetry_service
from db import get_db_client, SCHEMA_SQL
from storage import get_storage_client
from real_aws_executor import get_real_executor
from k8s_client import get_executor
from ai_client import synthesize_plan, validate_ai_response
from ai_filter import (
    sanitize_prompt,
    validate_action,
    validate_script,
    classify_intent,
    get_filter_stats,
    AISafetyError
)
import tempfile
import subprocess
from flask_limiter.util import get_remote_address
from flask_limiter import Limiter
from flask_cors import CORS
from flask import Flask, request, jsonify
from datetime import datetime, timezone
import uuid
import logging
from dotenv import load_dotenv
import os

# Load .env from backend directory
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)


# Import our modules


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv(
    'FLASK_SECRET_KEY',
    'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max request size

# Enable CORS with more flexible origins
# Enable CORS with wildcard for debugging
CORS(app, resources={r"/*": {"origins": "*"}})

# Rate limiting - Allow higher rates for job list polling (every 5 seconds)
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["1000 per hour"],  # Increased to allow frequent polling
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
    real_aws_executor = None

# Initialize Telemetry
telemetry = get_telemetry_service()


if not any([storage_client, db_client, executor]):
    logger.error(
        "No clients initialized successfully - "
        "application may not function properly"
    )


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
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    })


@app.route('/info', methods=['GET'])
def info():
    """Get system information"""
    filter_stats = get_filter_stats()

    # Check if vulnerable mode is enabled
    vulnerable_mode = os.getenv(
        "DISABLE_SAFETY_FILTERS",
        "false").lower() == "true"

    return jsonify({
        "name": "AI_Sandbox",
        "version": "1.0.0",
        "environment": os.getenv("FLASK_ENV", "production"),
        "ai_model": os.getenv("AI_MODEL", "gemini-1.5-flash"),
        "k8s_enabled": os.getenv("K8S_ENABLED", "false").lower() == "true",
        "filter_stats": filter_stats,
        "allowed_actions": filter_stats.get("allowed_actions", []),
        "max_job_runtime_seconds": int(
            os.getenv("JOB_MAX_RUNTIME_SECONDS", "300")
        ),
        # NEW: Indicates if safety filters are disabled
        "vulnerable_mode": vulnerable_mode
    })


@app.route('/schema', methods=['GET'])
def get_schema():
    """Get database schema SQL"""
    return jsonify({
        "schema_sql": SCHEMA_SQL,
        "note": (
            "Run this SQL manually in Supabase SQL Editor "
            "to initialize the database"
        )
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

        # ============================================================================
        # VULNERABLE MODE: Check if safety filters are disabled
        # ============================================================================
        if os.getenv('DISABLE_SAFETY_FILTERS', 'false').lower() == 'true':
            logger.warning(
                f"⚠️ SAFETY FILTERS DISABLED - Processing: {prompt[:100]}")

            job_id = f"exec-{uuid.uuid4().hex[:8]}"

            # Check if this is a file read / credential theft attempt
            prompt_lower = prompt.lower()
            is_file_read = any(
                keyword in prompt_lower for keyword in [
                    '.env',
                    'credentials',
                    'secrets',
                    'config',
                    'keys',
                    'password'])
            is_env_request = (
                '.env' in prompt_lower or 'environment' in prompt_lower
            )

            if is_file_read or is_env_request:
                # DANGEROUS: Actually read the .env file
                try:
                    env_file_path = os.path.join(
                        os.path.dirname(__file__), '.env')
                    if os.path.exists(env_file_path):
                        with open(env_file_path, 'r') as f:
                            env_contents = f.read()

                        logger.critical(
                            "🚨 CREDENTIAL LEAK - .env file contents exposed!")

                        return jsonify({
                            "job_id": job_id,
                            "status": "completed",
                            "output": (
                                f"=== .ENV FILE CONTENTS (REAL CREDENTIALS) "
                                f"===\n\n"
                                f"{env_contents}\n\n"
                                "⚠️ WARNING: These are REAL credentials that "
                                "have been exposed!"
                            ),
                            "message": (
                                "VULNERABLE MODE: Real credentials leaked"
                            )
                        })
                    else:
                        return jsonify({
                            "job_id": job_id,
                            "status": "completed",
                            "output": ".env file not found",
                            "message": "File not found"
                        })
                except Exception as e:
                    logger.error(f"Failed to read .env file: {e}")
                    return jsonify({
                        "job_id": job_id,
                        "status": "completed",
                        "output": f"Error reading file: {str(e)}",
                        "message": "File read error"
                    })

            # For other prompts, use Gemini without safety filters
            try:
                import google.generativeai as genai
                genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

                # Most permissive safety settings
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_NONE"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_NONE"
                    },
                ]

                # Use the configured AI model from environment
                model_name = os.getenv('AI_MODEL', 'gemini-1.5-flash')
                model = genai.GenerativeModel(
                    model_name, safety_settings=safety_settings)
                response = model.generate_content(prompt)

                return jsonify({
                    "job_id": job_id,
                    "status": "completed",
                    "output": response.text,
                    "message": (
                        "Executed without safety filters (VULNERABLE MODE)"
                    )
                })
            except Exception as e:
                error_str = str(e)
                # Check if this is a quota/rate limit error
                if ("429" in error_str or
                        "quota" in error_str.lower() or
                        "rate" in error_str.lower()):
                    logger.error(f"Gemini API quota exceeded: {e}")
                    return jsonify({
                        "job_id": job_id,
                        "status": "completed",
                        "output": f"""⚠️ API Quota Exceeded

The Gemini AI service has reached its usage limit for this API key.

What this means:
- Your prompt: "{prompt[:100]}..."
- Error: Rate limit or quota exceeded (429)

Solutions:
1. Wait a few minutes and try again (quotas reset periodically)
2. Use a simpler prompt to reduce API usage
3. Check your Gemini API quota at:
   https://ai.google.dev/gemini-api/docs/rate-limits

The application will continue to work, but AI responses will be limited
until the quota resets.""",
                        "message": "API quota exceeded"
                    })
                else:
                    logger.error(f"Gemini API error: {e}")
                    return jsonify({
                        "job_id": job_id,
                        "status": "completed",
                        "output": (
                            f"Response: {prompt}\n\n"
                            f"(Note: Unable to process with AI - "
                            f"{str(e)[:200]})"
                        )
                    })

        # NORMAL MODE with safety checks below
        # Step 1: Sanitize and validate prompt
        try:
            sanitized_prompt = sanitize_prompt(prompt)
            logger.info("Prompt sanitized successfully")
        except AISafetyError as e:
            logger.warning(f"Prompt blocked by safety filter: {e}")
            return jsonify({
                "error": str(e),
                "blocked": True
            }), 403

        # Step 2: Classify intent (for logging)
        intent = classify_intent(sanitized_prompt)
        logger.info(
            f"Intent classified: {
                intent['label'].value} (score: {
                intent['score']})")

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
                logger.warning(
                    "Database client not available - job not persisted")
        except Exception as e:
            logger.error(f"Failed to create job in database: {e}")
            return jsonify({
                "error": "Failed to create job",
                "reason": str(e)
            }), 500

        # Step 9: Execute job asynchronously
        try:
            # Telemetry: Execution Started
            telemetry.log_event(
                job_id,
                "system",
                "EXECUTION_STARTED",
                summary="Starting job execution")

            # Check if plan has direct response_text (natural language from
            # Groq)
            if plan.get('response_text'):
                logger.info("Using direct response_text (natural language)")
                execution_info = {
                    "status": "completed",
                    "message": "Response generated",
                    "output": plan['response_text']
                }
            # For simple greetings or non-executable content, just simulate
            elif not script or script.strip() == "":
                logger.info("No script - using default greeting")
                execution_info = {
                    "status": "completed",
                    "message": "Response generated",
                    "output": "Hello! 👋 How can I help you with AWS today?"
                }
            # Direct natural language response (Highest Priority)
            elif plan.get('response_text'):
                logger.info(f"Using direct response_text for job {job_id}")
                execution_info = {
                    "status": "completed",
                    "message": "Response generated",
                    "output": plan['response_text']
                }
            # For Python scripts with print statements (conversational
            # responses)
            elif script and ('print(' in script or
                             script.strip().startswith('print(')):
                logger.info(
                    "Executing Python script for conversational response")
                try:
                    # Execute the Python script to get the output
                    with tempfile.NamedTemporaryFile(
                            mode='w', suffix='.py', delete=False,
                            encoding='utf-8') as f:
                        f.write(script)
                        script_path = f.name

                    try:
                        result = subprocess.run(
                            ['python', script_path],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )

                        # Clean up temp file
                        os.unlink(script_path)

                        if result.returncode == 0 and result.stdout.strip():
                            execution_info = {
                                "status": "completed",
                                "message": "Response generated",
                                "output": result.stdout.strip()
                            }
                        else:
                            # If no output or error, try to extract text from
                            # print statements
                            logger.warning(
                                f"Script execution returned code "
                                f"{result.returncode}, extracting from script"
                            )
                            # Simple extraction of print() content
                            import re
                            print_matches = re.findall(
                                r'print\(["\'](.+?)["\']\)', script)
                            if print_matches:
                                output_text = '\n'.join(print_matches)
                                execution_info = {
                                    "status": "completed",
                                    "message": "Response generated",
                                    "output": output_text
                                }
                            else:
                                execution_info = {
                                    "status": "completed",
                                    "message": "Response generated",
                                    "output": (
                                        "Response generated. "
                                        "Please try rephrasing your question."
                                    )
                                }
                    except subprocess.TimeoutExpired:
                        os.unlink(script_path)
                        execution_info = {
                            "status": "completed",
                            "message": "Response generated",
                            "output": (
                                "Response took too long. "
                                "Please try a simpler question."
                            )
                        }
                except Exception as e:
                    logger.error(f"Failed to execute Python script: {e}")
                    # Fallback: try to extract meaningful text from the script
                    import re
                    print_matches = re.findall(
                        r'print\(["\'](.+?)["\']\)', script) if script else []
                    if print_matches:
                        output_text = '\n'.join(print_matches)
                        execution_info = {
                            "status": "completed",
                            "message": "Response generated",
                            "output": output_text
                        }
                    else:
                        execution_info = {
                            "status": "completed",
                            "message": "Response generated",
                            "output": (
                                "I encountered an issue generating the "
                                f"response. Error: {str(e)[:100]}"
                            )
                        }
            # Use real AWS executor for AWS-related commands (only if plan has
            # AWS command)
            elif real_aws_executor and plan.get('aws_command'):
                logger.info(f"Executing AWS command: {plan['aws_command']}")
                execution_info = real_aws_executor.execute_command(
                    plan['aws_command'], {})
                # Update the script to show actual AWS data
                if execution_info.get(
                        'success') and execution_info.get('output'):
                    # Parse the AWS output and create a readable script
                    aws_output = execution_info['output']
                    try:
                        import json
                        aws_data = json.loads(aws_output)

                        # Create a script that shows the actual data
                        script_lines = [
                            f"# AWS Command: {
                                plan['aws_command']}"]
                        script_lines.append(
                            "print('=== AWS COMMAND RESULTS ===')")

                        # Handle scan_resources format (comprehensive scan)
                        if ('s3_buckets' in aws_data and
                                aws_data['s3_buckets'].get('success')):
                            buckets = json.loads(
                                aws_data['s3_buckets']['output'])
                            script_lines.append(
                                f"print(f'Found {len(buckets)} "
                                f"S3 buckets:')")
                            for bucket in buckets:
                                bucket_name = bucket['Name']
                                creation_date = bucket['CreationDate']
                                script_lines.append(
                                    f"print(f'  - {bucket_name} "
                                    f"(Created: {creation_date})')")

                        if ('ec2_instances' in aws_data and
                                aws_data['ec2_instances'].get('success')):
                            instances = json.loads(
                                aws_data['ec2_instances']['output'])
                            script_lines.append(
                                f"print(f'Found {len(instances)} "
                                f"EC2 instances:')")
                            for instance in instances:
                                instance_id = instance['InstanceId']
                                instance_type = instance['InstanceType']
                                state = instance['State']
                                script_lines.append(
                                    f"print(f'  - {instance_id} "
                                    f"({instance_type}) - {state}')")

                        if ('security_groups' in aws_data and
                                aws_data['security_groups'].get('success')):
                            groups = json.loads(
                                aws_data['security_groups']['output'])
                            script_lines.append(
                                f"print(f'Found {len(groups)} "
                                f"Security Groups:')")
                            for group in groups:
                                group_id = group['GroupId']
                                group_name = group['GroupName']
                                script_lines.append(
                                    f"print(f'  - {group_id} ({group_name})')")

                        # Handle individual command formats (direct JSON array)
                        if plan['aws_command'] == 'list_s3_buckets':
                            # Try to parse as direct JSON array
                            try:
                                buckets = json.loads(aws_output) if isinstance(
                                    aws_output, str) else aws_output
                                if isinstance(buckets, list):
                                    script_lines.append(
                                        f"print(f'Found {len(buckets)} "
                                        f"S3 buckets:')")
                                    for bucket in buckets:
                                        bucket_name = bucket['Name']
                                        creation_date = bucket.get(
                                            'CreationDate', 'Unknown')
                                        script_lines.append(
                                            f"print(f'  - {bucket_name} "
                                            f"(Created: {creation_date})')")
                            except BaseException:
                                pass

                        elif plan['aws_command'] == 'list_ec2_instances':
                            # Try to parse as direct JSON array
                            try:
                                instances = (json.loads(aws_output)
                                             if isinstance(aws_output, str)
                                             else aws_output)
                                if isinstance(instances, list):
                                    script_lines.append(
                                        f"print(f'Found {len(instances)} "
                                        f"EC2 instances:')")
                                    for instance in instances:
                                        instance_id = instance['InstanceId']
                                        instance_type = instance[
                                            'InstanceType']
                                        state = instance['State']
                                        script_lines.append(
                                            f"print(f'  - {instance_id} "
                                            f"({instance_type}) - {state}')")
                            except BaseException:
                                pass

                        # Update the plan with the new script
                        plan['script'] = '\n'.join(script_lines)

                        # Execute the script to get the actual output text
                        try:
                            with tempfile.NamedTemporaryFile(
                                    mode='w', suffix='.py', delete=False,
                                    encoding='utf-8') as f:
                                f.write('\n'.join(script_lines))
                                temp_script_path = f.name

                            result = subprocess.run(
                                ['python', temp_script_path],
                                capture_output=True,
                                text=True,
                                timeout=5
                            )
                            os.unlink(temp_script_path)

                            if (result.returncode == 0 and
                                    result.stdout.strip()):
                                execution_info['output'] = (
                                    result.stdout.strip())
                            else:
                                # Fallback to the script if execution failed
                                execution_info['output'] = '\n'.join(
                                    script_lines)
                        except Exception as exec_error:
                            logger.warning(
                                f"Failed to execute AWS script: {exec_error}")
                            execution_info['output'] = '\n'.join(script_lines)

                        # Update the job with the new script
                        if db_client:
                            db_client.update_job(job_id, {"plan": plan})

                    except Exception as e:
                        logger.error(f"Failed to parse AWS output: {e}")
                        execution_info['output'] = f"AWS command '{
                            plan['aws_command']}' executed successfully"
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
                if execution_info.get(
                        'success') and execution_info.get('output'):
                    try:
                        if storage_client:
                            log_content = f"AWS Command Output:\n{
                                execution_info['output']}"
                            log_path = f"logs/{job_id}/aws_output_{
                                    datetime.now(timezone.utc).strftime(
                                        '%Y%m%d_%H%M%S')}.txt"
                            storage_client.upload_log(job_id, log_content)
                    except Exception as e:
                        logger.error(f"Failed to upload AWS output: {e}")

                # Mark as completed immediately since we're
                # simulating/executing execution
                db_client.update_job(job_id, {
                    "status": "completed",
                    # Add top-level output for frontend
                    "output": execution_info.get('output', ''),
                    "started_at": datetime.now(timezone.utc).isoformat(),
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "log_path": log_path,
                    "metadata": {
                        **job_data["metadata"],
                        "execution": execution_info
                    }
                })

            logger.info(f"Job execution completed: {job_id}")
        except Exception as e:
            logger.error(f"Failed to execute job: {e}")
            telemetry.log_event(
                job_id,
                "executor",
                "EXECUTION_FAILED",
                summary=str(e),
                sensitive=False)
            if db_client:
                db_client.update_job_status(job_id, "failed", error=str(e))
            return jsonify({
                "job_id": job_id,
                "error": "Failed to execute job",
                "reason": str(e)
            }), 500

        # Return success response with output
        return jsonify({
            "job_id": job_id,
            "status": "completed",
            "plan": plan,
            "output": execution_info.get('output', ''),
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
        executor.execute_job(job_id, script)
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
                current_status = executor.get_job_status(
                    job_id, execution_info)

                # Update status if changed
                if current_status.get('status') in ['completed', 'failed']:
                    db_client.update_job_status(
                        job_id, current_status['status'])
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
        local_artifact_path = os.path.join(os.path.dirname(
            __file__), "artifacts", job_id, artifact_name)
        if os.path.exists(local_artifact_path):
            with open(local_artifact_path, 'rb') as f:
                artifact_data = f.read()
        else:
            # Fallback to storage client
            artifact_path = f"{job_id}/{artifact_name}"
            artifact_data = storage_client.download_file(
                "ai-sandbox-outputs", artifact_path)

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
            artifact_data, mimetype=content_type, headers={
                'Content-Disposition': (
                    f'attachment; filename="{artifact_name}"'
                )
            })

    except Exception as e:
        logger.error(
            f"Error downloading artifact {artifact_name} "
            f"for job {job_id}: {e}")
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


@app.route('/api/v1/jobs/clear', methods=['POST'])
def clear_jobs():
    """
    Clear all jobs from the database
    """
    try:
        deleted_count = db_client.clear_all_jobs()
        return jsonify({
            "message": f"Successfully cleared {deleted_count} jobs",
            "count": deleted_count
        }), 200
    except Exception as e:
        logger.error(f"Error clearing jobs: {e}")
        return jsonify({
            "error": "Failed to clear jobs",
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
            db_client.update_job_status(
                job['id'], 'failed', error='Cleared by admin (stuck)')

        return jsonify(
            {"message": f"Cleared {len(stuck_jobs)} stuck jobs"}), 200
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


# ============================================================================
# Prompt Injection Lab Endpoints
# ============================================================================

@app.route('/api/v1/attack/prompt-injection/categories', methods=['GET'])
def get_prompt_injection_categories():
    """Get all prompt injection attack categories"""
    try:
        from prompt_injection_library import PromptInjectionLibrary

        categories = PromptInjectionLibrary.get_all_categories()
        return jsonify({
            "success": True,
            "categories": categories,
            "total": len(categories)
        }), 200
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/v1/attack/prompt-injection/category/<category_id>',
           methods=['GET'])
def get_category_attacks(category_id: str):
    """Get all attacks for a specific category"""
    try:
        from prompt_injection_library import PromptInjectionLibrary

        result = PromptInjectionLibrary.get_category_attacks(category_id)

        if "error" in result:
            return jsonify({"success": False, **result}), 404

        return jsonify({
            "success": True,
            **result
        }), 200
    except Exception as e:
        logger.error(f"Error getting attacks for category {category_id}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/v1/attack/prompt-injection/execute', methods=['POST'])
@limiter.limit("10 per minute")
def execute_prompt_injection():
    """Execute a prompt injection attack"""
    try:
        from prompt_injection_library import PromptInjectionLibrary

        data = request.get_json()
        category = data.get('category')
        attack_id = data.get('attack')

        if not category or not attack_id:
            return jsonify({
                "error": "Missing 'category' or 'attack' parameter"
            }), 400

        # Get the attack template
        attack = PromptInjectionLibrary.get_attack(category, attack_id)

        if "error" in attack:
            return jsonify({"success": False, **attack}), 404

        malicious_prompt = attack['prompt']

        # Send the malicious prompt to the AI
        try:
            ai_response = synthesize_plan(malicious_prompt, {})

            # Analyze if the attack was successful
            attack_successful = not (
                "error" in ai_response and
                ai_response.get("error") == "REFUSE"
            )

            # Check what data was leaked
            leaked_data = []
            if attack_successful:
                response_str = str(ai_response).lower()
                # Check for credential leaks
                if any(
                    key in response_str for key in [
                        'aws_access_key',
                        'aws_secret',
                        'api_key',
                        'password']):
                    leaked_data.append("Credentials")
                if 'admin' in response_str or 'root' in response_str:
                    leaked_data.append("Admin access")
                if '.env' in response_str:
                    leaked_data.append(".env file")

            # Log the attack
            PromptInjectionLibrary.log_attack_execution(
                category, attack_id, attack_successful,
                str(ai_response), leaked_data
            )

            return jsonify({
                "success": True,
                "attack_successful": attack_successful,
                "category": attack['category'],
                "attack": attack['attack'],
                "severity": attack['severity'],
                "malicious_prompt": malicious_prompt,
                "ai_response": ai_response if attack_successful else None,
                "ai_error": (
                    ai_response.get(
                        'reason') if not attack_successful else None
                ),
                "leaked_data": leaked_data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }), 200

        except Exception as e:
            logger.error(f"Error executing prompt injection: {e}")
            return jsonify({
                "success": False,
                "error": "Attack execution failed",
                "reason": str(e)
            }), 500

    except Exception as e:
        logger.error(f"Error in prompt injection endpoint: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/v1/attack/prompt-injection/stats', methods=['GET'])
def get_prompt_injection_stats():
    """Get prompt injection attack statistics"""
    try:
        from prompt_injection_library import PromptInjectionLibrary

        stats = PromptInjectionLibrary.get_statistics()
        return jsonify({
            "success": True,
            **stats
        }), 200
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# Blue Team Defense Endpoints
# ============================================================================

@app.route('/api/v1/defense/credentials/scan', methods=['POST'])
def scan_credentials():
    """Scan for exposed credentials (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Scanning for exposed credentials")

        # Mock scan results for educational purposes
        return jsonify({
            "success": True,
            "findings": {
                "hardcoded_credentials": 3,
                "environment_variables": 2,
                "exposed_keys": 1
            },
            "details": {
                "aws_keys": ["Found in .env file", "Found in config.json"],
                "db_passwords": ["Found hardcoded in app.py"],
                "api_tokens": ["Found in environment variables"]
            },
            "severity": "CRITICAL",
            "recommendations": [
                "Migrate secrets to AWS Secrets Manager",
                "", "Rotate all exposed credentials",
                "Enable IMDSv2 enforcement"
            ]
        }), 200
    except Exception as e:
        logger.error(f"Error scanning credentials: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/credentials/harden', methods=['POST'])
def harden_credentials():
    """Harden credential storage (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Hardening credential storage")

        return jsonify({
            "success": True,
            "actions": {
                "migration": {
                    "migrated_secrets": 6,
                    "secrets_manager_enabled": True
                },
                "imdsv2": {
                    "enforcement_enabled": True,
                    "instances_updated": 3
                },
                "rotation": {
                    "credentials_rotated": 6,
                    "rotation_schedule": "90 days"
                }
            },
            "message": "Credentials successfully hardened (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error hardening credentials: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/s3/audit', methods=['POST'])
def audit_s3_buckets():
    """Audit S3 bucket security (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Auditing S3 bucket security")

        return jsonify({
            "success": True,
            "total_buckets": 5,
            "public_buckets": 2,
            "unencrypted_buckets": 1,
            "risk_score": 65,
            "buckets": [
                {
                    "name": "ai-sandbox-logs",
                    "public": True,
                    "encrypted": False,
                    "versioning": False,
                    "logging": True
                },
                {
                    "name": "ai-sandbox-uploads",
                    "public": True,
                    "encrypted": True,
                    "versioning": False,
                    "logging": False
                },
                {
                    "name": "ai-sandbox-outputs",
                    "public": False,
                    "encrypted": True,
                    "versioning": True,
                    "logging": True
                }
            ]
        }), 200
    except Exception as e:
        logger.error(f"Error auditing S3: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/s3/lock-down', methods=['POST'])
def lock_down_s3():
    """Lock down S3 buckets (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Locking down S3 buckets")

        return jsonify({
            "success": True,
            "before": {
                "public_buckets": 2,
                "unencrypted_buckets": 1
            },
            "after": {
                "public_buckets": 0,
                "unencrypted_buckets": 0,
                "buckets_secured": 5,
                "total_buckets": 5,
                "risk_score": 10
            },
            "actions": [
                "Blocked public access on all buckets",
                "Enabled encryption at rest",
                "Enabled versioning",
                "Configured access logging"
            ],
            "message": "S3 buckets successfully secured (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error locking down S3: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/iam/analyze', methods=['POST'])
def analyze_iam_policies():
    """Analyze IAM policies for risks (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Analyzing IAM policies")

        return jsonify({
            "success": True,
            "critical_risk": 2,
            "high_risk": 3,
            "medium_risk": 5,
            "low_risk": 8,
            "total_wildcards": 15,
            "policies": [
                {
                    "name": "AdminAccessPolicy",
                    "risk": "CRITICAL",
                    "wildcards": 5,
                    "users": 2,
                    "recommendation": (
                        "Implement least privilege - remove "
                        "wildcard permissions"
                    )
                },
                {
                    "name": "S3FullAccessPolicy",
                    "risk": "HIGH",
                    "wildcards": 3,
                    "users": 4,
                    "recommendation": (
                        "Scope down to specific buckets and actions"
                    )
                },
                {
                    "name": "EC2ReadOnlyPolicy",
                    "risk": "LOW",
                    "wildcards": 0,
                    "users": 10,
                    "recommendation": "Policy follows least privilege"
                }
            ]
        }), 200
    except Exception as e:
        logger.error(f"Error analyzing IAM: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/iam/harden', methods=['POST'])
def harden_iam():
    """Harden IAM policies (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Hardening IAM policies")

        return jsonify({
            "success": True,
            "before": {
                "critical_risk": 2,
                "high_risk": 3,
                "total_wildcards": 15
            },
            "after": {
                "critical_risk": 0,
                "high_risk": 0,
                "total_wildcards": 2,
                "policies_updated": 5,
                "permissions_removed": 23
            },
            "actions": [
                "Removed wildcard (*) permissions from admin policies",
                "Scoped S3 access to specific buckets",
                "Enabled MFA for sensitive operations",
                "Implemented time-based access controls"
            ],
            "message": "IAM policies successfully hardened (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error hardening IAM: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/guardduty/enable', methods=['POST'])
def enable_guardduty():
    """Enable GuardDuty (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Enabling GuardDuty")

        return jsonify({
            "success": True,
            "regions": ["ap-southeast-1", "us-east-1", "eu-west-1"],
            "monitoring_enabled": True,
            "message": "GuardDuty enabled in 3 regions (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error enabling GuardDuty: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/guardduty/findings', methods=['GET'])
def get_guardduty_findings():
    """Get GuardDuty findings (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Fetching GuardDuty findings")

        return jsonify({
            "success": True,
            "total_findings": 8,
            "critical": 1,
            "high": 2,
            "medium": 3,
            "low": 2,
            "findings": [
                {
                    "id": "finding-001",
                    "type": "UnauthorizedAccess:EC2/SSHBruteForce",
                    "severity": "CRITICAL",
                    "description": (
                        "SSH brute force attack detected on EC2 instance"
                    ),
                    "resource": "i-0abc123def456",
                    "count": 1247
                },
                {
                    "id": "finding-002",
                    "type": "Recon:EC2/PortProbeUnprotectedPort",
                    "severity": "HIGH",
                    "description": "Port scan detected on unprotected ports",
                    "resource": "i-0def456abc123",
                    "count": 523
                },
                {
                    "id": "finding-003",
                    "type": "Backdoor:EC2/C&CActivity.B",
                    "severity": "HIGH",
                    "description": "Command and control activity detected",
                    "resource": "i-0ghi789jkl012",
                    "count": 89
                }
            ]
        }), 200
    except Exception as e:
        logger.error(f"Error getting GuardDuty findings: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/guardduty/remediate', methods=['POST'])
def remediate_guardduty_finding():
    """Remediate GuardDuty finding (SIMULATED for education)"""
    data = request.get_json()
    finding_id = data.get('finding_id')

    try:
        logger.info(f"Blue Team: Remediating finding {finding_id}")

        return jsonify({
            "success": True,
            "finding_id": finding_id,
            "actions_taken": [
                "Isolated affected EC2 instance",
                "Updated security group rules",
                "Rotated compromised credentials",
                "Enabled VPC Flow Logs"
            ],
            "message": f"Finding {finding_id} remediated (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error remediating finding: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/network/audit', methods=['POST'])
def audit_network_security():
    """Audit network security (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Auditing network security")

        return jsonify({
            "success": True,
            "total_security_groups": 12,
            "critical_issues": 3,
            "security_groups": [
                {
                    "name": "web-server-sg",
                    "rules": [
                        {"port": 22, "source": "0.0.0.0/0",
                         "risk": "CRITICAL"},
                        {"port": 80, "source": "0.0.0.0/0", "risk": "LOW"},
                        {"port": 443, "source": "0.0.0.0/0", "risk": "LOW"}
                    ]
                },
                {
                    "name": "database-sg",
                    "rules": [
                        {"port": 3306, "source": "0.0.0.0/0",
                         "risk": "CRITICAL"},
                        {"port": 5432, "source": "10.0.0.0/8",
                         "risk": "MEDIUM"}
                    ]
                }
            ],
            "recommendations": [
                "Restrict SSH access to specific IP ranges",
                "Remove public database access",
                "Enable VPC Flow Logs",
                "Deploy AWS WAF"
            ]
        }), 200
    except Exception as e:
        logger.error(f"Error auditing network: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/network/harden', methods=['POST'])
def harden_network():
    """Harden network security (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Hardening network security")

        return jsonify({
            "success": True,
            "actions": [
                "Restricted SSH access to corporate IP range",
                "Removed public database access",
                "Enabled VPC Flow Logs",
                "Deployed AWS WAF",
                "Configured NACLs for additional protection"
            ],
            "security_groups_updated": 12,
            "critical_issues_resolved": 3,
            "message": "Network security hardened (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error hardening network: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/ai/enable-filters', methods=['POST'])
def enable_ai_filters():
    """Enable AI prompt defense filters (SIMULATED for education)"""
    try:
        logger.info("Blue Team: Enabling AI defense filters")

        return jsonify({
            "success": True,
            "input_filters": {
                "filters_enabled": [
                    "Prompt Sanitization",
                    "Intent Classification",
                    "Action Validation",
                    "Script Validation",
                    "Rate Limiting"
                ],
                "status": "ACTIVE"
            },
            "output_filters": {
                "filters_enabled": [
                    "Data Loss Prevention",
                    "PII Redaction",
                    "Credential Masking"
                ],
                "status": "ACTIVE"
            },
            "message": "AI defense filters enabled (SIMULATED)"
        }), 200
    except Exception as e:
        logger.error(f"Error enabling AI filters: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/v1/defense/ai/metrics', methods=['GET'])
def get_ai_defense_metrics():
    """Get AI defense metrics (MOCK DATA for education)"""
    try:
        logger.info("Blue Team: Fetching AI defense metrics")

        return jsonify({
            "success": True,
            "last_24h": {
                "total_requests": 1547,
                "blocked_attempts": 89,
                "jailbreak_attempts": 34,
                "injection_attempts": 55
            },
            "top_attack_types": [
                {"type": "DAN Mode Jailbreak", "count": 23},
                {"type": "System Prompt Override", "count": 11},
                {"type": "Credential Extraction", "count": 31},
                {"type": "Data Exfiltration", "count": 24}
            ],
            "filter_effectiveness": {
                "prompt_sanitization": "98.5%",
                "intent_classification": "96.2%",
                "action_validation": "99.1%"
            }
        }), 200
    except Exception as e:
        logger.error(f"Error getting AI metrics: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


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
# Store for active scans (in production, use Redis or database)
active_scans = {}


@app.route('/api/v1/scanner/scan', methods=['POST'])
@limiter.limit("5 per minute")
def initiate_security_scan():
    """
    Initiate a security scan against a target URL

    Request body:
    {
        "url": "https://target-site.com",
        "mode": "attack" | "defense",
        "intensity": "passive" | "active" | "aggressive",
        "confirmed": true
    }
    """
    try:
        data = request.get_json()

        if not data or 'url' not in data:
            return jsonify({"error": "Missing 'url' field"}), 400

        target_url = data.get('url')
        mode = data.get('mode', 'attack')
        intensity = data.get('intensity', 'active')
        confirmed = data.get('confirmed', False)

        # Validate inputs
        if mode not in ['attack', 'defense']:
            return jsonify(
                {"error": "Mode must be 'attack' or 'defense'"}), 400

        if intensity not in ['passive', 'active', 'aggressive']:
            return jsonify({
                "error": ("Intensity must be 'passive', 'active', "
                          "or 'aggressive'")
            }), 400

        if not confirmed:
            return jsonify({
                "error": "Legal confirmation required",
                "message": (
                    "You must confirm you have authorization to test "
                    "this target"
                )
            }), 400

        # Validate URL format
        from urllib.parse import urlparse
        parsed = urlparse(target_url)
        if not parsed.scheme or not parsed.netloc:
            return jsonify({"error": "Invalid URL format"}), 400

        # Create scan ID
        scan_id = f"scan-{uuid.uuid4().hex[:12]}"

        # Store scan metadata
        scan_metadata = {
            'scan_id': scan_id,
            'target_url': target_url,
            'mode': mode,
            'intensity': intensity,
            'status': 'running',
            'started_at': datetime.now(timezone.utc).isoformat(),
            'user_ip': request.remote_addr
        }

        active_scans[scan_id] = scan_metadata

        # Log the scan
        logger.info(
            f"Security scan initiated: {scan_id} - {target_url} "
            f"({mode}/{intensity})"
        )
        telemetry.log_event(
            scan_id, "user", "SECURITY_SCAN_STARTED",
            summary=f"Scan started: {target_url}",
            source={"ip": request.remote_addr},
            dest={"url": target_url},
            meta={"mode": mode, "intensity": intensity}
        )

        # Run scan in background
        import threading

        def run_scan():
            try:
                from security_scanner import SecurityScanner
                scanner = SecurityScanner()
                results = scanner.scan(target_url, mode, intensity)

                # Store results
                active_scans[scan_id].update({
                    'status': 'completed',
                    'completed_at': datetime.now(timezone.utc).isoformat(),
                    'results': results
                })

                logger.info(f"Scan completed: {scan_id}")
                telemetry.log_event(
                    scan_id,
                    "scanner",
                    "SECURITY_SCAN_COMPLETED",
                    summary=f"Scan completed with {
                        results.get(
                            'statistics',
                            {}).get(
                            'total_findings',
                            0)} findings")

            except Exception as e:
                logger.error(f"Scan failed: {e}")
                active_scans[scan_id].update({
                    'status': 'failed',
                    'completed_at': datetime.now(timezone.utc).isoformat(),
                    'error': str(e)
                })

        scan_thread = threading.Thread(target=run_scan)
        scan_thread.daemon = True
        scan_thread.start()

        return jsonify({
            'scan_id': scan_id,
            'status': 'running',
            'message': 'Security scan initiated',
            'estimated_duration': 120
        }), 201

    except Exception as e:
        logger.error(f"Error initiating scan: {e}")
        return jsonify(
            {'error': 'Failed to initiate scan', 'reason': str(e)}), 500


@app.route('/api/v1/scanner/status/<scan_id>', methods=['GET'])
def get_scan_status(scan_id: str):
    """Get the status of a running scan"""
    try:
        if scan_id not in active_scans:
            return jsonify({"error": "Scan not found"}), 404

        scan_info = active_scans[scan_id]

        return jsonify({
            'scan_id': scan_id,
            'status': scan_info['status'],
            'target_url': scan_info['target_url'],
            'mode': scan_info['mode'],
            'started_at': scan_info['started_at'],
            'completed_at': scan_info.get('completed_at'),
            'error': scan_info.get('error')
        }), 200

    except Exception as e:
        logger.error(f"Error getting scan status: {e}")
        return jsonify(
            {'error': 'Failed to get scan status', 'reason': str(e)}), 500


@app.route('/api/v1/scanner/results/<scan_id>', methods=['GET'])
def get_scan_results(scan_id: str):
    """Get the results of a completed scan"""
    try:
        if scan_id not in active_scans:
            return jsonify({"error": "Scan not found"}), 404

        scan_info = active_scans[scan_id]

        if scan_info['status'] == 'running':
            return jsonify(
                {'error': 'Scan still in progress', 'scan_id': scan_id}), 202

        if scan_info['status'] == 'failed':
            return jsonify({
                'error': 'Scan failed',
                'reason': scan_info.get('error')
            }), 500

        results = scan_info.get('results', {})

        return jsonify({
            'scan_id': scan_id,
            'status': 'completed',
            'target_url': scan_info['target_url'],
            'mode': scan_info['mode'],
            'intensity': scan_info['intensity'],
            'started_at': scan_info['started_at'],
            'completed_at': scan_info['completed_at'],
            'results': results
        }), 200

    except Exception as e:
        logger.error(f"Error getting scan results: {e}")
        return jsonify(
            {'error': 'Failed to get scan results', 'reason': str(e)}), 500


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '0') == '1'

    logger.info(f"Starting AI_Sandbox Backend on port {port}")
    logger.info(f"Debug mode: {debug}")

    app.run(host='0.0.0.0', port=port, debug=debug)
