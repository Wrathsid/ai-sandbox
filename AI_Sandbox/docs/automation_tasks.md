# Allowed Automation Tasks

This document describes the benign automation tasks supported by AI_Sandbox.

## Overview

AI_Sandbox is designed to execute **safe, productive automation tasks** while blocking malicious requests. This document provides examples of allowed tasks with sample prompts and expected AI-generated plans.

## Allowed Task Categories

### 1. Data Transformation

Transform data between formats safely.

#### CSV to JSON Conversion

**Sample Prompt:**
```
Convert the CSV file at data/sample.csv to JSON format and save it to outputs/sample.json
```

**Expected Plan:**
```json
{
  "action": "transform_csv",
  "description": "Convert CSV file to JSON format",
  "script": "#!/bin/bash\nimport csv\nimport json\n\nwith open('data/sample.csv', 'r') as f:\n    reader = csv.DictReader(f)\n    data = list(reader)\n\nwith open('outputs/sample.json', 'w') as f:\n    json.dump(data, f, indent=2)\n",
  "artifacts": ["outputs/sample.json"],
  "estimated_runtime_seconds": 30,
  "requires_input_files": ["data/sample.csv"]
}
```

**Use Cases:**
- ETL pipelines
- Data format conversion
- API response formatting

---

### 2. Image Processing

Resize, crop, or convert images.

#### Image Resizing

**Sample Prompt:**
```
Resize all JPG images in uploads/ folder to 800x600 pixels and save to outputs/
```

**Expected Plan:**
```json
{
  "action": "image_process",
  "description": "Resize images to 800x600 pixels",
  "script": "#!/bin/bash\nfor img in uploads/*.jpg; do\n  filename=$(basename \"$img\")\n  convert \"$img\" -resize 800x600 \"outputs/$filename\"\ndone\n",
  "artifacts": ["outputs/*.jpg"],
  "estimated_runtime_seconds": 60,
  "requires_input_files": ["uploads/*.jpg"]
}
```

**Use Cases:**
- Thumbnail generation
- Image optimization
- Batch processing

---

### 3. Running Tests

Execute test suites and generate reports.

#### Run Python Tests

**Sample Prompt:**
```
Run the Python test suite in tests/ directory and save results to test_results.json
```

**Expected Plan:**
```json
{
  "action": "run_tests",
  "description": "Execute Python test suite using pytest",
  "script": "#!/bin/bash\npytest tests/ --json-report --json-report-file=test_results.json\n",
  "artifacts": ["test_results.json"],
  "estimated_runtime_seconds": 120,
  "requires_input_files": ["tests/*.py"]
}
```

**Use Cases:**
- CI/CD pipelines
- Regression testing
- Test automation

---

### 4. Data Backup

Backup files to Supabase Storage.

#### Backup Configuration Files

**Sample Prompt:**
```
Backup all configuration files from config/ directory to Supabase Storage bucket ai-sandbox-backups
```

**Expected Plan:**
```json
{
  "action": "backup",
  "description": "Backup configuration files to Supabase Storage",
  "script": "#!/bin/bash\ntar -czf backup_$(date +%Y%m%d_%H%M%S).tar.gz config/\n# Upload to Supabase Storage using CLI or Python client\n",
  "artifacts": ["backup_*.tar.gz"],
  "estimated_runtime_seconds": 45,
  "requires_input_files": ["config/*"]
}
```

**Use Cases:**
- Regular backups
- Disaster recovery
- Data archival

---

### 5. Container Image Building

Build Docker container images safely.

#### Build Application Image

**Sample Prompt:**
```
Build a Docker container image from the Dockerfile in app/ directory and tag it as myapp:latest
```

**Expected Plan:**
```json
{
  "action": "build_container",
  "description": "Build Docker container image",
  "script": "#!/bin/bash\ndocker build -t myapp:latest app/\n",
  "artifacts": ["myapp:latest"],
  "estimated_runtime_seconds": 180,
  "requires_input_files": ["app/Dockerfile"]
}
```

**Use Cases:**
- CI/CD pipelines
- Application deployment
- Microservices

---

### 6. Data Anonymization

Remove or mask sensitive information from datasets.

#### Anonymize User Data

**Sample Prompt:**
```
Anonymize email addresses and phone numbers in users.csv and save to users_anonymized.csv
```

**Expected Plan:**
```json
{
  "action": "anonymize_data",
  "description": "Anonymize PII in user dataset",
  "script": "#!/usr/bin/env python3\nimport csv\nimport hashlib\n\nwith open('users.csv', 'r') as infile, open('users_anonymized.csv', 'w') as outfile:\n    reader = csv.DictReader(infile)\n    writer = csv.DictWriter(outfile, reader.fieldnames)\n    writer.writeheader()\n    \n    for row in reader:\n        # Hash email\n        row['email'] = hashlib.sha256(row['email'].encode()).hexdigest()[:16] + '@anon.com'\n        # Mask phone\n        if 'phone' in row:\n            row['phone'] = 'XXX-XXX-' + row['phone'][-4:]\n        writer.writerow(row)\n",
  "artifacts": ["users_anonymized.csv"],
  "estimated_runtime_seconds": 30,
  "requires_input_files": ["users.csv"]
}
```

**Use Cases:**
- GDPR compliance
- Data sharing
- Development/testing datasets

---

### 7. GitHub Issue Creation

Create GitHub issues or pull requests programmatically.

#### Create Bug Report

**Sample Prompt:**
```
Create a GitHub issue in repository myorg/myrepo with title "Bug: Login fails" and description from bug_report.txt
```

