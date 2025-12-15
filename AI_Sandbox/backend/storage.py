"""
Storage Module - AWS S3 Integration
Handles file uploads and retrievals from AWS S3
"""

import os
import logging
from typing import Optional, List
from datetime import datetime, timezone
import boto3

logger = logging.getLogger(__name__)


class MockStorage:
    """Mock storage client for development when Supabase is unavailable"""

    def __init__(self):
        self.buckets = {}
        logger.info("Mock storage client initialized")

    def create_bucket(self, bucket_name: str, **kwargs):
        """Mock bucket creation"""
        self.buckets[bucket_name] = {}
        logger.info(f"Mock bucket '{bucket_name}' created")
        return {"name": bucket_name}

    def upload(self, bucket: str, path: str, file_data: bytes, **kwargs):
        """Mock file upload"""
        if bucket not in self.buckets:
            self.buckets[bucket] = {}
        self.buckets[bucket][path] = file_data
        logger.info(f"Mock uploaded file '{path}' to bucket '{bucket}'")
        return {"path": path}

    def download(self, bucket: str, path: str):
        """Mock file download"""
        if bucket in self.buckets and path in self.buckets[bucket]:
            return self.buckets[bucket][path]
        return None

    def remove(self, bucket: str, paths: List[str]):
        """Mock file removal"""
        if bucket in self.buckets:
            for path in paths:
                if path in self.buckets[bucket]:
                    del self.buckets[bucket][path]
                    logger.info(
                        f"Mock removed file '{path}' from bucket '{bucket}'")
        return [{"name": path} for path in paths]

    def list_buckets(self):
        """Mock bucket listing"""
        return [{"name": bucket} for bucket in self.buckets.keys()]


# AWS S3 configuration
AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-1")
S3_BUCKET_NAME = os.getenv(
    "S3_BUCKET_NAME",
    "dev-ai-sandbox-artifacts-674171865029-ap-southeast-1")
LOGS_BUCKET = os.getenv("S3_LOGS_BUCKET", f"{S3_BUCKET_NAME}")
UPLOADS_BUCKET = os.getenv("S3_UPLOADS_BUCKET", f"{S3_BUCKET_NAME}/uploads")
OUTPUTS_BUCKET = os.getenv("S3_OUTPUTS_BUCKET", f"{S3_BUCKET_NAME}/outputs")


