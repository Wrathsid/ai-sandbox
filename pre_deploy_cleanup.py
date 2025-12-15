#!/usr/bin/env python3
"""
Pre-deployment cleanup script for CloudFormation stack.
Run this BEFORE deploying the stack to avoid resource conflicts.
"""
import boto3
import sys

region = 'ap-southeast-1'
account_id = '674171865029'

s3 = boto3.client('s3', region_name=region)
ecr = boto3.client('ecr', region_name=region)
elbv2 = boto3.client('elbv2', region_name=region)

buckets_to_delete = [
    f'dev-ai-sandbox-frontend-{account_id}-{region}',
    f'dev-ai-sandbox-artifacts-{account_id}-{region}'
]

ecr_repos = [
    'vulnerablecodesandbox-backend',
    'vulnerablecodesandbox-frontend'
]

alb_name = 'dev-ai-sandbox-alb'

print("🧹 Pre-Deployment Cleanup\n" + "="*60)

# Delete S3 buckets
print("\n1️⃣ Deleting S3 buckets...")
for bucket_name in buckets_to_delete:
    try:
        # Delete all objects
        paginator = s3.get_paginator('list_object_versions')
        for page in paginator.paginate(Bucket=bucket_name):
            objects = []
            if 'Versions' in page:
                objects.extend([{'Key': v['Key'], 'VersionId': v['VersionId']} for v in page['Versions']])
            if 'DeleteMarkers' in page:
                objects.extend([{'Key': d['Key'], 'VersionId': d['VersionId']} for d in page['DeleteMarkers']])
            
            if objects:
                s3.delete_objects(Bucket=bucket_name, Delete={'Objects': objects})
        
        # Delete bucket
        s3.delete_bucket(Bucket=bucket_name)
        print(f"   ✅ Deleted: {bucket_name}")
    except s3.exceptions.NoSuchBucket:
        print(f"   ⚠️  Not found: {bucket_name}")
    except Exception as e:
        print(f"   ❌ Error with {bucket_name}: {e}")

# Delete ECR repositories
print("\n2️⃣ Deleting ECR repositories...")
for repo_name in ecr_repos:
    try:
        ecr.delete_repository(repositoryName=repo_name, force=True)
        print(f"   ✅ Deleted: {repo_name}")
    except ecr.exceptions.RepositoryNotFoundException:
        print(f"   ⚠️  Not found: {repo_name}")
    except Exception as e:
        print(f"   ❌ Error with {repo_name}: {e}")

# Delete ALB
print("\n3️⃣ Checking for ALB...")
try:
    response = elbv2.describe_load_balancers(Names=[alb_name])
    if response['LoadBalancers']:
        alb_arn = response['LoadBalancers'][0]['LoadBalancerArn']
        elbv2.delete_load_balancer(LoadBalancerArn=alb_arn)
        print(f"   ✅ Deleted: {alb_name}")
except elbv2.exceptions.LoadBalancerNotFoundException:
    print(f"   ⚠️  Not found: {alb_name}")
except Exception as e:
    print(f"   ❌ Error with ALB: {e}")

print("\n" + "="*60)
print("✨ Cleanup complete! Ready for deployment.\n")
