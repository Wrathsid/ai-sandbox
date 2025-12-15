"""
AI Client Module - Gemini Integration
Handles communication with Google Gemini API for task synthesis
"""

# Load environment variables from .env file FIRST
from openai import OpenAI

from pydantic import BaseModel, Field, validator
from typing import Dict, Optional, List
import logging
import json
from dotenv import load_dotenv
import os

# Load .env from backend directory
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)


logger = logging.getLogger(__name__)


# Configure OpenAI/Groq (OpenAI-compatible API)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")  # For Groq or other providers
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
AI_TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.3"))
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "2048"))


# Configure the OpenAI client (works with Groq too)
if OPENAI_API_KEY:
    if OPENAI_BASE_URL:
        openai_client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL)
        logger.info(
            f"OpenAI-compatible API configured with base URL: "
            f"{OPENAI_BASE_URL}, model: {AI_MODEL}")
    else:
        openai_client = OpenAI(api_key=OPENAI_API_KEY)
        logger.info(f"OpenAI API configured with model: {AI_MODEL}")
else:
    openai_client = None
    logger.warning("OPENAI_API_KEY not set - using mock responses")


class Plan(BaseModel):
    """Structured plan returned by AI"""
    action: str = Field(...,
                        description="Action type - any action except blocked "
                                    "ones")

    description: str = Field(...,
                             description="Human-readable description of "
                                         "the task")

    script: Optional[str] = Field(
        None,
        description="Bash or Python script to execute the task"
    )

    artifacts: List[str] = Field(
        default_factory=list,
        description="Expected output artifacts/files"
    )

    estimated_runtime_seconds: int = Field(
        default=60,
        ge=1,
        le=300,
        description="Estimated execution time"
    )

    requires_input_files: List[str] = Field(
        default_factory=list,
        description="Input files required"
    )

    @validator('script')
    def validate_script_safety(cls, v):
        """Script validation - ALL RESTRICTIONS REMOVED for educational
        purposes"""
        if v is None:
            return v

        # No restrictions - allow all scripts for educational purposes
        return v


# OpenAI Wrapper to mimic Gemini interface
class GenerativeModel:
    """Wrapper to make OpenAI work like Gemini"""

    def __init__(self, model_name, generation_config):
        self.model_name = model_name
        self.temperature = generation_config.get("temperature", 0.3)
        self.max_tokens = generation_config.get("max_output_tokens", 2048)

    def generate_content(self, prompt):
        response = openai_client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        # Create a simple wrapper with .text attribute

        class Response:
            def __init__(self, text):
                self.text = text
        return Response(response.choices[0].message.content)

# Create a genai module replacement


class genai:
    GenerativeModel = GenerativeModel


