# API Reference

Complete API documentation for the AI Sandbox backend service.

**Base URL**: `http://localhost:5000` (development) or your deployed ALB endpoint

---

## Table of Contents

- [Authentication](#authentication)
- [Health & Status](#health--status)
- [Job Management](#job-management)
- [Security Scanner](#security-scanner)
- [Attack Modules](#attack-modules)
- [Blue Team Defense](#blue-team-defense)
- [Results & Artifacts](#results--artifacts)

---

## Authentication

Currently, the API does not require authentication for local development. In production deployments, implement API key authentication or AWS IAM-based access control.

---

## Health & Status

### GET /health

Health check endpoint for load balancers and monitoring.

**Response** (200 OK):
```json
{
  "status": "healthy",
  "timestamp": "2024-01-04T12:00:00Z"
}
```

### GET /api/status

Get system status and configuration.

**Response** (200 OK):
```json
{
  "kubernetes_enabled": true,
  "s3_enabled": true,
  "ai_model": "llama3-70b-8192",
  "environment": "production"
}
```

---

## Job Management

### POST /api/submit

Submit a job for execution in an isolated container.

**Request Body**:
```json
{
  "code": "import os; print(os.listdir('/'))",
  "language": "python",
  "timeout": 300
}
```

**Response** (200 OK):
```json
{
  "job_id": "job-abc123def456",
  "status": "pending",
  "created_at": "2024-01-04T12:00:00Z"
}
```

### GET /api/job/{job_id}

Get job status and results.

**Parameters**:
- `job_id` (path): Unique job identifier

**Response** (200 OK):
```json
{
  "job_id": "job-abc123def456",
  "status": "completed",
  "output": "bin\nboot\ndev\netc...",
  "exit_code": 0,
  "runtime_seconds": 1.23,
  "created_at": "2024-01-04T12:00:00Z",
  "completed_at": "2024-01-04T12:00:01Z"
}
```

**Status Values**: `pending`, `running`, `completed`, `failed`, `timeout`

### GET /api/jobs

List all jobs for the current session.

**Query Parameters**:
- `limit` (optional): Max results to return (default: 50)
- `status` (optional): Filter by status

**Response** (200 OK):
```json
{
  "jobs": [
    {
      "job_id": "job-abc123",
      "status": "completed",
      "created_at": "2024-01-04T12:00:00Z"
    }
  ],
  "total": 42
}
```

---

## Security Scanner

### POST /api/scan

Initiate a security scan against a target.

**Request Body**:
```json
{
  "target_url": "https://example.com",
  "scan_type": "comprehensive",
  "intensity": "medium",
  "mode": "attack"
}
```

**Parameters**:
- `target_url`: Target website URL
- `scan_type`: `quick`, `comprehensive`, `targeted`
- `intensity`: `low`, `medium`, `high`
- `mode`: `attack` or `defense`

**Response** (200 OK):
```json
{
  "scan_id": "scan-xyz789",
  "status": "running",
  "target": "https://example.com",
  "estimated_duration": 180
}
```

### GET /api/scan/{scan_id}

Get scan progress and results.

**Response** (200 OK):
```json
{
  "scan_id": "scan-xyz789",
  "status": "completed",
  "progress": 100,
  "findings": [
    {
      "module": "sql_injection",
      "severity": "high",
      "finding": "SQL injection vulnerability in login form",
      "evidence": "parameter 'username' is vulnerable"
    }
  ],
  "summary": {
    "total_checks": 25,
    "vulnerabilities_found": 3,
    "high": 1,
    "medium": 2,
    "low": 0
  }
}
```

### GET /api/scan/{scan_id}/status

Get real-time scan progress (for polling).

**Response** (200 OK):
```json
{
  "scan_id": "scan-xyz789",
  "status": "running",
  "progress": 65,
  "current_module": "xss_detector",
  "findings_count": 2
}
```

---

## Attack Modules

### GET /api/modules

List all available attack/scanner modules.

**Response** (200 OK):
```json
{
  "modules": [
    {
      "name": "sql_injection",
      "category": "injection",
      "description": "Detects SQL injection vulnerabilities"
    },
    {
      "name": "xss_detector",
      "category": "injection",
      "description": "Detects cross-site scripting vulnerabilities"
    }
  ],
  "total": 25
}
```

### POST /api/attack/{module_name}

Execute a specific attack module.

**Parameters**:
- `module_name` (path): Name of the module to execute

**Request Body**:
```json
{
  "target": "https://example.com",
  "options": {
    "intensity": "medium",
    "timeout": 60
  }
}
```

**Response** (200 OK):
```json
{
  "module": "sql_injection",
  "findings": [
    {
      "vulnerability": "SQL Injection",
      "location": "/login?username=",
      "severity": "high"
    }
  ],
  "execution_time": 12.5
}
```

---

## Blue Team Defense

### POST /api/defense/analyze

Analyze security posture and get defensive recommendations.

**Request Body**:
```json
{
  "target": "https://example.com",
  "scan_results": "scan-xyz789"
}
```

**Response** (200 OK):
```json
{
  "risk_level": "high",
  "compliance_score": 65,
  "posture_score": 72,
  "recommendations": [
    {
      "priority": "critical",
      "category": "input_validation",
      "recommendation": "Implement parameterized queries",
      "affected_areas": ["/api/login", "/api/search"]
    }
  ]
}
```

### GET /api/defense/posture

Get current security posture metrics.

**Response** (200 OK):
```json
{
  "overall_score": 78,
  "categories": {
    "authentication": 85,
    "authorization": 72,
    "data_protection": 80,
    "input_validation": 65
  },
  "last_assessment": "2024-01-04T12:00:00Z"
}
```

---

## Results & Artifacts

### GET /api/results/{scan_id}/report

Download scan report in various formats.

**Query Parameters**:
- `format`: `json`, `pdf`, `html` (default: `json`)

**Response** (200 OK):
Returns report in requested format.

### GET /api/artifacts/{job_id}

Get artifacts (logs, screenshots) for a job.

**Response** (200 OK):
```json
{
  "artifacts": [
    {
      "type": "log",
      "filename": "job-abc123.log",
      "size_bytes": 4096,
      "url": "s3://bucket/artifacts/job-abc123.log"
    }
  ]
}
```

---

## Error Responses

All endpoints return standard error responses:

**400 Bad Request**:
```json
{
  "error": "Invalid request",
  "message": "Missing required field: target_url"
}
```

**404 Not Found**:
```json
{
  "error": "Not found",
  "message": "Job job-abc123 not found"
}
```

**500 Internal Server Error**:
```json
{
  "error": "Internal server error",
  "message": "Failed to connect to database"
}
```

---

## Rate Limiting

- Default: 100 requests per minute per IP
- Scan endpoints: 10 scans per hour per IP
- Returns `429 Too Many Requests` when exceeded

**Response Headers**:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1704369600
```

---

## WebSocket API (Real-time Updates)

### WS /ws/scan/{scan_id}

Subscribe to real-time scan progress updates.

**Message Format**:
```json
{
  "type": "progress",
  "scan_id": "scan-xyz789",
  "progress": 75,
  "current_module": "csrf_tester",
  "findings_count": 5
}
```

**Event Types**: `progress`, `finding`, `completed`, `error`

---

## Example Usage

### Python
```python
import requests

# Start a scan
response = requests.post('http://localhost:5000/api/scan', json={
    'target_url': 'https://example.com',
    'scan_type': 'comprehensive',
    'intensity': 'medium'
})
scan_id = response.json()['scan_id']

# Get results
results = requests.get(f'http://localhost:5000/api/scan/{scan_id}')
print(results.json())
```

### JavaScript (Frontend)
```javascript
// Start a scan
const response = await fetch('/api/scan', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    target_url: 'https://example.com',
    scan_type: 'comprehensive',
    intensity: 'medium'
  })
});
const { scan_id } = await response.json();

// Poll for results
const pollResults = async () => {
  const res = await fetch(`/api/scan/${scan_id}/status`);
  const data = await res.json();
  if (data.status === 'completed') {
    console.log('Scan complete!', data);
  }
};
```

---

## Additional Resources

- [Security Scanner Reference](SECURITY_SCANNER_UI_REFERENCE.md)
- [Attack Scenarios Guide](../labs/attack-scenarios.md)
- [Deployment Guide](../setup/deployment-guide.md)
