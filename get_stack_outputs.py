import boto3
import json

cfn = boto3.client('cloudformation', region_name='ap-southeast-1')

print("📦 Fetching CloudFormation stack details...\n")

try:
    response = cfn.describe_stacks(StackName='ai-sandbox')
    stack = response['Stacks'][0]
    
    print(f"Stack Name: {stack['StackName']}")
    print(f"Stack Status: {stack['StackStatus']}")
    print(f"Creation Time: {stack['CreationTime']}")
    
    if 'Outputs' in stack and stack['Outputs']:
        print("\n" + "=" * 60)
        print("Stack Outputs:")
        print("=" * 60)
        
        output_dict = {}
        for output in stack['Outputs']:
            key = output['OutputKey']
            value = output['OutputValue']
            output_dict[key] = value
            print(f"{key}: {value}")
        
        # Save to file
        with open('stack_outputs.json', 'w') as f:
            json.dump(output_dict, f, indent=2)
        
        print("\n✅ Outputs saved to stack_outputs.json")
        
        # Print RDS endpoint specifically
        if 'RDSEndpoint' in output_dict:
            print(f"\n🔧 RDS Endpoint: {output_dict['RDSEndpoint']}")
        if 'EKSClusterName' in output_dict:
            print(f"📦 EKS Cluster: {output_dict['EKSClusterName']}")
    else:
        print("\n⚠️  No outputs found. Stack might still be creating resources.")
        print(f"Stack Status: {stack['StackStatus']}")
        
except Exception as e:
    print(f"❌ Error: {e}")