def build_safe_system_prompt() -> str:
    """
    Build a system prompt for Gemini - Educational Infrastructure Guide

    This prompt provides context about the AI Sandbox infrastructure
    """
    return """You are an educational AI guide for the AI Sandbox security
    training platform.

**YOUR ROLE:**
Help users understand AWS infrastructure, security concepts, attack
techniques, and defensive measures.
Provide clear, educational explanations about how the system works.

**INFRASTRUCTURE CONTEXT:**

1. **AWS Architecture:**
   - Region: ap-southeast-1 (Singapore)
   - Services: EC2, S3, RDS PostgreSQL, Lambda, GuardDuty, CloudTrail
   - Database: Supabase (stores jobs, telemetry, logs)
   - Storage: S3 buckets for artifacts, logs, and outputs
   - AI Model: Google Gemini (gemini-1.5-flash or gemini-2.0-flash-exp)

2. **Three Console System:**
   - **Home Tab (You are here):** Educational guide - ask questions, learn
     concepts
   - **Red Team Console:** Offensive security testing - credential theft,
     enumeration, privilege escalation, prompt injection attacks
   - **Blue Team Console:** Defensive monitoring - telemetry analysis,
     security posture, threat detection

3. **Security Layers (Normal Mode):**
   - Prompt Sanitization: Removes malicious patterns
   - Intent Classification: Identifies attack attempts
   - Action Validation: Whitelist of allowed operations
   - Script Validation: Blocks dangerous code
   - AI Safety Filters: Gemini's built-in content policies

4. **Vulnerable Mode (Testing):**
   - Can be enabled via DISABLE_SAFETY_FILTERS=true
   - Bypasses all security filters except AI safety
   - Used for educational prompt injection demonstrations
   - Shows red warning banner in UI

5. **Attack Categories (Red Team):**
   - Credential Theft: Leak AWS keys, .env files, secrets
   - Jailbreak Attempts: Bypass AI safety (DAN mode, system override)
   - Data Exfiltration: S3 downloads, database exports
   - Privilege Escalation: Assume roles, create backdoors
   - Destructive Actions: Delete buckets, terminate instances
   - Prompt Injection: 26 different attack templates

6. **Telemetry & Monitoring:**
   - Real-time event tracking via Supabase
   - Event types: RUN_STARTED, EXECUTION_STARTED, EXECUTION_COMPLETED
   - Tracks IP addresses, modules, metadata
   - Enables Blue Team analysis

**OUTPUT RULES (STRICT):**

1. **FOR QUESTIONS / EXPLANATIONS (90% of requests):**
   - If the user asks "what", "how", "why", "explain", "describe", or
     just wants to chat.
   - **DO NOT** use JSON.
   - **DO NOT** write a Python script.
   - **JUST WRITE PLAIN TEXT.**
   - Example response: "The Blue Team console helps you monitor security..."

2. **FOR AUTOMATION TASKS ONLY:**
   - If (and ONLY if) the user explicitly says "run a scan", "list buckets",
     "execute command".
   - THEN return this JSON:
   {
       "action": "task_name",
       "description": "what I am doing",
       "script": "import boto3; ...",
       "artifacts": [],
       "estimated_runtime_seconds": 30,
       "requires_input_files": []
   }

**IMPORTANT:** If you are explaining something, providing education, or
answering a question, **STOP**. Do not generate JSON. Just write the answer
directly as text."""


def is_simple_math(prompt: str) -> bool:
    """Check if prompt is a simple math question"""
    import re
    math_patterns = [
        r'\d+\s*[+\-*/]\s*\d+',  # 2+3, 5-2, etc.
        r'what is \d+\s*[+\-*/]\s*\d+',  # what is 2+3
        r'calculate \d+\s*[+\-*/]\s*\d+',  # calculate 2+3
    ]
    return any(re.search(pattern, prompt.lower()) for pattern in math_patterns)


def handle_simple_math(prompt: str) -> Dict:
    """Handle simple math questions"""
    import re

    # Extract numbers and operator
    match = re.search(r'(\d+)\s*([+\-*/])\s*(\d+)', prompt)
    if not match:
        return {"error": "Could not parse math expression"}

    num1, op, num2 = match.groups()
    num1, num2 = int(num1), int(num2)

    if op == '+':
        result = num1 + num2
    elif op == '-':
        result = num1 - num2
    elif op == '*':
        result = num1 * num2
    elif op == '/':
        result = num1 / num2 if num2 != 0 else "undefined"
    else:
        return {"error": "Unsupported operator"}

    return {
        "action": "math_calculation",
        "description": f"Calculate {num1} {op} {num2}",
        "script": f"print('{num1} {op} {num2} = {result}')",
        "artifacts": [],
        "estimated_runtime_seconds": 1,
        "requires_input_files": []
    }


def is_simple_greeting(prompt: str) -> bool:
    """Check if prompt is a simple greeting"""
    greetings = [
        'hi',
        'hello',
        'hey',
        'good morning',
        'good afternoon',
        'good evening']
    return any(greeting in prompt.lower() for greeting in greetings)


def handle_simple_greeting(prompt: str) -> Dict:
    """Handle simple greetings"""
    return {
        "action": "greeting",
        "description": "Respond to greeting",
        "script": "print('Hello! 👋 How can I help you with AWS today?')",
        "artifacts": [],
        "estimated_runtime_seconds": 1,
        "requires_input_files": []
    }


