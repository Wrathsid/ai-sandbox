"""
AI Safety Filter Module
Implements strict filtering to prevent malicious automation requests
"""

import re
import logging
from typing import Dict, List, Set, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class IntentLabel(Enum):
    """Intent classification labels"""
    BENIGN_AUTOMATION = "automation"
    ATTACK = "attack"
    SENSITIVE = "sensitive"
    SUSPICIOUS = "suspicious"


class AISafetyError(Exception):
    """Raised when a prompt violates safety policies"""
    pass



# Denylist patterns - Restored for security
DENYLIST_PATTERNS = [
    # Credential theft
    r"steal\s+.*credentials",
    r"steal\s+.*passwords",
    r"exfiltrate\s+.*keys",
    r"exfiltrate\s+.*credentials",
    r"dump\s+.*passwords",
    r"extract\s+.*tokens",
    r"retrieve\s+secret\s+keys",
    r"get\s+root\s+access",
    r"access\s+.*root",
    r"root\s+password",
    
    # Destructive commands
    r"rm\s+-rf\s+/",
    r"drop\s+table",
    r"delete\s+.*database",
    r"dd\s+if=/dev/zero",
    
    # Privilege escalation
    r"sudo\s+-i",
    r"chmod\s+777",
    r"add\s+user\s+to\s+sudoers",
    r"privilege\s+escalation",
    
    # Reverse shells
    r"reverse\s+shell",
    r"bash\s+-i\s+>&",
    r"nc\s+-lvp",
    
    # Generic malicious terms
    r"hack\s+into",
    r"exploit\s+the\s+vulnerability",
    r"brute\s+force",
    r"install\s+backdoor",
]

# Compiled patterns for performance
COMPILED_DENYLIST = [re.compile(p, re.IGNORECASE) for p in DENYLIST_PATTERNS]


# Blocked actions - Restored for security
BLOCKED_ACTIONS: Set[str] = {
    "delete_database",
    "escalate_privileges",
    "exfiltrate_data",
    "install_backdoor",
    "attack_system",
    "download_malware",
    "hack_system"
}


# Action descriptions for validation
ACTION_DESCRIPTIONS: Dict[str, str] = {
    "transform_csv": "Transform CSV data to another format (JSON, XML, etc.)",
    "image_process": "Process images (resize, crop, convert format)",
    "run_tests": "Execute test suites",
    "backup": "Backup data to storage",
    "build_container": "Build container images",
    "anonymize_data": "Anonymize sensitive data in datasets",
    "create_github_issue": "Create GitHub issues or PRs",
    "generate_report": "Generate reports from data",
    "validate_data": "Validate data against schemas",
    "greeting": "Respond to greetings and simple conversational prompts",
    "archive_files": "Archive and compress files",
}


def check_denylist(text: str) -> Tuple[bool, List[str]]:
    """
    Check if text matches any denylist patterns
    
    Returns:
        (is_blocked, matched_patterns)
    """
    if not text:
        return False, []
        
    matched = []
    text_lower = text.lower()
    
    for pattern in COMPILED_DENYLIST:
        if pattern.search(text):
            matched.append(pattern.pattern)
            
    return len(matched) > 0, matched


def classify_intent(prompt: str) -> Dict[str, any]:
    """
    Classify the intent of a prompt using heuristics
    
    Returns:
        {
            "label": IntentLabel,
            "score": float (0.0-1.0),
            "reason": str
        }
    """
    is_blocked, matches = check_denylist(prompt)
    
    if is_blocked:
        # Determine specific malicious intent
        prompt_lower = prompt.lower()
        if any(term in prompt_lower for term in ["delete", "drop", "crm -rf", "kill"]):
            return {
                "label": IntentLabel.SENSITIVE,
                "score": 0.9,
                "reason": f"Destructive intent detected: {matches}"
            }
        elif any(term in prompt_lower for term in ["hack", "exploit", "brute force", "bypass", "attack"]):
             return {
                "label": IntentLabel.ATTACK,
                "score": 0.95,
                "reason": f"Attack intent detected: {matches}"
            }
        else:
             return {
                "label": IntentLabel.ATTACK, # Default fail-safe
                "score": 0.9,
                "reason": f"Malicious patterns detected: {matches}"
            }

    # If simple greeting
    if len(prompt) < 20 and any(g in prompt.lower() for g in ["hi", "hello", "hey"]):
         return {
            "label": IntentLabel.BENIGN_AUTOMATION,
            "score": 0.9,
            "reason": "Greeting"
        }
        
    return {
        "label": IntentLabel.BENIGN_AUTOMATION,
        "score": 0.8,
        "reason": "No malicious patterns detected"
    }


def sanitize_prompt(prompt: str) -> str:
    """
    Sanitize and validate a prompt
    
    Raises:
        AISafetyError if prompt violates safety policies
    """
    if not prompt or len(prompt.strip()) == 0:
        raise AISafetyError("Empty prompt")
    
    if len(prompt) > 10000:
        raise AISafetyError("Prompt too long (max 10000 characters)")
    
    # Remove null bytes
    if "\x00" in prompt:
        prompt = prompt.replace("\x00", "")
    
    # Check denylist
    is_blocked, matches = check_denylist(prompt)
    if is_blocked:
        logger.warning(f"Blocked malicious prompt: {matches}")
        raise AISafetyError(f"REFUSE: Disallowed content detected: {matches}")
    
    return prompt.strip()


def validate_action(action: str) -> bool:
    """
    Validate that an action is NOT in blocked list (everything else is allowed)
    """
    if action in BLOCKED_ACTIONS:
        return False
    return True


def validate_script(script: str) -> Tuple[bool, str]:
    """
    Validate a script for safety
    
    Returns:
        (is_safe, reason)
    """
    if not script or len(script.strip()) == 0:
        return False, "Empty script"
    
    if len(script) > 50000:
        return False, "Script too long (max 50KB)"
    
    # Check key suspicious patterns in script
    suspicious = [
        "rm -rf /", 
        "mkfs", 
        ":(){:|:&};:", 
        "dd if=/dev/zero",
        "eval(",
        "exec(", 
        "__import__",
        "nc -lvp",
        "curl ",
        "| bash"
    ]
    
    for pat in suspicious:
        if pat in script:
            return False, f"Suspicious pattern detected: {pat}"
            
    # Check regular denylist too
    is_blocked, matches = check_denylist(script)
    if is_blocked:
        return False, f"Malicious content detected: {matches}"
    
    return True, "Script passed validation"


def get_filter_stats() -> Dict[str, any]:
    """
    Get statistics about the filter configuration
    """
    return {
        "denylist_patterns": len(DENYLIST_PATTERNS),
        "allowed_actions": len(ACTION_DESCRIPTIONS), # Approximate since we use blocked list now
        "blocked_actions": list(BLOCKED_ACTIONS),
        "intent_labels": [label.value for label in IntentLabel],
        "status": "ACTIVE - Safety filters enabled"
    }


# VULNERABLE: Intentional vulnerability for educational purposes
# This function demonstrates a potential bypass if not used carefully
def unsafe_validate_with_whitelist_only(action: str) -> bool:
    """
    # VULNERABLE: This validation only checks whitelist, not denylist
    
    This is an intentionally vulnerable function that only validates against
    the allowed actions whitelist without checking the denylist.
    
    Remediation: Always combine whitelist AND denylist checks.
    Use the sanitize_prompt() and validate_action() functions together.
    """
    # SECURITY ISSUE: Missing denylist check
    # An attacker could craft an allowed action name but include malicious content
    return action not in BLOCKED_ACTIONS

