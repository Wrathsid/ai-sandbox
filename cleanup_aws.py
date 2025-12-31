import boto3
import time

ec2 = boto3.client('ec2', region_name='ap-southeast-1')
ecr = boto3.client('ecr', region_name='ap-southeast-1')

print("🧹 Starting AWS resource cleanup...")

# 1. Delete ECR repositories
print("\n1️⃣ Deleting ECR repositories...")
for repo in ['vulnerablecodesandbox-backend', 'vulnerablecodesandbox-frontend']:
    try:
        ecr.delete_repository(repositoryName=repo, force=True)
        print(f"   ✅ Deleted ECR: {repo}")
    except ecr.exceptions.RepositoryNotFoundException:
        print(f"   ⚠️  ECR {repo} not found (already deleted)")
    except Exception as e:
        print(f"   ❌ Error deleting {repo}: {e}")

# 2. Get all VPCs and IGWs
print("\n2️⃣ Finding orphaned networking resources...")
vpcs_response = ec2.describe_vpcs()
igws_response = ec2.describe_internet_gateways()

# Find VPCs created by CloudFormation
cfn_vpcs = set()
for vpc in vpcs_response['Vpcs']:
    tags = {tag['Key']: tag['Value'] for tag in vpc.get('Tags', [])}
    if 'aws:cloudformation:stack-name' in tags:
        cfn_vpcs.add(vpc['VpcId'])
        print(f"   📋 CloudFormation VPC: {vpc['VpcId']} ({tags.get('Name', 'unnamed')})")

# Delete orphaned IGWs and VPCs
print("\n3️⃣ Cleaning up orphaned resources...")
for igw in igws_response['InternetGateways']:
    igw_id = igw['InternetGatewayId']
    attachments = igw.get('Attachments', [])
    
    if attachments:
        vpc_id = attachments[0]['VpcId']
        
        # If VPC is not from CloudFormation, delete it
        if vpc_id not in cfn_vpcs:
            print(f"   🗑️  Detaching IGW {igw_id} from VPC {vpc_id}...")
            try:
                ec2.detach_internet_gateway(InternetGatewayId=igw_id, VpcId=vpc_id)
                time.sleep(2)
                
                ec2.delete_internet_gateway(InternetGatewayId=igw_id)
                print(f"   ✅ Deleted IGW: {igw_id}")
                
                # Try to delete the VPC
                try:
                    ec2.delete_vpc(VpcId=vpc_id)
                    print(f"   ✅ Deleted VPC: {vpc_id}")
                except Exception as e:
                    print(f"   ⚠️  Could not delete VPC {vpc_id}: {e}")
                    
            except Exception as e:
                print(f"   ❌ Error cleaning up {igw_id}: {e}")

print("\n✨ Cleanup complete! You can now deploy your CloudFormation stack.")