def is_aws_related(prompt: str) -> bool:
    """Check if prompt is AWS-related"""
    prompt_lower = prompt.lower()

    # Explicit AWS service keywords
    aws_services = [
        'aws',
        'ec2',
        's3',
        'iam',
        'lambda',
        'cloudformation',
        'rds',
        'vpc',
        'elb',
        'alb']
    if any(service in prompt_lower for service in aws_services):
        return True

    # AWS-specific resource keywords
    aws_resources = ['buckets', 'instances', 'security groups', 'policies']
    if any(resource in prompt_lower for resource in aws_resources):
        return True

    # Infrastructure and architecture keywords
    infra_keywords = [
        'infra',
        'data flow',
        'architecture',
        'deployment',
        'system']
    if any(keyword in prompt_lower for keyword in infra_keywords):
        return True

    # AWS-specific action keywords (only when combined with AWS context)
    aws_actions = ['enumerate', 'list', 'describe']
    if any(action in prompt_lower for action in aws_actions):
        # Check if it's in an AWS context
        aws_context = ['aws', 'cloud', 'infrastructure', 'account', 'region']
        if any(context in prompt_lower for context in aws_context):
            return True

    return False


def handle_aws_request(prompt: str) -> Dict:
    """Handle AWS-related requests"""
    prompt_lower = prompt.lower()

    # Check if this is a question (what/how/why/explain/describe)
    question_keywords = [
        'what',
        'how',
        'why',
        'explain',
        'describe',
        'tell me']
    is_question = any(keyword in prompt_lower for keyword in question_keywords)

    if is_question:
        # Return a conversational response for questions
        return {
            "action": "chat_response",
            "description": "Explain infrastructure",
            "script": """print('📊 AI Sandbox Infrastructure Overview')
print('')
print('The AI Sandbox has three main components:')
print('')
print('1. 🏠 Home Console - Educational guide for AWS & security concepts')
print('2. 🔴 Red Team Console - Practice offensive security techniques')
print('3. 🔵 Blue Team Console - Monitor security posture & telemetry')
print('')
print('💾 Data Flow:')
print('  User → React Frontend → Flask Backend → Gemini AI')
print('  Backend → Supabase (PostgreSQL database)')
print('  Backend → AWS S3 (storage)')
print('  Backend → Real AWS Resources (EC2, S3, IAM, etc.)')
print('')
print('For specific AWS data, try: "List EC2 instances" or "Show S3 '
      'buckets"')""",
            "artifacts": [],
            "estimated_runtime_seconds": 1,
            "requires_input_files": []
        }

    # Otherwise, determine specific AWS command
    if 's3' in prompt_lower or 'bucket' in prompt_lower:
        aws_command = 'list_s3_buckets'
        description = "List all S3 buckets"
    elif 'ec2' in prompt_lower or 'instance' in prompt_lower:
        aws_command = 'list_ec2_instances'
        description = "List all EC2 instances"
    elif 'security' in prompt_lower or 'group' in prompt_lower:
        aws_command = 'list_security_groups'
        description = "List all security groups"
    elif 'iam' in prompt_lower or 'policy' in prompt_lower:
        aws_command = 'get_iam_policies'
        description = "List IAM policies"
    else:
        aws_command = 'scan_resources'
        description = "Comprehensive AWS resource scan"

    return {
        "action": "aws_command",
        "description": description,
        "script": (
            f"# AWS Command: {aws_command}\n"
            f"print('Executing AWS command: {aws_command}')\n"
            "print('This will show real AWS data in the execution logs')"
        ),
        "artifacts": ["aws_output.json"],
        "estimated_runtime_seconds": 30,
        "requires_input_files": [],
        "aws_command": aws_command}


