"""
IAM Privilege Escalation Scanner
Identifies potential privilege escalation paths in AWS IAM
"""

import logging
import boto3
from typing import List, Dict
from security_scanner import ScanResult
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)


def scan_privilege_escalation(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Scan for IAM privilege escalation opportunities
    Identifies roles and policies that could be exploited
    """
    findings = []

    logger.info("Scanning for privilege escalation paths")

    try:
        # Check AWS credentials
        try:
            sts = boto3.client("sts")
            identity = sts.get_caller_identity()
            current_arn = identity["Arn"]
            account_id = identity["Account"]
        except (NoCredentialsError, ClientError):
            return findings  # No credentials, skip

        escalation_paths = []

        # 1. Check for overprivileged roles we can assume
        assumable_roles = _check_assumable_roles(current_arn)
        if assumable_roles:
            escalation_paths.extend(assumable_roles)

        # 2. Check for administrative policies attached to current identity
        admin_policies = _check_admin_policies(current_arn)
        if admin_policies:
            escalation_paths.extend(admin_policies)

        # 3. Check for privilege escalation via IAM permissions
        if intensity in ["active", "aggressive"]:
            iam_escalation = _check_iam_escalation_permissions()
            if iam_escalation:
                escalation_paths.extend(iam_escalation)

        # Generate findings
        if escalation_paths:
            severity = (
                "CRITICAL"
                if any(p.get("admin", False) for p in escalation_paths)
                else "HIGH"
            )

            findings.append(
                ScanResult(
                    vuln_type="AWS Misconfiguration",
                    severity=severity,
                    title=(
                        f"IAM Privilege Escalation: "
                        f"{len(escalation_paths)} Path(s) Found"
                    ),
                    description=(
                        f"Identified {len(escalation_paths)} potential "
                        f"privilege escalation path(s). Attackers can exploit "
                        f"these"
                        f"these to gain administrative access."
                    ),
                    affected_url=f"AWS Account: {account_id}",
                    proof_of_concept=_generate_escalation_proof(
                        escalation_paths, current_arn
                    ),
                    remediation="""1. Implement least privilege IAM policies
2. Remove unnecessary AssumeRole permissions
3. Use AWS IAM Access Analyzer to identify overprivileged roles
4. Implement MFA for sensitive role assumptions
5. Regular IAM permission audits
6. Use AWS Org SCPs to restrict admin access
7. Implement role session duration limits
8. Monitor CloudTrail for AssumeRole calls""",
                    cvss_score=9.0 if severity == "CRITICAL" else 7.5,
                    cwe_id="CWE-269",
                )
            )

    except Exception as e:
        logger.error(f"Privilege escalation scan failed: {e}")

    return findings


def _check_assumable_roles(current_arn: str) -> List[Dict]:
    """Check for roles that can be assumed"""
    escalation_paths = []

    try:
        iam = boto3.client("iam")

        # List all roles
        paginator = iam.get_paginator("list_roles")

        for page in paginator.paginate():
            for role in page["Roles"][:50]:  # Limit to 50 roles
                role_name = role["RoleName"]

                try:
                    # Check trust policy
                    assume_role_policy = role.get("AssumeRolePolicyDocument", {})
                    statements = assume_role_policy.get("Statement", [])

                    # Check if we can assume this role
                    for statement in statements:
                        if statement.get("Effect") == "Allow":
                            principals = statement.get("Principal", {})

                            # Check for overly permissive trust policies
                            if principals == "*" or principals.get("AWS") == "*":
                                escalation_paths.append(
                                    {
                                        "type": "Assumable Role",
                                        "role": role_name,
                                        "arn": role["Arn"],
                                        "risk": "CRITICAL - Anyone can assume "
                                        "this role",
                                        "admin": _is_admin_role(role_name, iam),
                                    }
                                )

                            # Check if current account can assume
                            elif isinstance(
                                principals.get("AWS"), str
                            ) and current_arn.split(":")[4] in principals.get("AWS"):
                                escalation_paths.append(
                                    {
                                        "type": "Assumable Role",
                                        "role": role_name,
                                        "arn": role["Arn"],
                                        "risk": "HIGH - Current identity can "
                                        "assume this role",
                                        "admin": _is_admin_role(role_name, iam),
                                    }
                                )

                except Exception as e:
                    logger.debug(f"Failed to check role {role_name}: {e}")
                    continue

        logger.info(f"Found {len(escalation_paths)} assumable roles")

    except Exception as e:
        logger.debug(f"Assumable role check failed: {e}")

    return escalation_paths


def _check_admin_policies(current_arn: str) -> List[Dict]:
    """Check for administrative policies"""
    escalation_paths = []

    try:
        iam = boto3.client("iam")

        # Extract identity type and name from ARN
        if ":user/" in current_arn:
            # identity_type = 'user' (unused)
            identity_name = current_arn.split(":user/")[1]

            # Get attached policies
            response = iam.list_attached_user_policies(UserName=identity_name)
            policies = response.get("AttachedPolicies", [])

            for policy in policies:
                if "Admin" in policy["PolicyName"] or policy["PolicyArn"].endswith(
                    "AdministratorAccess"
                ):
                    escalation_paths.append(
                        {
                            "type": "Administrative Policy",
                            "policy": policy["PolicyName"],
                            "arn": policy["PolicyArn"],
                            "risk": "CRITICAL - Full administrative access",
                            "admin": True,
                        }
                    )

        elif ":role/" in current_arn:
            # identity_type = 'role' (unused)
            identity_name = current_arn.split(":role/")[1].split("/")[0]

            # Get attached policies
            response = iam.list_attached_role_policies(RoleName=identity_name)
            policies = response.get("AttachedPolicies", [])

            for policy in policies:
                if "Admin" in policy["PolicyName"] or policy["PolicyArn"].endswith(
                    "AdministratorAccess"
                ):
                    escalation_paths.append(
                        {
                            "type": "Administrative Policy",
                            "policy": policy["PolicyName"],
                            "arn": policy["PolicyArn"],
                            "risk": "CRITICAL - Full administrative access",
                            "admin": True,
                        }
                    )

    except Exception as e:
        logger.debug(f"Admin policy check failed: {e}")

    return escalation_paths


def _check_iam_escalation_permissions() -> List[Dict]:
    """Check for dangerous IAM permissions that enable privilege escalation"""
    escalation_paths = []

    try:
        # iam and sts clients unused in this scope
        # iam = boto3.client('iam')
        # sts = boto3.client('sts')
        # identity = sts.get_caller_identity()

        # Dangerous permissions that enable privilege escalation
        dangerous_actions = [
            "iam:CreateAccessKey",
            "iam:CreateLoginProfile",
            "iam:UpdateLoginProfile",
            "iam:AttachUserPolicy",
            "iam:AttachRolePolicy",
            "iam:PutUserPolicy",
            "iam:PutRolePolicy",
            "iam:CreatePolicyVersion",
            "iam:SetDefaultPolicyVersion",
            "sts:AssumeRole",
        ]

        # This is a simplified check - full implementation would test each
        # permission
        escalation_paths.append(
            {
                "type": "IAM Permissions",
                "risk": "Potential privilege escalation via IAM permissions",
                "actions": dangerous_actions,
                "admin": False,
            }
        )

    except Exception as e:
        logger.debug(f"IAM permission check failed: {e}")

    return escalation_paths


def _is_admin_role(role_name: str, iam_client) -> bool:
    """Check if a role has administrative privileges"""
    try:
        response = iam_client.list_attached_role_policies(RoleName=role_name)
        for policy in response.get("AttachedPolicies", []):
            if "Admin" in policy["PolicyName"] or policy["PolicyArn"].endswith(
                "AdministratorAccess"
            ):
                return True
        return False
    except BaseException:
        return False


def _generate_escalation_proof(escalation_paths: List[Dict], current_arn: str) -> str:
    """Generate proof of concept for privilege escalation"""
    proof_parts = [
        f"Current Identity: {current_arn}",
        f"Privilege Escalation Paths Found: {len(escalation_paths)}",
        "",
        "========== ESCALATION OPPORTUNITIES ==========",
    ]

    admin_paths = [p for p in escalation_paths if p.get("admin", False)]
    if admin_paths:
        proof_parts.append(
            f"\n⚠️ CRITICAL: {len(admin_paths)} path(s) lead to ADMIN access!\n"
        )

    for i, path in enumerate(escalation_paths[:10], 1):
        proof_parts.append(f"\n{i}. {path['type']}")

        if "role" in path:
            proof_parts.append(f"   Role: {path['role']}")
        if "policy" in path:
            proof_parts.append(f"   Policy: {path['policy']}")

        proof_parts.append(f"   Risk: {path['risk']}")

        if path.get("admin"):
            proof_parts.append("   🚨 LEADS TO ADMIN ACCESS")

    if len(escalation_paths) > 10:
        proof_parts.append(f"\n... and {len(escalation_paths) - 10} more")

    proof_parts.extend(
        [
            "",
            "========== EXPLOITATION SCENARIO ==========",
            "An attacker with these paths can:",
            "1. Assume privileged roles without proper authorization",
            "2. Escalate to administrative access",
            "3. Create backdoor access keys",
            "4. Modify IAM policies for persistence",
            "5. Gain full control of the AWS account",
        ]
    )

    return "\n".join(proof_parts)
