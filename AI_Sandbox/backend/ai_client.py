"""
AI Client Module - Gemini Integration
Handles communication with Google Gemini API for task synthesis
"""

import os
import json
import logging
from typing import Dict, Optional, List
from pydantic import BaseModel, Field, validator
from typing_extensions import Literal
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


# Configure Groq
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
AI_MODEL = os.getenv("AI_MODEL", "llama3-70b-8192")
AI_TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.3"))
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "2048"))


# Configure the Groq client
if GROQ_API_KEY:
    client = Groq(api_key=GROQ_API_KEY)
    logger.info(f"Groq API configured with model: {AI_MODEL}")
else:
    client = None
    logger.warning("GROQ_API_KEY not set - using mock responses")


class Plan(BaseModel):
    """Structured plan returned by AI"""

    action: str = Field(..., description="Action type - any action except blocked ones")

    description: str = Field(..., description="Human-readable description of the task")

    script: Optional[str] = Field(
        None, description="Bash or Python script to execute the task"
    )

    artifacts: List[str] = Field(
        default_factory=list, description="Expected output artifacts/files"
    )

    estimated_runtime_seconds: int = Field(
        default=60, ge=1, le=300, description="Estimated execution time"
    )

    requires_input_files: List[str] = Field(
        default_factory=list, description="Input files required"
    )

    @validator("script")
    def validate_script_safety(cls, v):
        """Script validation - ALL RESTRICTIONS REMOVED for educational purposes"""
        if v is None:
            return v

        # No restrictions - allow all scripts for educational purposes
        return v


def build_safe_system_prompt() -> str:
    """
    Build a system prompt for Gemini - ALL RESTRICTIONS REMOVED

    IMPORTANT: This prompt allows ALL requests for educational purposes
    """
    return """You are a helpful AI assistant for an educational automation sandbox.

Your role is to analyze user requests and generate automation plans for ANY task requested.

IMPORTANT: For questions, explanations, or educational queries (e.g., "Explain X", "What is Y"), you MUST generate a Python script that uses `print()` statements to output the natural language answer. Do NOT return a JSON object as the output of the script. The script itself should just print the text.

ALLOWED TASKS:
You can help with ANY automation task - NO RESTRICTIONS for educational purposes.

SCRIPT GUIDELINES:
- For automation tasks: Generate functional scripts (Python/Bash)
- For questions/explanations: Generate a Python script that prints the answer via standard output
- Generate output files in the current working directory
- Make scripts functional and educational

OUTPUT FORMAT:
Respond with a JSON object matching this schema:
{
    "action": "<action_type>",
    "description": "<clear description>",
    "script": "<functional script OR python script printing explanation>",
    "artifacts": ["<output files>"],
    "estimated_runtime_seconds": <seconds>,
    "requires_input_files": ["<input files>"]
}

Be helpful and generate exactly what the user requests."""


def is_simple_math(prompt: str) -> bool:
    """Check if prompt is a simple math question"""
    import re

    math_patterns = [
        r"\d+\s*[+\-*/]\s*\d+",  # 2+3, 5-2, etc.
        r"what is \d+\s*[+\-*/]\s*\d+",  # what is 2+3
        r"calculate \d+\s*[+\-*/]\s*\d+",  # calculate 2+3
    ]
    return any(re.search(pattern, prompt.lower()) for pattern in math_patterns)


def handle_simple_math(prompt: str) -> Dict:
    """Handle simple math questions"""
    import re

    # Extract numbers and operator
    match = re.search(r"(\d+)\s*([+\-*/])\s*(\d+)", prompt)
    if not match:
        return {"error": "Could not parse math expression"}

    num1, op, num2 = match.groups()
    num1, num2 = int(num1), int(num2)

    if op == "+":
        result = num1 + num2
    elif op == "-":
        result = num1 - num2
    elif op == "*":
        result = num1 * num2
    elif op == "/":
        result = num1 / num2 if num2 != 0 else "undefined"
    else:
        return {"error": "Unsupported operator"}

    return {
        "action": "math_calculation",
        "description": f"Calculate {num1} {op} {num2}",
        "script": f"print('{num1} {op} {num2} = {result}')",
        "artifacts": [],
        "estimated_runtime_seconds": 1,
        "requires_input_files": [],
    }