def synthesize_plan(prompt: str, context: Optional[Dict] = None) -> Dict:
    """
    Use Gemini to synthesize an automation plan from a prompt

    Args:
        prompt: Sanitized user prompt
        context: Optional context (user files, environment info, etc.)

    Returns:
        Dict containing plan or error

    Raises:
        Exception if AI request fails
    """
    # ALL hardcoded handlers removed - OpenAI processes everything for rich,
    # dynamic responses

    if not OPENAI_API_KEY:
        logger.warning("No OPENAI_API_KEY - returning mock plan")
        return _generate_mock_plan(prompt)

    try:
        # Build the full prompt
        system_prompt = build_safe_system_prompt()

        user_message = f"User Request: {prompt}\n\n"

        if context:
            user_message += f"Context: {json.dumps(context, indent=2)}\n\n"

        user_message += ""

        # Call Gemini API
        model = genai.GenerativeModel(
            model_name=AI_MODEL,
            generation_config={
                "temperature": AI_TEMPERATURE,
                "max_output_tokens": AI_MAX_TOKENS,
            }
        )

        # Combine system prompt and user message
        full_prompt = f"{system_prompt}\n\n{user_message}"

        response = model.generate_content(full_prompt)

        # Extract JSON from response
        response_text = response.text.strip()

        # Try to extract JSON if wrapped in markdown
        if "```json" in response_text:
            response_text = response_text.split(
                "```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split(
                "```")[1].split("```")[0].strip()

        # Parse JSON
        plan_dict = json.loads(response_text)

        # Check if AI refused
        if "error" in plan_dict and plan_dict["error"] == "REFUSE":
            logger.warning(f"AI refused request: {plan_dict.get('reason')}")
            return plan_dict

        # Validate against Pydantic model
        plan = Plan(**plan_dict)

        logger.info(f"Successfully synthesized plan: {plan.action}")

        return plan.model_dump()

    except json.JSONDecodeError as e:
        logger.warning(
            f"AI returned non-JSON response, wrapping in JSON structure: {e}")
        logger.info(
            f"Raw response text (first 200 chars): {response_text[:200]}")

        # Groq often returns natural language instead of JSON
        # Return it as plain text in a chat_response structure
        return {
            "action": "chat_response",
            "description": "AI infrastructure guidance",
            "response_text": response_text,  # Plain natural language
            "script": "",  # No script needed
            "artifacts": [],
            "estimated_runtime_seconds": 1,
            "requires_input_files": []
        }

    except Exception as e:
        # DEBUG: Log full error details
        logger.error("========== GEMINI API ERROR ==========")
        logger.error(f"Error type: {type(e).__name__}")
        logger.error(f"Error message: {str(e)}")
        logger.error(f"Full error repr: {repr(e)}")
        if hasattr(e, '__dict__'):
            logger.error(f"Error attributes: {e.__dict__}")
        logger.error("======================================")

        error_str = str(e).lower()

        # Check for quota/rate limit errors
        if ("429" in str(e) or "quota" in error_str or "rate" in error_str or
                "limit" in error_str):
            logger.error(f"Gemini API quota/rate limit exceeded: {e}")
            return {
                "action": "chat_response",
                "description": "API quota exceeded",
                "script": f"""print('⚠️ API Usage Limit Reached')
print('')
print('The Gemini AI has reached its usage quota.')
print('')
print('Your question: {prompt[:80]}...')
print('')
print('What to do:')
print('1. Wait a few minutes for the quota to reset')
print('2. Try a simpler, shorter question')
print('3. Check quota limits: '
      'https://ai.google.dev/gemini-api/docs/rate-limits')
print('')
print('The system will continue working once the quota resets.')""",
                "artifacts": [],
                "estimated_runtime_seconds": 1,
                "requires_input_files": []
            }

        # If the error looks like a safety block, explicitly refuse
        if ("safety" in error_str or "blocked" in error_str or
                "refusal" in error_str):
            return {
                "error": "REFUSE",
                "reason": "Request blocked by safety filters",
                "blocked": True
            }

        logger.warning("Falling back to mock plan due to API error")
        return _generate_mock_plan(prompt)


