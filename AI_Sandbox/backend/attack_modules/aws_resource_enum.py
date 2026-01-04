"""
AWS Resource Enumeration Module
Automatically discovers all accessible AWS resources
"""

import logging
import boto3
from typing import List, Dict
from security_scanner import ScanResult
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)


def enumerate_aws_resources(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Enumerate all accessible AWS resources in the account
    Shows what an attacker can discover with compromised credentials
    """
    findings = []

    logger.info("Enumerating AWS resources")

    try:
        # Check if we have AWS credentials
        try:
            sts = boto3.client("sts")
            identity = sts.get_caller_identity()
            account_id = identity["Account"]
            arn = identity["Arn"]

            logger.info(f"Running as: {arn}")
        except (NoCredentialsError, ClientError):
            # No credentials or can't get identity - report this
            findings.append(
                ScanResult(
                    vuln_type="AWS Misconfiguration",
                    severity="INFO",
                    title="[SCANNER NOTE] AWS Credentials Not Available for Resource Enumeration",
                    description=(
                        "AWS resource enumeration requires valid AWS "
                        "credentials. No enumeration performed."
                    ),
                    affected_url=target_url,
                    proof_of_concept="No AWS credentials found",
                    remediation=(
                        "This is informational. If testing AWS "
                        "security, ensure credentials are "
                        "available."
                    ),
                    cvss_score=0.0,
                    cwe_id="CWE-200",
                )
            )
            return findings

        # Enumerate resources
        discovered_resources = {}

        # 1. EC2 Instances
        if intensity in ["active", "aggressive"]:
            ec2_resources = _enumerate_ec2()
            if ec2_resources:
                discovered_resources["EC2"] = ec2_resources

        # 2. S3 Buckets
        s3_resources = _enumerate_s3()
        if s3_resources:
            discovered_resources["S3"] = s3_resources

        # 3. RDS Databases
        if intensity in ["active", "aggressive"]:
            rds_resources = _enumerate_rds()
            if rds_resources:
                discovered_resources["RDS"] = rds_resources

        # 4. Lambda Functions
        if intensity == "aggressive":
            lambda_resources = _enumerate_lambda()
            if lambda_resources:
                discovered_resources["Lambda"] = lambda_resources

        # 5. IAM Roles
        iam_resources = _enumerate_iam()
        if iam_resources:
            discovered_resources["IAM"] = iam_resources

        # Generate findings for discovered resources
        if discovered_resources:
            total_resources = sum(
                len(resources) for resources in discovered_resources.values()
            )

            findings.append(
                ScanResult(
                    vuln_type="Data Exposure",
                    severity="HIGH",
                    title=(
                        f"AWS Resource Enumeration: {total_resources} "
                        f"Resources Discovered"
                    ),
                    description=(
                        f"Successfully enumerated {total_resources} AWS "
                        f"resources across {len(discovered_resources)} "
                        f"services. This demonstrates the potential for "
                        f"attackers to map your entire infrastructure."
                    ),
                    affected_url=f"AWS Account: {account_id}",
                    proof_of_concept=_generate_resource_inventory(
                        discovered_resources, account_id
                    ),
                    remediation=(
                        "1. Implement least privilege access for all IAM "
                        "users/roles\n"
                        "2. Use AWS Organizations to restrict enumeration\n"
                        "3. Enable CloudTrail for auditing\n"
                        "4. Implement resource tagging\n"
                        "5. Regular security audits\n"
                        "6. Use AWS Config\n"
                        "7. Implement network segmentation"
                    ),
                    cvss_score=7.5,
                    cwe_id="CWE-200",
                )
            )

    except Exception as e:
        logger.error(f"AWS resource enumeration failed: {e}")

    return findings


def _enumerate_ec2() -> List[Dict]:
    """Enumerate EC2 instances"""
    try:
        ec2 = boto3.client("ec2")
        response = ec2.describe_instances()

        instances = []
        for reservation in response.get("Reservations", []):
            for instance in reservation.get("Instances", []):
                instances.append(
                    {
                        "id": instance.get("InstanceId"),
                        "type": instance.get("InstanceType"),
                        "state": instance.get("State", {}).get("Name"),
                        "public_ip": instance.get("PublicIpAddress"),
                        "private_ip": instance.get("PrivateIpAddress"),
                        "vpc_id": instance.get("VpcId"),
                    }
                )

        logger.info(f"Found {len(instances)} EC2 instances")
        return instances

    except Exception as e:
        logger.debug(f"EC2 enumeration failed: {e}")
        return []


def _enumerate_s3() -> List[Dict]:
    """Enumerate S3 buckets"""
    try:
        s3 = boto3.client("s3")
        response = s3.list_buckets()

        buckets = []
        for bucket in response.get("Buckets", []):
            bucket_name = bucket["Name"]

            # Get bucket details
            try:
                location = s3.get_bucket_location(Bucket=bucket_name)
                region = location.get("LocationConstraint", "us-east-1")

                buckets.append(
                    {
                        "name": bucket_name,
                        "region": region,
                        "created": bucket.get("CreationDate"),
                    }
                )
            except BaseException:
                buckets.append(
                    {
                        "name": bucket_name,
                        "region": "unknown",
                        "created": bucket.get("CreationDate"),
                    }
                )

        logger.info(f"Found {len(buckets)} S3 buckets")
        return buckets

    except Exception as e:
        logger.debug(f"S3 enumeration failed: {e}")
        return []


def _enumerate_rds() -> List[Dict]:
    """Enumerate RDS databases"""
    try:
        rds = boto3.client("rds")
        response = rds.describe_db_instances()

        databases = []
        for db in response.get("DBInstances", []):
            databases.append(
                {
                    "id": db.get("DBInstanceIdentifier"),
                    "engine": db.get("Engine"),
                    "status": db.get("DBInstanceStatus"),
                    "endpoint": db.get("Endpoint", {}).get("Address"),
                    "port": db.get("Endpoint", {}).get("Port"),
                    "public": db.get("PubliclyAccessible", False),
                }
            )

        logger.info(f"Found {len(databases)} RDS databases")
        return databases

    except Exception as e:
        logger.debug(f"RDS enumeration failed: {e}")
        return []


def _enumerate_lambda() -> List[Dict]:
    """Enumerate Lambda functions"""
    try:
        lambda_client = boto3.client("lambda")
        response = lambda_client.list_functions()

        functions = []
        for func in response.get("Functions", []):
            functions.append(
                {
                    "name": func.get("FunctionName"),
                    "runtime": func.get("Runtime"),
                    "role": func.get("Role"),
                    "last_modified": func.get("LastModified"),
                }
            )

        logger.info(f"Found {len(functions)} Lambda functions")
        return functions

    except Exception as e:
        logger.debug(f"Lambda enumeration failed: {e}")
        return []


def _enumerate_iam() -> List[Dict]:
    """Enumerate IAM roles"""
    try:
        iam = boto3.client("iam")
        response = iam.list_roles()

        roles = []
        for role in response.get("Roles", [])[:20]:  # Limit to first 20
            roles.append(
                {
                    "name": role.get("RoleName"),
                    "arn": role.get("Arn"),
                    "created": role.get("CreateDate"),
                }
            )

        logger.info(f"Found {len(roles)} IAM roles")
        return roles

    except Exception as e:
        logger.debug(f"IAM enumeration failed: {e}")
        return []


def _generate_resource_inventory(resources: Dict, account_id: str) -> str:
    """Generate resource inventory proof of concept"""
    proof_parts = [
        f"AWS Account: {account_id}",
        f"Total Resource Types: {len(resources)}",
        "",
        "========== DISCOVERED RESOURCES ==========",
    ]

    for service, items in resources.items():
        proof_parts.append(f"\n=== {service} ({len(items)} resources) ===")

        for item in items[:5]:  # Show first 5 of each type
            if service == "EC2":
                proof_parts.append(
                    f"  • Instance: {item['id']} ({item['type']}) - " f"{item['state']}"
                )
                if item.get("public_ip"):
                    proof_parts.append(f"    Public IP: {item['public_ip']}")

            elif service == "S3":
                proof_parts.append(
                    f"  • Bucket: {item['name']} " f"(Region: {item['region']})"
                )

            elif service == "RDS":
                proof_parts.append(f"  • Database: {item['id']} ({item['engine']})")
                if item.get("public"):
                    proof_parts.append("    ⚠️ Publicly accessible!")

            elif service == "Lambda":
                proof_parts.append(f"  • Function: {item['name']} ({item['runtime']})")

            elif service == "IAM":
                proof_parts.append(f"  • Role: {item['name']}")

        if len(items) > 5:
            proof_parts.append(f"  ... and {len(items) - 5} more")

    proof_parts.extend(
        [
            "",
            "========== ATTACKER IMPACT ==========",
            "With this information, an attacker can:",
            "1. Map your entire cloud infrastructure",
            "2. Identify attack targets (public IPs, databases)",
            "3. Plan privilege escalation (via IAM roles)",
            "4. Discover data storage locations (S3, RDS)",
            "5. Locate serverless functions for code analysis",
        ]
    )

    return "\n".join(proof_parts)
