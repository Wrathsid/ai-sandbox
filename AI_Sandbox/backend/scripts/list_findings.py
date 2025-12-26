import boto3
import json


def list_findings():
    try:
        client = boto3.client('guardduty')
        detectors = client.list_detectors()
        if not detectors['DetectorIds']:
            return

        detector_id = detectors['DetectorIds'][0]
        response = client.list_findings(
            DetectorId=detector_id,
            FindingCriteria={
                'Criterion': {
                    'service.archived': {'Eq': ['false']}
                }
            },
            SortCriteria={
                'AttributeName': 'severity',
                'OrderBy': 'DESC'
            },
            MaxResults=10
        )

        finding_ids = response['FindingIds']
        if not finding_ids:
            print("[]")
            return

        findings = client.get_findings(
            DetectorId=detector_id,
            FindingIds=finding_ids)

        with open('findings.json', 'w') as f:
            json.dump(findings['Findings'], f, indent=2, default=str)

        print("Done")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    list_findings()