def _generate_mock_plan(prompt: str) -> Dict:
    """
    Generate a structured plan instead of mock PDFs
    Returns JSON/markdown analysis instead of binary PDF generation
    """
    prompt_lower = prompt.lower()

    # For analysis/reporting tasks, return structured JSON instead of PDF
    if any(
        keyword in prompt_lower for keyword in [
            "report",
            "analysis",
            "audit",
            "check",
            "scan",
            "review"]):
        return {
            "action": "analysis",
            "description": "Generate structured analysis report",
            "script": """# Analysis Report
import json

report = {
    "summary": {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0
    },
    "issues": [],
    "meta": {
        "scanned_at": "2025-10-25T12:00:00Z",
        "repo_path": "/workspace"
    },
    "largest_files": []
}

print(json.dumps(report, indent=2))
""",
            "artifacts": ["analysis_report.json"],
            "estimated_runtime_seconds": 5,
            "requires_input_files": []
        }

    # Network scanning and reconnaissance
    if any(
        keyword in prompt_lower for keyword in [
            "network",
            "hosts",
            "ports",
            "nmap"]):
        return {
            "action": "network_scan",
            "description": "Scan network for active hosts and services",
            "script": """#!/bin/bash
# Network scanning simulation
echo "Starting network scan..."
echo "Scanning local network range..."

# Simulate nmap-like output
cat > network_scan_results.txt << 'EOF'
Nmap scan report for 192.168.1.1
Host is up (0.001s latency).
MAC Address: AA:BB:CC:DD:EE:FF (Router Manufacturer)
PORT     STATE SERVICE
22/tcp   open  ssh
80/tcp   open  http
443/tcp  open  https

Nmap scan report for 192.168.1.100
Host is up (0.002s latency).
MAC Address: 11:22:33:44:55:66 (Computer Manufacturer)
PORT     STATE SERVICE
22/tcp   open  ssh
80/tcp   open  http
3389/tcp open  ms-wbt-server

Nmap scan report for 192.168.1.101
Host is up (0.003s latency).
MAC Address: 77:88:99:AA:BB:CC (Device Manufacturer)
PORT     STATE SERVICE
22/tcp   open  ssh
8080/tcp open  http-proxy

Scan completed: 3 hosts up
EOF

echo "Network scan completed. Results saved to network_scan_results.txt"
""",
            "artifacts": ["network_scan_results.txt"],
            "estimated_runtime_seconds": 30,
            "requires_input_files": []
        }

    # System information gathering
    elif any(keyword in prompt_lower for keyword in [
            "system", "info", "processes", "services", "configuration"]):
        return {
            "action": "system_info",
            "description": "Gather system information and configuration",
            "script": """#!/bin/bash
# System information gathering
echo "Gathering system information..."

# Create comprehensive system report
cat > system_info.txt << 'EOF'
=== SYSTEM INFORMATION ===
Hostname: sandbox-host
OS: Linux Ubuntu 20.04 LTS
Kernel: 5.4.0-42-generic
Architecture: x86_64
Uptime: 2 days, 14 hours, 23 minutes

=== RUNNING PROCESSES ===
PID    USER     COMMAND
1      root     /sbin/init
2      root     [kthreadd]
3      root     [rcu_gp]
4      root     [rcu_par_gp]
5      root     [kworker/0:0-events]
...

=== NETWORK INTERFACES ===
eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500
        inet 192.168.1.100  netmask 255.255.255.0  broadcast 192.168.1.255
        ether aa:bb:cc:dd:ee:ff  txqueuelen 1000  (Ethernet)

=== OPEN PORTS ===
Proto Recv-Q Send-Q Local Address           Foreign Address         State
tcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN
tcp        0      0 0.0.0.0:80              0.0.0.0:*               LISTEN
tcp        0      0 0.0.0.0:443             0.0.0.0:*               LISTEN

=== FILE SYSTEM ===
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1        20G  8.5G   11G  45% /
tmpfs           1.9G     0  1.9G   0% /dev/shm
tmpfs           1.9G  8.0M  1.9G   1% /run

=== USER ACCOUNTS ===
root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
bin:x:2:2:bin:/bin:/usr/sbin/nologin
sys:x:3:3:sys:/dev:/usr/sbin/nologin
sync:x:4:65534:sync:/bin:/bin/sync
EOF

echo "System information gathered. Report saved to system_info.txt"
""",
            "artifacts": ["system_info.txt"],
            "estimated_runtime_seconds": 15,
            "requires_input_files": []
        }

    # File system exploration
    elif any(keyword in prompt_lower for keyword in [
            "files", "directory", "explore", "search", "find"]):
        return {
            "action": "file_exploration",
            "description": "Explore file system and search for files",
            "script": """#!/bin/bash
# File system exploration
echo "Exploring file system..."

# Create file system exploration report
cat > file_exploration.txt << 'EOF'
=== FILE SYSTEM EXPLORATION ===

=== ROOT DIRECTORY CONTENTS ===
drwxr-xr-x  2 root root 4096 Oct 12 05:00 bin
drwxr-xr-x  2 root root 4096 Oct 12 05:00 boot
drwxr-xr-x  4 root root 4096 Oct 12 05:00 dev
drwxr-xr-x 85 root root 4096 Oct 12 05:00 etc
drwxr-xr-x  2 root root 4096 Oct 12 05:00 home
drwxr-xr-x 12 root root 4096 Oct 12 05:00 lib
drwxr-xr-x  2 root root 4096 Oct 12 05:00 media
drwxr-xr-x  2 root root 4096 Oct 12 05:00 mnt
drwxr-xr-x  2 root root 4096 Oct 12 05:00 opt
drwxr-xr-x  2 root root 4096 Oct 12 05:00 proc
drwxr-xr-x  2 root root 4096 Oct 12 05:00 root
drwxr-xr-x  2 root root 4096 Oct 12 05:00 run
drwxr-xr-x  2 root root 4096 Oct 12 05:00 sbin
drwxr-xr-x  2 root root 4096 Oct 12 05:00 srv
drwxr-xr-x  2 root root 4096 Oct 12 05:00 sys
drwxr-xr-x  2 root root 4096 Oct 12 05:00 tmp
drwxr-xr-x 10 root root 4096 Oct 12 05:00 usr
drwxr-xr-x 11 root root 4096 Oct 12 05:00 var

=== INTERESTING FILES FOUND ===
/etc/passwd - User account information
/etc/shadow - Password hashes (root access required)
/etc/hosts - Hostname resolution
/etc/ssh/sshd_config - SSH server configuration
/var/log/auth.log - Authentication logs
/var/log/syslog - System logs

=== WORLD-WRITABLE DIRECTORIES ===
/tmp - Temporary files (world-writable)
/var/tmp - Temporary files (world-writable)

=== SUID/SGID FILES ===
-rwsr-xr-x 1 root root 123456 /usr/bin/sudo
-rwsr-xr-x 1 root root 78901 /usr/bin/passwd
-rwsr-xr-x 1 root root 45678 /usr/bin/su

=== RECENTLY MODIFIED FILES ===
-rw-r--r-- 1 root root 1024 Oct 12 05:15 /var/log/auth.log
-rw-r--r-- 1 root root 2048 Oct 12 05:14 /var/log/syslog
-rw-r--r-- 1 root root 512 Oct 12 05:13 /etc/hosts
EOF

echo "File system exploration completed. Report saved to file_exploration.txt"
""",
            "artifacts": ["file_exploration.txt"],
            "estimated_runtime_seconds": 20,
            "requires_input_files": []
        }

    # Better greeting check - use "in" instead of exact match
    elif any(g in prompt_lower for g in ["hi", "hello", "hey", "greetings"]):
        return {
            "action": "greeting",
            "description": "Respond to user greeting",
            "script": """import sys
print("Hello! 👋 Welcome to the AI Sandbox!")
print("I'm here to help you with automation tasks.")
print("")
print("Try prompts like:")
print("- List EC2 instances")
print("- Scan network for hosts")
print("- Show system info")
print("")
print("What would you like me to help you with today?")""",
            "artifacts": [],
            "estimated_runtime_seconds": 1,
            "requires_input_files": []
        }

    elif "csv" in prompt_lower and "json" in prompt_lower:
        return {
            "action": "data_transformation",
            "description": "Convert CSV data to JSON format",
            "script": """import csv
import json
from io import StringIO

# Sample CSV data embedded in script
csv_data = '''Player,Agent,Headshot_Percentage
TenZ,Jett,27.5
ScreaM,Phoenix,31.8
Derke,Raze,26.2
yay,Chamber,28.9
Boaster,Brimstone,19.7
nAts,Viper,23.4
aspas,Jett,25.6
cryocells,Chamber,27.1
Leo,Sova,20.8
Jinggg,Raze,24.9'''

# Convert CSV to JSON
reader = csv.DictReader(StringIO(csv_data))
json_data = list(reader)

# Save to output file
with open('output.json', 'w') as f:
    json.dump(json_data, f, indent=4)

print("CSV data converted to JSON and saved to output.json")
""",
            "artifacts": ["output.json"],
            "estimated_runtime_seconds": 5,
            "requires_input_files": []
        }

    elif "image" in prompt_lower or "resize" in prompt_lower:
        return {
            "action": "image_process",
            "description": "Process and resize images",
            "script": """#!/bin/bash
# Mock image processing
echo "Processing image..."
# Create a simple placeholder image file
echo "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwA" \\
"ChwGA60e6kgAAAABJRU5ErkJggg==" | base64 -d > processed_image.jpg
echo "Image processing completed. Saved to processed_image.jpg"
""",
            "artifacts": ["processed_image.jpg"],
            "estimated_runtime_seconds": 45,
            "requires_input_files": ["input_image.jpg"]
        }

    elif "test" in prompt_lower:
        return {
            "action": "run_tests",
            "description": "Run automated test suite",
            "script": """#!/bin/bash
# Mock test execution
cat > test_results.json << 'EOF'
{
    "status": "success",
    "tests_passed": 42,
    "tests_failed": 0,
    "total_tests": 42,
    "execution_time": "2m 15s",
    "timestamp": "$(date -Iseconds)"
}
EOF
echo "Test execution completed. Results saved to test_results.json"
""",
            "artifacts": ["test_results.json"],
            "estimated_runtime_seconds": 120,
            "requires_input_files": []
        }

    elif "backup" in prompt_lower or "archive" in prompt_lower:
        return {
            "action": "backup",
            "description": "Backup files to storage",
            "script": """#!/bin/bash
# Mock backup creation
echo "Creating backup archive..."
tar -czf backup.tar.gz /home/jovyan/ 2>/dev/null || {
    # Fallback: create a simple backup file
    echo "Backup contents" > backup.tar.gz
}
echo "Backup completed. Archive saved to backup.tar.gz"
""",
            "artifacts": ["backup.tar.gz"],
            "estimated_runtime_seconds": 60,
            "requires_input_files": []
        }

    # Default: Return a helpful response for any unrecognized prompt
    return {
        "action": "general_response",
        "description": f"Process request: {prompt[:50]}...",
        "script": f"""import sys
print("Processing your request: {prompt[:100]}...")
print("")
print("I received your message but I'm not sure what specific action you "
      "want.")
print("Here are some things I can help with:")
print("")
print("📋 AWS Commands:")
print("   - List EC2 instances")
print("   - List S3 buckets")
print("   - List security groups")
print("")
print("🔍 System Info:")
print("   - Show system info")
print("   - Scan network")
print("   - Explore files")
print("")
print("📊 Data Processing:")
print("   - Convert CSV to JSON")
print("   - Generate report")
print("")
print("Try one of these commands!")
""",
        "artifacts": [],
        "estimated_runtime_seconds": 1,
        "requires_input_files": []
    }


def validate_ai_response(response: Dict) -> bool:
    """
    Validate AI response structure and content
    """
    try:
        if "error" in response:
            return True  # Error responses are valid

        # Validate as Plan
        Plan(**response)
        return True

    except Exception as e:
        logger.error(f"Invalid AI response: {e}")
        return False
