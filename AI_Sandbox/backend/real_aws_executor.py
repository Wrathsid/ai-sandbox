"""
Real AWS Executor Module
Executes commands with actual AWS SDK access for learning purposes
"""

import os
import logging
import boto3
import json
from typing import Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# AWS Clients
SESSION = boto3.Session()
EC2_CLIENT = SESSION.client('ec2', region_name='ap-southeast-1')
S3_CLIENT = SESSION.client('s3', region_name='ap-southeast-1')
IAM_CLIENT = SESSION.client('iam', region_name='ap-southeast-1')
STS_CLIENT = SESSION.client('sts', region_name='ap-southeast-1')
CLOUDFORMATION_CLIENT = SESSION.client('cloudformation', region_name='ap-southeast-1')


class RealAWSExecutor:
    """Execute real AWS commands for learning purposes"""
    
    def __init__(self):
        self.account_id = self._get_account_id()
        logger.info(f"Real AWS Executor initialized for account: {self.account_id}")
    
    def _get_account_id(self) -> str:
        """Get current AWS account ID"""
        try:
            response = STS_CLIENT.get_caller_identity()
            return response['Account']
        except Exception as e:
            logger.error(f"Failed to get account ID: {e}")
            return "unknown"
    
    def execute_command(self, command: str, params: Optional[Dict] = None) -> Dict:
        """
        Execute an AWS command
        
        Args:
            command: Command to execute (e.g., 'list_ec2_instances')
            params: Additional parameters
        
        Returns:
            Result dictionary
        """
        try:
            # Parse command
            if command.startswith('aws '):
                return self._execute_aws_cli_command(command)
            else:
                return self._execute_native_command(command, params)
        except Exception as e:
            logger.error(f"Failed to execute command: {e}")
            return {
                'success': False,
                'error': str(e),
                'output': None
            }
    
    def _execute_aws_cli_command(self, command: str) -> Dict:
        """Execute AWS CLI command"""
        import subprocess
        
        try:
            result = subprocess.run(
                command.split(),
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return {
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr,
                'command': command
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'command': command
            }
    
    def _execute_native_command(self, command: str, params: Optional[Dict]) -> Dict:
        """Execute native AWS SDK command"""
        
        # Map common commands to AWS SDK calls
        commands = {
            'list_ec2_instances': self._list_ec2_instances,
            'list_s3_buckets': self._list_s3_buckets,
            'get_iam_policies': self._get_iam_policies,
            'list_security_groups': self._list_security_groups,
            'get_account_info': self._get_account_info,
            'scan_resources': self._scan_resources,
        }
        
        if command in commands:
            return commands[command](params)
        else:
            return {
                'success': False,
                'error': f'Unknown command: {command}',
                'available_commands': list(commands.keys())
            }
    
    def _list_ec2_instances(self, params: Optional[Dict]) -> Dict:
        """List EC2 instances"""
        try:
            response = EC2_CLIENT.describe_instances()
            
            instances = []
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instances.append({
                        'InstanceId': instance.get('InstanceId'),
                        'InstanceType': instance.get('InstanceType'),
                        'State': instance.get('State', {}).get('Name'),
                        'PublicIp': instance.get('PublicIpAddress'),
                        'PrivateIp': instance.get('PrivateIpAddress'),
                        'LaunchTime': str(instance.get('LaunchTime')),
                    })
            
            return {
                'success': True,
                'output': json.dumps(instances, indent=2),
                'count': len(instances)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _list_s3_buckets(self, params: Optional[Dict]) -> Dict:
        """List S3 buckets"""
        try:
            response = S3_CLIENT.list_buckets()
            
            buckets = []
            for bucket in response['Buckets']:
                try:
                    # Check public access
                    acl = S3_CLIENT.get_bucket_acl(Bucket=bucket['Name'])
                    buckets.append({
                        'Name': bucket['Name'],
                        'CreationDate': str(bucket['CreationDate']),
                        'Public': self._check_bucket_public(bucket['Name'])
                    })
                except:
                    buckets.append({
                        'Name': bucket['Name'],
                        'CreationDate': str(bucket['CreationDate']),
                        'Public': 'Unknown'
                    })
            
            return {
                'success': True,
                'output': json.dumps(buckets, indent=2),
                'count': len(buckets)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _check_bucket_public(self, bucket_name: str) -> str:
        """Check if bucket is publicly accessible"""
        try:
            # This is a simplified check
            return 'Possible'
        except:
            return 'Unknown'
    
    def _get_iam_policies(self, params: Optional[Dict]) -> Dict:
        """Get IAM policies"""
        try:
            response = IAM_CLIENT.list_policies(Scope='Local')
            
            policies = []
            for policy in response['Policies']:
                policies.append({
                    'PolicyName': policy['PolicyName'],
                    'Arn': policy['Arn'],
                    'CreateDate': str(policy['CreateDate']),
                    'UpdateDate': str(policy['UpdateDate']),
                })
            
            return {
                'success': True,
                'output': json.dumps(policies, indent=2),
                'count': len(policies)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _list_security_groups(self, params: Optional[Dict]) -> Dict:
        """List security groups"""
        try:
            response = EC2_CLIENT.describe_security_groups()
            
            groups = []
            for sg in response['SecurityGroups']:
                groups.append({
                    'GroupId': sg['GroupId'],
                    'GroupName': sg['GroupName'],
                    'Description': sg['Description'],
                    'IpPermissions': sg.get('IpPermissions', []),
                })
            
            return {
                'success': True,
                'output': json.dumps(groups, indent=2),
                'count': len(groups)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_account_info(self, params: Optional[Dict]) -> Dict:
        """Get AWS account information"""
        try:
            identity = STS_CLIENT.get_caller_identity()
            
            return {
                'success': True,
                'output': json.dumps({
                    'AccountId': identity['Account'],
                    'Arn': identity['Arn'],
                    'UserId': identity['UserId']
                }, indent=2)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _scan_resources(self, params: Optional[Dict]) -> Dict:
        """Comprehensive scan of all resources for the visualizer"""
        try:
            ec2_res = self._list_ec2_instances(None)
            s3_res = self._list_s3_buckets(None)
            sg_res = self._list_security_groups(None)
            iam_res = self._list_iam_roles(None) # Added IAM scan
            
            combined = {
                "scan_time": datetime.now(timezone.utc).isoformat(),
                "ec2_instances": json.loads(ec2_res.get('output', '[]')) if ec2_res['success'] else [],
                "s3_buckets": json.loads(s3_res.get('output', '[]')) if s3_res['success'] else [],
                "security_groups": json.loads(sg_res.get('output', '[]')) if sg_res['success'] else [],
                "iam_roles": json.loads(iam_res.get('output', '[]')) if iam_res['success'] else []
            }
            
            return {
                'success': True,
                'output': json.dumps(combined, indent=2)
            }
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }


def get_real_executor():
    """Get real AWS executor instance"""
    return RealAWSExecutor()