class StorageClient:
    """Wrapper for AWS S3 operations"""

    def __init__(self):
        try:
            # Initialize S3 client
            self.s3_client = boto3.client('s3', region_name=AWS_REGION)
            self.bucket_name = S3_BUCKET_NAME
            logger.info(
                f"AWS S3 Storage client initialized with bucket: {
                    self.bucket_name}")

        except Exception as e:
            logger.warning(f"Failed to initialize S3 Storage client: {e}")
            logger.warning(
                "Falling back to mock storage client for development")
            # Fallback to mock client
            self.s3_client = None
            self.storage = MockStorage()

    def create_buckets_if_not_exist(self):
        """Buckets are managed by CloudFormation, no need to create"""
        logger.info(f"Using S3 bucket: {self.bucket_name}")
        pass

    def upload_log(self, job_id: str, content: str) -> str:
        """
        Upload job logs to S3

        Args:
            job_id: Job identifier
            content: Log content

        Returns:
            Storage path
        """
        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            file_path = f"logs/{job_id}/log_{timestamp}.txt"

            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_path,
                Body=content.encode('utf-8'),
                ContentType='text/plain'
            )

            logger.info(f"Uploaded log for job {job_id} to {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Failed to upload log for job {job_id}: {e}")
            raise

    def get_log(
            self,
            job_id: str,
            file_path: Optional[str] = None) -> Optional[str]:
        """
        Retrieve job logs from S3

        Args:
            job_id: Job identifier
            file_path: Specific log file path (optional)

        Returns:
            Log content as string
        """
        try:
            if not file_path:
                # List files for this job and get the latest
                response = self.s3_client.list_objects_v2(
                    Bucket=self.bucket_name,
                    Prefix=f"logs/{job_id}/"
                )

                if 'Contents' not in response or not response['Contents']:
                    logger.warning(f"No logs found for job {job_id}")
                    return None

                # Get the most recent log file
                latest_file = sorted(
                    response['Contents'],
                    key=lambda f: f['LastModified'],
                    reverse=True)[0]
                file_path = latest_file['Key']

            # Download the log file
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=file_path
            )

            return response['Body'].read().decode('utf-8')

        except Exception as e:
            logger.error(f"Failed to retrieve log for job {job_id}: {e}")
            return None

    def upload_file(
            self,
            bucket: str,
            file_path: str,
            content: bytes,
            content_type: str = "application/octet-stream") -> str:
        """
        Upload a file to S3

        Args:
            bucket: Bucket name or prefix
            file_path: Destination path in bucket
            content: File content as bytes
            content_type: MIME type

        Returns:
            Storage path
        """
        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_path,
                Body=content,
                ContentType=content_type
            )

            logger.info(f"Uploaded file to {self.bucket_name}/{file_path}")
            return file_path

        except Exception as e:
            logger.error(
                f"Failed to upload file to {
                    self.bucket_name}/{file_path}: {e}")
            raise

    def download_file(self, bucket: str, file_path: str) -> Optional[bytes]:
        """
        Download a file from S3

        Args:
            bucket: Bucket name or prefix
            file_path: File path in bucket

        Returns:
            File content as bytes
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=file_path
            )
            logger.info(f"Downloaded file from {self.bucket_name}/{file_path}")
            return response['Body'].read()

        except Exception as e:
            logger.error(
                f"Failed to download file from {
                    self.bucket_name}/{file_path}: {e}")
            return None

    def list_files(self, bucket: str, prefix: str = "") -> list:
        """
        List files in a bucket with optional prefix

        Args:
            bucket: Bucket name or prefix
            prefix: Path prefix to filter by

        Returns:
            List of file metadata
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )

            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        'name': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'].isoformat()
                    })

            return files

        except Exception as e:
            logger.error(f"Failed to list files in {self.bucket_name}: {e}")
            return []

    def delete_file(self, bucket: str, file_path: str) -> bool:
        """
        Delete a file from S3

        Args:
            bucket: Bucket name or prefix
            file_path: File path in bucket

        Returns:
            Success status
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_path
            )
            logger.info(f"Deleted file {self.bucket_name}/{file_path}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to delete file {
                    self.bucket_name}/{file_path}: {e}")
            return False

    def get_public_url(self, bucket: str, file_path: str) -> Optional[str]:
        """
        Get a public URL for a file

        Args:
            bucket: Bucket name or prefix
            file_path: File path in bucket

        Returns:
            Public URL or None
        """
        try:
            url = (
                f"https://{self.bucket_name}.s3.{AWS_REGION}"
                f".amazonaws.com/{file_path}"
            )
            return url

        except Exception as e:
            logger.error(
                f"Failed to get public URL for {
                    self.bucket_name}/{file_path}: {e}")
            return None

    def create_signed_url(
            self,
            bucket: str,
            file_path: str,
            expires_in: int = 3600) -> Optional[str]:
        """
        Create a signed URL for temporary access to a private file

        Args:
            bucket: Bucket name or prefix
            file_path: File path in bucket
            expires_in: Expiration time in seconds

        Returns:
            Signed URL or None
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': file_path},
                ExpiresIn=expires_in
            )
            return url

        except Exception as e:
            logger.error(
                f"Failed to create signed URL for {
                    self.bucket_name}/{file_path}: {e}")
            return None


# Global storage client instance
_storage_client: Optional[StorageClient] = None


def get_storage_client() -> StorageClient:
    """Get or create the global storage client instance"""
    global _storage_client

    if _storage_client is None:
        _storage_client = StorageClient()
        _storage_client.create_buckets_if_not_exist()

    return _storage_client
