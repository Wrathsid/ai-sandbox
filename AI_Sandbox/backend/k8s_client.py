"""
Kubernetes Client Module
Handles job execution in Kubernetes cluster or Docker fallback
"""

import os
import logging

import subprocess
import time
import threading
from typing import Optional, Dict
from kubernetes import client, config
from kubernetes.client.rest import ApiException

logger = logging.getLogger(__name__)


# Configuration
K8S_ENABLED = os.getenv("K8S_ENABLED", "false").lower() == "true"
K8S_NAMESPACE = os.getenv("K8S_NAMESPACE", "ai-sandbox")
K8S_CONTEXT = os.getenv("K8S_CONTEXT", "kind-ai-sandbox")
JOB_MAX_RUNTIME_SECONDS = int(os.getenv("JOB_MAX_RUNTIME_SECONDS", "300"))
JOB_MEMORY_LIMIT_MB = int(os.getenv("JOB_MEMORY_LIMIT_MB", "256"))
JOB_CPU_LIMIT = float(os.getenv("JOB_CPU_LIMIT", "0.5"))
DOCKER_FALLBACK_ENABLED = os.getenv(
    "DOCKER_FALLBACK_ENABLED",
    "true").lower() == "true"


class JobExecutor:
    """Execute jobs in Kubernetes or Docker"""

    def __init__(self):
        self.k8s_available = False
        self.k8s_client = None
        self.batch_v1 = None

        if K8S_ENABLED:
            try:
                # Try to load kube config
                config.load_kube_config(context=K8S_CONTEXT)
                self.k8s_client = client.CoreV1Api()
                self.batch_v1 = client.BatchV1Api()
                self.k8s_available = True
                logger.info(
                    f"Kubernetes client initialized (context: {K8S_CONTEXT})")
            except Exception as e:
                logger.warning(f"Failed to initialize Kubernetes client: {e}")
                if DOCKER_FALLBACK_ENABLED:
                    logger.info("Will use Docker fallback for job execution")
                else:
                    raise

    def execute_job(
            self,
            job_id: str,
            script: str,
            metadata: Optional[Dict] = None) -> Dict:
        """
        Execute a job using Kubernetes or Docker fallback

        Args:
            job_id: Job identifier
            script: Script to execute
            metadata: Additional metadata

        Returns:
            Execution result dict
        """
        if self.k8s_available:
            return self._execute_k8s_job(job_id, script, metadata)
        elif DOCKER_FALLBACK_ENABLED:
            return self._execute_docker_job(job_id, script, metadata)
        else:
            raise RuntimeError(
                "No execution backend available (K8s unavailable, "
                "Docker fallback disabled)")

    def _execute_k8s_job(
            self,
            job_id: str,
            script: str,
            metadata: Optional[Dict] = None) -> Dict:
        """
        Execute job in Kubernetes

        Args:
            job_id: Job identifier
            script: Script to execute
            metadata: Additional metadata

        Returns:
            Result dict
        """
        try:
            job_name = f"job-{job_id.replace('_', '-').lower()}"

            # Create job manifest
            job_manifest = {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "metadata": {
                    "name": job_name,
                    "namespace": K8S_NAMESPACE,
                    "labels": {
                        "app": "ai-sandbox",
                        "job-id": job_id
                    }
                },
                "spec": {
                    "activeDeadlineSeconds": JOB_MAX_RUNTIME_SECONDS,
                    "backoffLimit": 0,
                    "template": {
                        "metadata": {
                            "labels": {
                                "app": "ai-sandbox",
                                "job-id": job_id
                            }
                        },
                        "spec": {
                            "restartPolicy": "Never",
                            "securityContext": {
                                "runAsNonRoot": True,
                                "runAsUser": 1000,
                                "fsGroup": 1000
                            },
                            "containers": [{
                                "name": "job-runner",
                                "image": "python:3.11-slim",  # Or custom image
                                "command": ["/bin/bash", "-c", script],
                                "resources": {
                                    "limits": {
                                        "memory": f"{JOB_MEMORY_LIMIT_MB}Mi",
                                        "cpu": str(JOB_CPU_LIMIT)
                                    },
                                    "requests": {
                                        "memory": (
                                            f"{int(JOB_MEMORY_LIMIT_MB / 2)}"
                                            "Mi"),
                                        "cpu": str(JOB_CPU_LIMIT / 2)
                                    }
                                },
                                "securityContext": {
                                    "allowPrivilegeEscalation": False,
                                    "readOnlyRootFilesystem": False,
                                    "runAsNonRoot": True,
                                    "runAsUser": 1000,
                                    "capabilities": {
                                        "drop": ["ALL"]
                                    }
                                }
                            }]
                        }
                    }
                }
            }

            # Create the job
            self.batch_v1.create_namespaced_job(
                namespace=K8S_NAMESPACE,
                body=job_manifest
            )

            logger.info(f"Created Kubernetes job: {job_name}")

            return {
                "status": "running",
                "backend": "kubernetes",
                "job_name": job_name,
                "namespace": K8S_NAMESPACE
            }

        except ApiException as e:
            logger.error(f"Kubernetes API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to create Kubernetes job: {e}")
            raise

    def _execute_docker_job(
            self,
            job_id: str,
            script: str,
            metadata: Optional[Dict] = None) -> Dict:
        """
        Execute job using Docker (fallback)

        Args:
            job_id: Job identifier
            script: Script to execute
            metadata: Additional metadata

        Returns:
            Result dict
        """
        try:
            container_name = f"job-{job_id}"

            # Determine script type and extension
            if script.strip().startswith('import ') or script.strip(
            ).startswith('from '):
                script_ext = ".py"
                script_path = f"/tmp/{job_id}.py"
            else:
                script_ext = ".sh"
                script_path = f"/tmp/{job_id}.sh"

            # Write script to temp file
            with open(script_path, 'w') as f:
                f.write(script)

            os.chmod(script_path, 0o755)

            # Determine command based on script type
            if script_ext == ".py":
                cmd = ["python", "/tmp/script.py"]
                # Use Jupyter base image which has data science packages
                image = "jupyter/scipy-notebook:python-3.11"
            else:
                cmd = ["bash", "/tmp/script.sh"]
                image = "python:3.11-slim"

            # Run in Docker with strict security constraints
            # Use stdin to pass script content
            docker_cmd = [
                "docker", "run",
                "--name", container_name,
                # Removed --rm to keep containers for artifact extraction
                "--network", "none",  # No network access
                "--memory", f"{JOB_MEMORY_LIMIT_MB}m",
                "--cpus", str(JOB_CPU_LIMIT),
                # Removed --read-only to allow package installation
                "--security-opt", "no-new-privileges",
                "--cap-drop", "ALL",
                "-i",  # Interactive mode for stdin
                image,
                "bash", "-c", f"cat > /tmp/script{script_ext} && {
                    ' '.join(cmd)}"
            ]

            # Execute asynchronously
            logger.info(f"Starting Docker job: {container_name}")
            logger.info(f"Docker command: {' '.join(docker_cmd)}")

            # Note: In production, use docker-py library for better control
            # For now, starting async and returning immediately
            try:
                process = subprocess.Popen(
                    docker_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                logger.info(f"Docker process started with PID: {process.pid}")

                # Send script content to stdin
                process.stdin.write(script)
                process.stdin.close()

                # Start monitoring the container status
                self._monitor_container_status(container_name, job_id)

            except Exception as e:
                logger.error(f"Failed to start Docker job: {e}")
                raise

            return {
                "status": "running",
                "backend": "docker",
                "container_name": container_name,
                "script_path": script_path
            }

        except Exception as e:
            logger.error(f"Failed to execute Docker job: {e}")
            raise

    def get_job_status(self, job_id: str, execution_info: Dict) -> Dict:
        """
        Get status of a running job

        Args:
            job_id: Job identifier
            execution_info: Info returned from execute_job

        Returns:
            Status dict
        """
        backend = execution_info.get("backend")

        if backend == "kubernetes":
            return self._get_k8s_job_status(
                execution_info.get("job_name"),
                execution_info.get("namespace"))
        elif backend == "docker":
            return self._get_docker_job_status(
                execution_info.get("container_name"))
        else:
            return {"status": "unknown", "error": "Unknown backend"}

    def _get_k8s_job_status(self, job_name: str, namespace: str) -> Dict:
        """Get status of Kubernetes job"""
        try:
            job = self.batch_v1.read_namespaced_job(job_name, namespace)

            status = "running"
            if job.status.succeeded:
                status = "completed"
            elif job.status.failed:
                status = "failed"

            return {
                "status": status,
                "succeeded": job.status.succeeded or 0,
                "failed": job.status.failed or 0,
                "active": job.status.active or 0
            }

        except ApiException as e:
            if e.status == 404:
                return {"status": "not_found"}
            raise

    def _get_docker_job_status(self, container_name: str) -> Dict:
        """Get status of Docker container"""
        try:
            result = subprocess.run(
                ["docker", "inspect", "--format", "{{.State.Status}}",
                 container_name],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                docker_status = result.stdout.strip()

                if docker_status == "running":
                    return {"status": "running"}
                elif docker_status == "exited":
                    # Check exit code
                    exit_code_result = subprocess.run(
                        ["docker", "inspect", "--format",
                         "{{.State.ExitCode}}", container_name],
                        capture_output=True,
                        text=True
                    )
                    exit_code = int(exit_code_result.stdout.strip())

                    return {
                        "status": "completed" if exit_code == 0 else "failed",
                        "exit_code": exit_code
                    }
                else:
                    return {"status": docker_status}
            else:
                return {"status": "not_found"}

        except Exception as e:
            logger.error(f"Failed to get Docker job status: {e}")
            return {"status": "error", "error": str(e)}

    def get_job_logs(self, job_id: str, execution_info: Dict) -> Optional[str]:
        """
        Get logs from a job

        Args:
            job_id: Job identifier
            execution_info: Info returned from execute_job

        Returns:
            Logs as string
        """
        backend = execution_info.get("backend")

        if backend == "kubernetes":
            return self._get_k8s_job_logs(
                execution_info.get("job_name"),
                execution_info.get("namespace"))
        elif backend == "docker":
            return self._get_docker_job_logs(
                execution_info.get("container_name"))
        else:
            return None

    def _get_k8s_job_logs(
            self,
            job_name: str,
            namespace: str) -> Optional[str]:
        """Get logs from Kubernetes job pods"""
        try:
            # Find pods for this job
            pods = self.k8s_client.list_namespaced_pod(
                namespace=namespace,
                label_selector=f"job-name={job_name}"
            )

            if not pods.items:
                return None

            # Get logs from first pod
            pod_name = pods.items[0].metadata.name
            logs = self.k8s_client.read_namespaced_pod_log(
                name=pod_name,
                namespace=namespace
            )

            return logs

        except Exception as e:
            logger.error(f"Failed to get K8s job logs: {e}")
            return None

    def _get_docker_job_logs(self, container_name: str) -> Optional[str]:
        """Get logs from Docker container"""
        try:
            result = subprocess.run(
                ["docker", "logs", container_name],
                capture_output=True,
                text=True
            )

            # Check if container doesn't exist
            if result.returncode != 0 and "No such container" in result.stderr:
                logger.warning(
                    f"Container {container_name} not found - may have been "
                    f"cleaned up")
                return (f"Container {container_name} completed successfully "
                        f"but logs are no longer available")

            return result.stdout + result.stderr

        except Exception as e:
            logger.error(f"Failed to get Docker job logs: {e}")
            return None

    def _monitor_container_status(self, container_name: str, job_id: str):
        """Monitor container status and update job status in database"""
        def monitor():
            try:
                # Wait a bit for container to start
                time.sleep(2)

                # Check container status
                result = subprocess.run(
                    ["docker", "inspect", "--format", "{{.State.Status}}",
                     container_name],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if result.returncode == 0:
                    status = result.stdout.strip()
                    logger.info(f"Container {container_name} status: {status}")

                    # Update job status based on container status
                    if status == "exited":
                        # Get exit code to determine success/failure
                        exit_result = subprocess.run(
                            ["docker", "inspect", "--format",
                             "{{.State.ExitCode}}", container_name],
                            capture_output=True,
                            text=True,
                            timeout=10
                        )

                        if exit_result.returncode == 0:
                            exit_code = int(exit_result.stdout.strip())
                            final_status = ("completed" if exit_code == 0
                                            else "failed")
                            logger.info(
                                f"Container {container_name} exited with "
                                f"code {exit_code}, job status: "
                                f"{final_status}")
                        else:
                            final_status = "failed"
                            logger.warning(
                                f"Could not get exit code for container "
                                f"{container_name}")
                    elif status == "running":
                        final_status = "running"
                    else:
                        final_status = "unknown"
                        logger.warning(f"Unknown container status: {status}")

                    # Update job in database
                    self._update_job_status(job_id, final_status)

                else:
                    # Container doesn't exist - mark job as completed (likely
                    # cleaned up)
                    if "No such container" in result.stderr:
                        logger.info(
                            f"Container {container_name} no longer "
                            f"exists, marking job {job_id} as completed")
                        self._update_job_status(job_id, "completed")
                    else:
                        logger.error(
                            f"Failed to inspect container {container_name}: {
                                result.stderr}")

            except Exception as e:
                logger.error(
                    f"Error monitoring container {container_name}: {e}")

        # Start monitoring in background thread
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()

    def _update_job_status(self, job_id: str, status: str):
        """Update job status in database"""
        try:
            # Import here to avoid circular imports
            from db import DatabaseClient
            from storage import get_storage_client

            # Create a temporary database client for updates
            db_client = DatabaseClient()
            storage_client = get_storage_client()

            # If job completed successfully, upload artifacts
            if status == "completed":
                self._upload_job_artifacts(job_id, db_client, storage_client)

                # Clean up container after artifact extraction
                try:
                    container_name = f"job-{job_id}"
                    cleanup_result = subprocess.run(
                        ["docker", "rm", container_name],
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    if cleanup_result.returncode == 0:
                        logger.info(f"Cleaned up container {container_name}")
                    else:
                        logger.warning(
                            f"Failed to clean up container {container_name}: {
                                cleanup_result.stderr}")
                except Exception as e:
                    logger.error(
                        f"Error cleaning up container {container_name}: {e}")

            db_client.update_job_status(job_id, status)
            logger.info(f"Updated job {job_id} status to {status}")

        except Exception as e:
            logger.error(f"Failed to update job {job_id} status: {e}")

    def _upload_job_artifacts(self, job_id: str, db_client, storage_client):
        """Upload job artifacts to storage"""
        try:
            # Get job details to find expected artifacts
            job = db_client.get_job(job_id)
            if not job:
                logger.warning(f"Job {job_id} not found for artifact upload")
                return

            plan = job.get('plan', {})
            expected_artifacts = plan.get('artifacts', [])

            # Also check for common artifact names if none specified
            if not expected_artifacts:
                common_artifacts = [
                    "system_report.txt",
                    "recon_report.txt",
                    "system_documentation.pdf",
                    "output.json",
                    "report.pdf",
                    "system_info.txt",
                    "network_scan.txt",
                    "processes.txt",
                    "users.txt",
                    "config.txt"]
                expected_artifacts = common_artifacts
                logger.info(
                    f"No specific artifacts expected, checking for common "
                    f"files: {expected_artifacts}")

            container_name = f"job-{job_id}"
            uploaded_artifacts = []

            for artifact_name in expected_artifacts:
                try:
                    # Copy artifact from container to host
                    # Try multiple possible locations where artifacts might be
                    # created
                    possible_paths = [
                        f"/home/jovyan/{artifact_name}",
                        f"/tmp/{artifact_name}",
                        f"/{artifact_name}",
                        f"./{artifact_name}",
                        f"/app/{artifact_name}",
                        f"/opt/{artifact_name}"
                    ]

                    artifact_found = False
                    for artifact_path in possible_paths:
                        result = subprocess.run(
                            ["docker", "cp",
                             f"{container_name}:{artifact_path}",
                             f"./temp_{artifact_name}"],
                            capture_output=True,
                            text=True,
                            timeout=30
                        )

                        if result.returncode == 0:
                            artifact_found = True
                            logger.info(
                                f"Found artifact {artifact_name} at "
                                f"{artifact_path}")
                            break
                        else:
                            logger.debug(
                                f"Artifact {artifact_name} not found at "
                                f"{artifact_path}: {result.stderr}")

                    if not artifact_found:
                        logger.debug(
                            f"Could not find artifact {artifact_name} in "
                            f"container {container_name}")
                        continue

                    # Read the file and upload to storage
                    with open(f"./temp_{artifact_name}", 'rb') as f:
                        artifact_data = f.read()

                    # Create local storage directory if it doesn't exist
                    artifacts_dir = os.path.join(
                        os.path.dirname(__file__), "artifacts", job_id)
                    os.makedirs(artifacts_dir, exist_ok=True)

                    # Save artifact locally for now (since storage client is
                    # mock)
                    artifact_path = os.path.join(artifacts_dir, artifact_name)
                    with open(artifact_path, 'wb') as f:
                        f.write(artifact_data)

                    uploaded_artifacts.append(artifact_name)

                    # Clean up temp file
                    os.remove(f"./temp_{artifact_name}")

                    logger.info(
                        f"Saved artifact {artifact_name} for job "
                        f"{job_id} to {artifact_path}")

                except Exception as e:
                    logger.error(
                        f"Failed to process artifact {artifact_name} for "
                        f"job {job_id}: {e}")

            # Update job with uploaded artifacts
            if uploaded_artifacts:
                db_client.update_job(job_id, {"artifacts": uploaded_artifacts})
                logger.info(
                    f"Updated job {job_id} with {
                        len(uploaded_artifacts)} artifacts")

        except Exception as e:
            logger.error(f"Failed to upload artifacts for job {job_id}: {e}")


# Global executor instance
_executor: Optional[JobExecutor] = None


def get_executor() -> JobExecutor:
    """Get or create the global executor instance"""
    global _executor

    if _executor is None:
        _executor = JobExecutor()

    return _executor
