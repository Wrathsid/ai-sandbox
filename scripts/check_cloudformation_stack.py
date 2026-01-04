import boto3

cfn = boto3.client('cloudformation', region_name='ap-southeast-1')

try:
    response = cfn.describe_stacks(StackName='ai-sandbox')
    stack = response['Stacks'][0]
    
    status = stack['StackStatus']
    print(f"Stack Status: {status}")
    
    if status == 'CREATE_COMPLETE':
        print("\n✅ Stack deployment SUCCESSFUL!")
        print("\nNext steps:")
        print("1. Get stack outputs (RDS endpoint, EKS cluster)")
        print("2. Configure backend to use RDS")
        print("3. Deploy application to EKS")
    elif 'PROGRESS' in status:
        print(f"\n⏳ Stack is still deploying... ({status})")
        print("Wait a few more minutes and check again.")
    elif 'FAILED' in status or 'ROLLBACK' in status:
        print(f"\n❌ Stack deployment failed: {status}")
        print("Check the CloudFormation Events tab for errors.")
    
except cfn.exceptions.ClientError as e:
    if 'does not exist' in str(e):
        print("❌ Stack 'ai-sandbox' does not exist.")
        print("You need to deploy it via CloudFormation Console or CLI.")
    else:
        print(f"❌ Error: {e}")
