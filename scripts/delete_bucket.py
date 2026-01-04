import boto3

s3 = boto3.resource('s3', region_name='ap-southeast-1')
bucket = s3.Bucket('dev-ai-sandbox-artifacts-674171865029-ap-southeast-1')

print("Deleting all object versions...")
bucket.object_versions.all().delete()

print("Deleting bucket...")
bucket.delete()

print("✅ Bucket deleted successfully!")
