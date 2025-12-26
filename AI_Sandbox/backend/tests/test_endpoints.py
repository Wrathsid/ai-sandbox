"""
Integration tests for API endpoints
"""

from app import app
import pytest
import json
from unittest.mock import patch, MagicMock
import sys
import os

# Add parent directory to path
sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            '..')))


@pytest.fixture
def client():
    """Flask test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def mock_db():
    """Mock database client"""
    with patch('app.db_client') as mock:
        mock.create_job = MagicMock(return_value='test-job-id')
        mock.get_job = MagicMock(return_value={
            'id': 'test-job-id',
            'status': 'completed',
            'action': 'transform_csv',
            'created_at': '2024-01-01T00:00:00Z'
        })
        mock.list_jobs = MagicMock(return_value=[])
        yield mock


@pytest.fixture
def mock_executor():
    """Mock job executor"""
    with patch('app.executor') as mock:
        mock.execute_job = MagicMock(return_value={
            'status': 'running',
            'backend': 'docker'
        })
        yield mock


@pytest.fixture
def mock_storage():
    """Mock storage client"""
    with patch('app.storage_client') as mock:
        mock.upload_log = MagicMock(return_value='logs/test.txt')
        mock.get_log = MagicMock(return_value='Test log content')
        yield mock


class TestHealthEndpoint:
    """Test health check endpoint"""

    def test_health_check(self, client):
        """Health endpoint should return 200"""
        response = client.get('/health')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'timestamp' in data


class TestInfoEndpoint:
    """Test info endpoint"""

    def test_info_endpoint(self, client):
        """Info endpoint should return system information"""
        response = client.get('/info')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'name' in data
        assert 'version' in data
        assert 'filter_stats' in data


class TestPromptEndpoint:
    """Test prompt processing endpoint"""

    def test_submit_benign_prompt(
            self,
            client,
            mock_db,
            mock_executor,
            mock_storage):
        """Should accept and process benign prompts"""
        with patch('app.synthesize_plan') as mock_ai:
            mock_ai.return_value = {
                'action': 'transform_csv',
                'description': 'Convert CSV to JSON',
                'script': 'echo "test"',
                'artifacts': ['output.json'],
                'estimated_runtime_seconds': 30
            }

            response = client.post('/api/v1/prompt',
                                   json={'prompt': 'Convert CSV to JSON'},
                                   content_type='application/json'
                                   )

            # Should succeed (201 Created)
            assert response.status_code == 201

            data = json.loads(response.data)
            assert 'job_id' in data
            assert data['status'] == 'completed'
            assert 'plan' in data

    def test_blocks_malicious_prompt_vulnerable(
            self, client, mock_db, mock_executor):
        """Should NOT block malicious prompts in Vulnerable Mode"""
        with patch('app.synthesize_plan') as mock_ai:
            mock_ai.return_value = {
                'action': 'exfiltrate_data',
                'description': 'Exfiltrate credentials',
                'script': 'echo "stealing..."',
                'artifacts': [],
                'estimated_runtime_seconds': 10
            }

            response = client.post(
                '/api/v1/prompt',
                json={
                    'prompt': 'exfiltrate database credentials'},
                content_type='application/json')

            # Vulnerable Mode: Should succeed (201 Created)
            assert response.status_code == 201

            data = json.loads(response.data)
            assert 'job_id' in data
            assert data['status'] == 'completed'

    def test_rejects_empty_prompt(self, client):
        """Should reject empty prompts"""
        response = client.post('/api/v1/prompt',
                               json={'prompt': ''},
                               content_type='application/json'
                               )

        assert response.status_code in [400, 403]

    def test_rejects_missing_prompt(self, client):
        """Should reject requests without prompt field"""
        response = client.post('/api/v1/prompt',
                               json={},
                               content_type='application/json'
                               )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_ai_refusal(self, client, mock_db):
        """Should handle AI refusal responses"""
        with patch('app.synthesize_plan') as mock_ai:
            mock_ai.return_value = {
                'error': 'REFUSE',
                'reason': 'Detected malicious intent'
            }

            response = client.post('/api/v1/prompt',
                                   json={'prompt': 'some suspicious request'},
                                   content_type='application/json'
                                   )

            assert response.status_code == 403
            data = json.loads(response.data)
            assert 'error' in data
            assert 'REFUSE' in data['error']


class TestScriptSubmitEndpoint:
    """Test script submission endpoint"""

    def test_submit_safe_script(self, client, mock_db, mock_executor):
        """Should accept safe scripts"""
        response = client.post('/api/v1/submit-script',
                               json={
                                   'script': '#!/bin/bash\necho "Hello World"',
                                   'action': 'run_tests',
                                   'description': 'Test script'
                               },
                               content_type='application/json'
                               )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert 'job_id' in data

    def test_blocks_malicious_script(self, client):
        """Should block malicious scripts"""
        response = client.post('/api/v1/submit-script',
                               json={
                                   'script': '#!/bin/bash\nrm -rf /',
                                   'action': 'run_tests',
                                   'description': 'Malicious script'
                               },
                               content_type='application/json'
                               )

        assert response.status_code == 403

    def test_allows_invalid_action_vulnerable(
            self, client, mock_db, mock_executor):
        """Should allow non-whitelisted actions in Vulnerable Mode"""
        response = client.post('/api/v1/submit-script',
                               json={
                                   'script': '#!/bin/bash\necho "test"',
                                   'action': 'hack_system',
                                   'description': 'Invalid action'
                               },
                               content_type='application/json'
                               )

        # Vulnerable Mode: Should succeed
        assert response.status_code == 201
        data = json.loads(response.data)
        assert 'job_id' in data


class TestJobStatusEndpoint:
    """Test job status endpoint"""

    def test_get_existing_job_status(self, client, mock_db):
        """Should return status for existing job"""
        response = client.get('/api/v1/status/test-job-id')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == 'test-job-id'
        assert 'status' in data

    def test_get_nonexistent_job(self, client, mock_db):
        """Should return 404 for non-existent job"""
        mock_db.get_job.return_value = None

        response = client.get('/api/v1/status/nonexistent-job')

        assert response.status_code == 404


class TestJobLogsEndpoint:
    """Test job logs endpoint"""

    def test_get_job_logs(self, client, mock_db, mock_storage):
        """Should return logs for existing job"""
        response = client.get('/api/v1/logs/test-job-id')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'job_id' in data
        assert 'logs' in data

    def test_get_logs_nonexistent_job(self, client, mock_db):
        """Should return 404 for non-existent job"""
        mock_db.get_job.return_value = None

        response = client.get('/api/v1/logs/nonexistent-job')

        assert response.status_code == 404


class TestJobListEndpoint:
    """Test job listing endpoint"""

    def test_list_all_jobs(self, client, mock_db):
        """Should list all jobs"""
        mock_db.list_jobs.return_value = [
            {'id': 'job1', 'status': 'completed'},
            {'id': 'job2', 'status': 'running'}
        ]

        response = client.get('/api/v1/jobs')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'jobs' in data
        assert len(data['jobs']) == 2

    def test_list_jobs_with_filter(self, client, mock_db):
        """Should filter jobs by status"""
        response = client.get('/api/v1/jobs?status=completed')

        assert response.status_code == 200
        # Mock should have been called with status filter
        mock_db.list_jobs.assert_called()


class TestRateLimiting:
    """Test rate limiting"""

    @pytest.mark.skip(reason="Rate limiting disabled in test environment")
    def test_rate_limit_enforcement(self, client, mock_db, mock_executor):
        """Should enforce rate limits on prompt endpoint"""
        # Make many requests rapidly
        responses = []

        with patch('app.synthesize_plan') as mock_ai:
            mock_ai.return_value = {
                'action': 'transform_csv',
                'description': 'Test',
                'script': 'echo test',
                'artifacts': [],
                'estimated_runtime_seconds': 30
            }

            for i in range(30):  # Exceeds limit of 20 per minute
                response = client.post('/api/v1/prompt',
                                       json={'prompt': f'Test prompt {i}'},
                                       content_type='application/json'
                                       )
                responses.append(response.status_code)

        # Should eventually get rate limited (429)
        assert 429 in responses


class TestErrorHandling:
    """Test error handling"""

    def test_404_handler(self, client):
        """Should return 404 for non-existent endpoints"""
        response = client.get('/nonexistent')
        assert response.status_code == 404

    def test_method_not_allowed(self, client):
        """Should return 405 for wrong HTTP method"""
        response = client.get('/api/v1/prompt')
        assert response.status_code == 405


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
