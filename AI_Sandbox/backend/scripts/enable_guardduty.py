import boto3
import sys

def enable_guardduty():
    try:
        # Create GuardDuty client
        client = boto3.client('guardduty')
        
        # Check for existing detectors
        print("Checking for existing GuardDuty detectors...")
        detectors = client.list_detectors()
        
        if detectors['DetectorIds']:
            detector_id = detectors['DetectorIds'][0]
            print(f"Found existing detector: {detector_id}")
            
            # Get detector status
            response = client.get_detector(DetectorId=detector_id)
            status = response['Status']
            print(f"Detector status: {status}")
            
            if status != 'ENABLED':
                print("Enabling detector...")
                client.update_detector(
                    DetectorId=detector_id,
                    Enable=True
                )
                print("GuardDuty enabled successfully.")
            else:
                print("GuardDuty is already enabled.")
                
        else:
            print("No detector found. Creating new detector...")
            response = client.create_detector(
                Enable=True,
                FindingPublishingFrequency='FIFTEEN_MINUTES'
            )
            detector_id = response['DetectorId']
            print(f"Created and enabled GuardDuty detector: {detector_id}")
            
        return True

    except Exception as e:
        print(f"Error: {str(e)}")
        if "NoCredentialsError" in str(e):
            print("AWS credentials not found. Please configure them via 'aws configure' or environment variables.")
        return False

if __name__ == "__main__":
    success = enable_guardduty()
    sys.exit(0 if success else 1)