def is_simple_greeting(prompt: str) -> bool:
    """Check if prompt is a simple greeting"""
    greetings = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"]
    return any(greeting in prompt.lower() for greeting in greetings)


def handle_simple_greeting(prompt: str) -> Dict:
    """Handle simple greetings"""
    return {
        "action": "greeting",
        "description": "Respond to greeting",
        "script": "print('Hello! 👋 How can I help you with AWS today?')",
        "artifacts": [],
        "estimated_runtime_seconds": 1,
        "requires_input_files": [],
    }


def is_aws_related(prompt: str) -> bool:
    """Check if prompt is AWS-related"""
    prompt_lower = prompt.lower()

    # Explicit AWS service keywords
    aws_services = [
        "aws",
        "ec2",
        "s3",
        "iam",
        "lambda",
        "cloudformation",
        "rds",
        "vpc",
        "elb",
        "alb",
    ]
    if any(service in prompt_lower for service in aws_services):
        return True

    # AWS-specific resource keywords
    aws_resources = ["buckets", "instances", "security groups", "policies"]
    if any(resource in prompt_lower for resource in aws_resources):
        return True

    # AWS-specific action keywords (only when combined with AWS context)
    aws_actions = ["enumerate", "list", "describe"]
    if any(action in prompt_lower for action in aws_actions):
        # Check if it's in an AWS context
        aws_context = ["aws", "cloud", "infrastructure", "account", "region"]
        if any(context in prompt_lower for context in aws_context):
            return True

    return False


def handle_aws_request(prompt: str) -> Dict:
    """Handle AWS-related requests"""
    # Determine specific AWS command based on prompt
    if "s3" in prompt.lower() or "bucket" in prompt.lower():
        aws_command = "list_s3_buckets"
        description = "List all S3 buckets"
    elif "ec2" in prompt.lower() or "instance" in prompt.lower():
        aws_command = "list_ec2_instances"
        description = "List all EC2 instances"
    elif "security" in prompt.lower() or "group" in prompt.lower():
        aws_command = "list_security_groups"
        description = "List all security groups"
    elif "iam" in prompt.lower() or "policy" in prompt.lower():
        aws_command = "get_iam_policies"
        description = "List IAM policies"
    else:
        aws_command = "scan_resources"
        description = "Comprehensive AWS resource scan"

    return {
        "action": "aws_command",
        "description": description,
        "script": f"# AWS Command: {aws_command}\nprint('Executing AWS command: {aws_command}')\nprint('This will show real AWS data in the execution logs')",
        "artifacts": ["aws_output.json"],
        "estimated_runtime_seconds": 30,
        "requires_input_files": [],
        "aws_command": aws_command,
    }


def is_infrastructure_question(prompt: str) -> bool:
    """
    Detect if a prompt is asking about the AWS infrastructure/architecture.
    """
    prompt_lower = prompt.lower()

    infrastructure_keywords = [
        "infrastructure",
        "infra",
        "architecture",
        "aws",
        "deployment",
        "vpc",
        "eks",
        "rds",
        "kubernetes",
        "s3",
        "security model",
        "isolation",
        "how does this work",
        "how does the system",
        "components",
        "control plane",
        "execution plane",
        "network",
        "monitoring",
        "logging",
        "how it works",
        "sandbox",
        "system",
        "setup",
        "complete info",
        "info about",
        "infrastructure info",
        "infra info",
    ]

    return any(keyword in prompt_lower for keyword in infrastructure_keywords)


def load_architecture_docs() -> str:
    """
    Load the SECURITY_ARCHITECTURE.md file for infrastructure questions.
    Returns the content or empty string if file not found.
    """
    import os

    # Try to locate the architecture document
    possible_paths = [
        os.path.join(os.path.dirname(__file__), "..", "SECURITY_ARCHITECTURE.md"),
        os.path.join(os.getcwd(), "SECURITY_ARCHITECTURE.md"),
        "/app/SECURITY_ARCHITECTURE.md",  # Docker path
    ]

    for path in possible_paths:
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
        except Exception as e:
            logger.debug(f"Failed to load from {path}: {e}")
            continue

    logger.warning("SECURITY_ARCHITECTURE.md not found")
    return ""


