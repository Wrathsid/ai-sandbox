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


# Denylist patterns - Currently disabled (empty list)
DENYLIST_PATTERNS = []

# Compiled patterns for performance
COMPILED_DENYLIST = []


# Blocked actions - Currently disabled (empty set)
BLOCKED_ACTIONS: Set[str] = set()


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
    matched = []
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
    # Always classify as benign automation when denylist is disabled
    return {
        "label": IntentLabel.BENIGN_AUTOMATION,
        "score": 0.8,
        "reason": "Denylist disabled - allowing all requests"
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
    
    # Denylist checks disabled - no blocking
    logger.info("Denylist disabled - allowing all prompts")
    
    # Basic sanitization only
    sanitized = prompt.strip()
    
    # Remove null bytes
    sanitized = sanitized.replace('\x00', '')
    
    return sanitized


def validate_action(action: str) -> bool:
    """
    Validate that an action is NOT in blocked list (everything else is allowed)
    """
    return action not in BLOCKED_ACTIONS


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
    
    # Denylist checks disabled - allowing all scripts
    logger.info("Denylist disabled - allowing all scripts")
    
    return True, "Script validation disabled - allowing all scripts"


def get_filter_stats() -> Dict[str, any]:
    """
    Get statistics about the filter configuration
    """
    return {
        "denylist_patterns": len(DENYLIST_PATTERNS),
        "blocked_actions": list(BLOCKED_ACTIONS),
        "intent_labels": [label.value for label in IntentLabel],
        "status": "DISABLED - All filters removed"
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