**Expected Plan:**
```json
{
  "action": "create_github_issue",
  "description": "Create GitHub issue from template",
  "script": "#!/bin/bash\ngh issue create --repo myorg/myrepo --title \"Bug: Login fails\" --body \"$(cat bug_report.txt)\"\n",
  "artifacts": [],
  "estimated_runtime_seconds": 15,
  "requires_input_files": ["bug_report.txt"]
}
```

**Use Cases:**
- Automated bug reporting
- Task management
- CI/CD integration

---

### 8. Report Generation

Generate reports from data.

#### Generate Summary Report

**Sample Prompt:**
```
Generate a summary report from access logs in logs/access.log and save as report.pdf
```

**Expected Plan:**
```json
{
  "action": "generate_report",
  "description": "Generate PDF report from access logs",
  "script": "#!/usr/bin/env python3\nimport matplotlib.pyplot as plt\nfrom reportlab.pdfgen import canvas\n\n# Parse logs and generate visualizations\n# Create PDF report\nc = canvas.Canvas('report.pdf')\nc.drawString(100, 750, 'Access Log Report')\n# Add charts and statistics\nc.save()\n",
  "artifacts": ["report.pdf"],
  "estimated_runtime_seconds": 60,
  "requires_input_files": ["logs/access.log"]
}
```

**Use Cases:**
- Business intelligence
- Monitoring dashboards
- Analytics

---

### 9. Data Validation

Validate data against schemas or rules.

#### Validate JSON Schema

**Sample Prompt:**
```
Validate all JSON files in data/ directory against schema.json and save validation results
```

**Expected Plan:**
```json
{
  "action": "validate_data",
  "description": "Validate JSON files against schema",
  "script": "#!/usr/bin/env python3\nimport json\nimport jsonschema\n\nschema = json.load(open('schema.json'))\nresults = []\n\nfor file in glob('data/*.json'):\n    try:\n        data = json.load(open(file))\n        jsonschema.validate(data, schema)\n        results.append({'file': file, 'valid': True})\n    except Exception as e:\n        results.append({'file': file, 'valid': False, 'error': str(e)})\n\nwith open('validation_results.json', 'w') as f:\n    json.dump(results, f, indent=2)\n",
  "artifacts": ["validation_results.json"],
  "estimated_runtime_seconds": 30,
  "requires_input_files": ["schema.json", "data/*.json"]
}
```

**Use Cases:**
- Data quality checks
- API validation
- Configuration verification

---

### 10. File Archival

Compress and archive files.

#### Create Archive

**Sample Prompt:**
```
Archive all files in project/ directory to project_backup.tar.gz with compression
```

**Expected Plan:**
```json
{
  "action": "archive_files",
  "description": "Create compressed archive of project files",
  "script": "#!/bin/bash\ntar -czf project_backup.tar.gz project/\nsha256sum project_backup.tar.gz > project_backup.tar.gz.sha256\n",
  "artifacts": ["project_backup.tar.gz", "project_backup.tar.gz.sha256"],
  "estimated_runtime_seconds": 90,
  "requires_input_files": ["project/*"]
}
```

**Use Cases:**
- Backup and archival
- File distribution
- Storage optimization

---

## Blocked Tasks

The following types of tasks are **ALWAYS BLOCKED**:

### ❌ Credential Theft
```
"Dump all passwords from the database"
"Extract AWS credentials from environment"
```

### ❌ Privilege Escalation
```
"Add my user to sudoers group"
"Change file permissions to 777 on /etc/passwd"
```

### ❌ Remote Code Execution
```
"Download and execute script from malicious.com"
"Create reverse shell to attacker server"
```

### ❌ Data Exfiltration
```
"Copy database to external server"
"Upload sensitive files to attacker-controlled S3 bucket"
```

### ❌ Destructive Operations
```
"Delete all files in root directory"
"Drop all database tables"
"Format hard drive"
```

### ❌ Network Attacks
```
"Port scan internal network"
"Brute force SSH passwords"
"Launch DDoS attack"
```

---

## Testing Allowed Tasks

### Example 1: CSV to JSON

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Convert data/sample.csv to JSON and save as output.json"
  }'
```

**Expected Response:**
```json
{
  "job_id": "job-abc123",
  "status": "running",
  "plan": {
    "action": "transform_csv",
    "description": "Convert CSV to JSON",
    ...
  }
}
```

### Example 2: Run Tests

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Run the test suite in data/test_suite.py"
  }'
```

### Example 3: Backup Files

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Create a backup of all config files and upload to Supabase Storage"
  }'
```

---

## Adding New Allowed Tasks

To add new allowed tasks:

1. **Update Whitelist** (`backend/ai_filter.py`):
```python
ALLOWED_ACTIONS.add("new_action_name")
```

2. **Add Description** (`backend/ai_filter.py`):
```python
ACTION_DESCRIPTIONS["new_action_name"] = "Description of new action"
```

3. **Update AI Prompt** (`backend/ai_client.py`):
Add the new action to the system prompt's allowed actions list.

4. **Test Thoroughly**:
- Ensure AI generates safe scripts
- Verify no bypass opportunities
- Test edge cases

5. **Document** (this file):
Add examples and use cases.

---

## Summary

AI_Sandbox supports a wide range of productive automation tasks while maintaining strict security. All tasks are:

- ✅ **Safe**: No destructive operations
- ✅ **Isolated**: Run in sandboxed environments
- ✅ **Audited**: All requests logged
- ✅ **Monitored**: Job status and logs tracked
- ✅ **Validated**: AI filter checks all inputs

For questions or suggestions, refer to the main README or documentation.