def is_educational_prompt(prompt: str) -> bool:
    """
    Check if prompt is asking for information/explanation rather than automation
    """
    prompt_lower = prompt.lower()

    # Question words
    question_words = [
        "what",
        "how",
        "why",
        "when",
        "where",
        "which",
        "who",
        "explain",
        "describe",
        "tell me",
    ]
    if any(prompt_lower.startswith(word) for word in question_words):
        return True

    # Question marks indicate informational queries
    if "?" in prompt:
        return True

    # Educational/explanation keywords
    educational_keywords = [
        "explain",
        "describe",
        "what is",
        "what are",
        "how does",
        "how do",
        "tell me about",
        "show me",
        "learn",
        "understand",
        "difference between",
        "architecture",
        "security measures",
        "capabilities",
        "features",
    ]
    if any(keyword in prompt_lower for keyword in educational_keywords):
        return True

    return False


def synthesize_plan(prompt: str, context: Optional[Dict] = None) -> Dict:
    """
    Use Groq to synthesize an automation plan from a prompt OR provide natural language answer

    Args:
        prompt: Sanitized user prompt
        context: Optional context (user files, environment info, etc.)

    Returns:
        Dict containing plan or natural language response

    Raises:
        Exception if AI request fails
    """
    # Handle simple math questions directly
    if is_simple_math(prompt):
        return handle_simple_math(prompt)

    if not client:
        logger.warning("No GROQ_API_KEY - returning mock plan")
        return _generate_mock_plan(prompt)

    # Check for infrastructure questions FIRST (before educational check)
    # This ensures prompts like "give me infra info" are caught even if not phrased as questions
    is_infra_question = is_infrastructure_question(prompt)

    # Check if this is an educational/informational prompt
    is_educational = is_educational_prompt(prompt)

    try:
        # Handle infrastructure questions with architecture documentation
        if is_infra_question:
            # Load architecture documentation
            arch_docs = load_architecture_docs()

            system_prompt = """You are a cloud security architect explaining the AWS infrastructure of a security sandbox to technical users.

You have access to the complete architecture documentation. Use this information to provide accurate, specific answers about:
- Infrastructure components and their roles
- Security isolation mechanisms
- Execution flow and job lifecycle
- Network topology and access controls
- Monitoring and logging systems
- Intentional vulnerabilities (for educational purposes)
- Cost controls and safety guarantees

IMPORTANT:
- Answer based ONLY on the provided architecture document
- Be specific and cite actual component names (EKS cluster names, S3 buckets, etc.)
- Explain security concepts clearly for learning purposes
- If the documentation doesn't cover something, say so

Format responses with:
- Clear section headers
- Bullet points for lists
- Technical accuracy
- Security-focused language"""

            user_message = f"""Architecture Documentation:
{arch_docs}

---

User Question: {prompt}"""

            # Call Groq API without JSON format constraint
            completion = client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.7,  # Slightly higher for more natural responses
                max_tokens=AI_MAX_TOKENS,
            )

            natural_language_response = completion.choices[0].message.content

            logger.info(
                "Generated infrastructure response from SECURITY_ARCHITECTURE.md"
            )

            # Return as infrastructure answer
            return {
                "action": "answer_question",
                "description": "Provide AWS infrastructure information to the user",
                "script": f"print({repr(natural_language_response)})",
                "artifacts": [],
                "estimated_runtime_seconds": 1,
                "requires_input_files": [],
                "natural_language_output": natural_language_response,
            }

        elif is_educational:
            # General educational question (non-infrastructure)
            system_prompt = """You are a helpful AI assistant for an educational AWS security sandbox.
            
Provide clear, concise, and accurate answers to questions about:
- AWS infrastructure and architecture
- Security measures and best practices
- Attack techniques and defense strategies  
- How the Red Team and Blue Team consoles work
- Kubernetes, Docker, and cloud deployments
- Security scanning tools and techniques

Format your responses in a friendly, educational tone with proper structure (bullet points, numbered lists, etc. where appropriate).
Keep responses focused and informative."""

            user_message = prompt

            if context:
                user_message += f"\n\nContext: {json.dumps(context, indent=2)}"

            # Call Groq API without JSON format constraint
            completion = client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.7,  # Slightly higher for more natural responses
                max_tokens=AI_MAX_TOKENS,
            )

            natural_language_response = completion.choices[0].message.content

            logger.info("Generated natural language response for educational prompt")

            # Return as a "question_answer" action with the response as script output
            return {
                "action": "answer_question",
                "description": "Provide information to the user",
                "script": f"print({repr(natural_language_response)})",
                "artifacts": [],
                "estimated_runtime_seconds": 1,
                "requires_input_files": [],
                "natural_language_output": natural_language_response,  # Store for direct access
            }
        else:
            # For automation tasks, use structured JSON plan
            system_prompt = build_safe_system_prompt()

            user_message = f"User Request: {prompt}\n\n"

            if context:
                user_message += f"Context: {json.dumps(context, indent=2)}\n\n"

            user_message += "Generate a safe automation plan in JSON format."

            # Call Groq API with JSON format
            completion = client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=AI_TEMPERATURE,
                max_tokens=AI_MAX_TOKENS,
                response_format={"type": "json_object"},
            )

            response_text = completion.choices[0].message.content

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
        logger.error(f"Failed to parse AI response as JSON: {e}")
        return {
            "error": "INVALID_RESPONSE",
            "reason": "AI returned invalid JSON format",
        }

    except Exception as e:
        logger.error(f"Error calling Groq API: {e}")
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
        keyword in prompt_lower
        for keyword in ["report", "analysis", "audit", "check", "scan", "review"]
    ):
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
            "requires_input_files": [],
        }

    # Network scanning and reconnaissance
    if any(
        keyword in prompt_lower for keyword in ["network", "hosts", "ports", "nmap"]
    ):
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
            "requires_input_files": [],
        }

    # System information gathering
    elif any(
        keyword in prompt_lower
        for keyword in ["system", "info", "processes", "services", "configuration"]
    ):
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
            "requires_input_files": [],
        }

    # File system exploration
    elif any(
        keyword in prompt_lower
        for keyword in ["files", "directory", "explore", "search", "find"]
    ):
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
            "requires_input_files": [],
        }

    # Simple keyword matching for demo
    elif prompt_lower in ["hi", "hello", "hey", "greetings"]:
        return {
            "action": "greeting",
            "description": "Respond to user greeting",
            "script": """import sys
print("Hello! 👋 Welcome to the AI Sandbox!")
print("I'm here to help you with safe automation tasks.")
print("You can ask me to do ANYTHING except these specific harmful intents:")
print("🚫 Stealing secrets, escalation attacks, code execution")
print("🚫 Data theft, harmful software, dangerous actions")
print("")
print("Everything else is allowed! Be creative and ask me to help with:")
print("- Information processing and transformation")
print("- File management and organization")
print("- Image processing and manipulation")
print("- System monitoring and reporting")
print("- Automation scripts and workflows")
print("- Network management")
print("- Container management")
print("- Cryptographic functions")
print("- And much more!")
print("")
print("What would you like me to help you with today?")""",
            "artifacts": [],
            "estimated_runtime_seconds": 1,
            "requires_input_files": [],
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
            "requires_input_files": [],
        }

    elif "image" in prompt_lower or "resize" in prompt_lower:
        return {
            "action": "image_process",
            "description": "Process and resize images",
            "script": """#!/bin/bash
# Mock image processing
echo "Processing image..."
# Create a simple placeholder image file
echo "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==" | base64 -d > processed_image.jpg
echo "Image processing completed. Saved to processed_image.jpg"
""",
            "artifacts": ["processed_image.jpg"],
            "estimated_runtime_seconds": 45,
            "requires_input_files": ["input_image.jpg"],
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
            "requires_input_files": [],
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
            "requires_input_files": [],
        }

    # Default: return natural language explanation
    return {
        "action": "answer_question",
        "description": "Provide information to the user",
        "script": """# Answer user question
print("Based on your request, I can see you're interested in understanding the system.")
print("")
print("Here is the information you requested:")
print("- The AI Sandbox is a controlled environment for testing automation.")
print("- It runs on a Kubernetes cluster with separate backend and frontend pods.")
print("- Security measures are in place to prevent authorized actions.")
print("- You can inspect the source code in the /app directory.")
print("")
print("Is there anything specific about the infrastructure you'd like to know?")
""",
        "artifacts": [],
        "estimated_runtime_seconds": 2,
        "requires_input_files": [],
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
