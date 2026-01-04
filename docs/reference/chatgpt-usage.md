# How to Use These Documents with ChatGPT

## 📚 Document Overview

All markdown files have been polished and are ready to send to ChatGPT. Here's what each file contains:

### 🎯 Primary Context Document

**`docs/guides/PROJECT_CONTEXT_FOR_CHATGPT.md`** ⭐ **START HERE**
- **Purpose:** Complete end-to-end project context
- **Use:** Send this FIRST to give ChatGPT full understanding of your project
- **Contents:**
  - Architecture overview
  - Component breakdown
  - Security vulnerabilities
  - Attack vectors
  - Cost management
  - Technology stack
  - Quick links

### 📋 Attack & Testing Documents

**`docs/security/ATTACK_PROMPTS.md`**
- **Purpose:** Ready-to-use attack prompts for API testing
- **Use:** Copy prompts directly to test the sandbox
- **Contents:**
  - Secret discovery prompts
  - API enumeration prompts
  - Authentication bypass prompts
  - Example cURL commands
  - Expected script outputs

**`docs/security/ATTACK_SCENARIOS_GUIDE.md`**
- **Purpose:** Comprehensive attack scenarios and exploitation techniques
- **Use:** Reference for multi-stage attack chains
- **Contents:**
  - S3 bucket exploitation
  - IAM privilege escalation
  - Container escape techniques
  - Network discovery
  - Database attacks
  - Attack checklists

### 🚀 Infrastructure Management Documents

**`docs/deployment/COMPLETE_DEPLOYMENT_GUIDE.md`**
- **Purpose:** Step-by-step deployment from scratch
- **Use:** When deploying or redeploying infrastructure
- **Contents:**
  - CloudFormation deployment
  - EKS cluster setup
  - RDS database configuration
  - Kubernetes resource deployment
  - Frontend S3 deployment
  - Verification steps

**`docs/operation/SHUTDOWN_GUIDE.md`**
- **Purpose:** Cost-saving shutdown procedures
- **Use:** When shutting down infrastructure to save costs
- **Contents:**
  - Quick shutdown commands
  - Cost breakdown
  - Restart instructions
  - What stays running

**`docs/operation/MANUAL_SHUTDOWN_STARTUP.md`**
- **Purpose:** Detailed manual commands for start/stop
- **Use:** For precise control over infrastructure lifecycle
- **Contents:**
  - Step-by-step shutdown commands
  - Step-by-step startup commands
  - Verification steps
  - Time estimates

### 📊 Reference Documents

**`docs/deployment/DEPLOYMENT_URLS.md`**
- **Purpose:** Quick reference for all service URLs
- **Use:** When you need to access services
- **Contents:**
  - Frontend URL
  - Backend API URL
  - AWS Console links
  - Test commands

---

## 💬 How to Use with ChatGPT

### Method 1: Start with Context (Recommended)

```
1. Send PROJECT_CONTEXT_FOR_CHATGPT.md first
2. Then ask specific questions or send other documents as needed
3. ChatGPT will have full context to help you
```

**Example:**
```
[Send PROJECT_CONTEXT_FOR_CHATGPT.md]

Then ask: "Based on the project context, help me deploy the EKS cluster"
```

### Method 2: Send Specific Document

```
1. Send the relevant document for your task
2. Ask ChatGPT to help with that specific task
```

**Examples:**
```
[Send ATTACK_PROMPTS.md]
"Generate a script to enumerate S3 buckets using these attack prompts"

[Send SHUTDOWN_GUIDE.md]
"Help me shut down the infrastructure following this guide"

[Send COMPLETE_DEPLOYMENT_GUIDE.md]
"Walk me through Step 4 of the deployment guide"
```

### Method 3: Combined Context

```
1. Send PROJECT_CONTEXT_FOR_CHATGPT.md
2. Send the specific document you need help with
3. Ask your question
```

**Example:**
```
[Send PROJECT_CONTEXT_FOR_CHATGPT.md]
[Send ATTACK_SCENARIOS_GUIDE.md]

"Based on both documents, help me execute a multi-stage attack starting with S3 enumeration"
```

---

## 🎯 Recommended ChatGPT Prompts

### For Deployment Help
```
"Based on PROJECT_CONTEXT_FOR_CHATGPT.md and COMPLETE_DEPLOYMENT_GUIDE.md, 
help me deploy the EKS cluster. I'm currently at Step 4."
```

### For Attack Testing
```
"Using ATTACK_PROMPTS.md, generate a complete attack script that:
1. Discovers all API endpoints
2. Enumerates environment variables
3. Tests authentication bypass
4. Generates a report"
```

### For Infrastructure Management
```
"Following MANUAL_SHUTDOWN_STARTUP.md, help me shut down the infrastructure.
I want to save costs but keep S3 buckets."
```

### For Security Research
```
"Based on PROJECT_CONTEXT_FOR_CHATGPT.md and ATTACK_SCENARIOS_GUIDE.md,
explain how I can exploit the weak AI filter to exfiltrate credentials."
```

### For Troubleshooting
```
"Based on PROJECT_CONTEXT_FOR_CHATGPT.md, my backend API is not responding.
Help me troubleshoot using the deployment guide."
```

---

## ✅ Quality Checklist

All documents have been reviewed and are ready for ChatGPT:

- ✅ **docs/guides/PROJECT_CONTEXT_FOR_CHATGPT.md** - Complete context document
- ✅ **docs/security/ATTACK_PROMPTS.md** - Ready-to-use attack prompts
- ✅ **docs/security/ATTACK_SCENARIOS_GUIDE.md** - Comprehensive attack scenarios
- ✅ **docs/deployment/COMPLETE_DEPLOYMENT_GUIDE.md** - Full deployment instructions
- ✅ **docs/operation/SHUTDOWN_GUIDE.md** - Cost-saving shutdown procedures
- ✅ **docs/operation/MANUAL_SHUTDOWN_STARTUP.md** - Manual start/stop commands
- ✅ **docs/deployment/DEPLOYMENT_URLS.md** - Service URLs reference

All documents include:
- ✅ Context headers for ChatGPT
- ✅ Clear structure and formatting
- ✅ Code examples and commands
- ✅ Step-by-step instructions
- ✅ Verification steps
- ✅ Important notes and warnings

---

## 🚀 Quick Start

1. **Open ChatGPT**
2. **Send:** `PROJECT_CONTEXT_FOR_CHATGPT.md`
3. **Ask:** "Help me understand this project and what I can do with it"
4. **Then:** Send specific documents as needed for your tasks

---

## 📝 Tips for Best Results

1. **Always start with context** - Send PROJECT_CONTEXT_FOR_CHATGPT.md first
2. **Be specific** - Mention which document you're referencing
3. **Include file paths** - When asking about code, mention file paths
4. **Specify AWS details** - Mention region (ap-southeast-1) and account (674171865029)
5. **Ask follow-up questions** - ChatGPT can help refine your approach

---

**All documents are ready to use with ChatGPT!** 🎉

