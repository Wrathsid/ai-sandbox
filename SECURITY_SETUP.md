# Security Setup Guide

## 🔐 Environment Variables Configuration

This project uses environment variables to securely manage sensitive credentials. **Never commit actual credentials to git.**

## Quick Setup

### 1. Create `.env` File

```powershell
# Navigate to backend directory
cd AI_Sandbox/backend

# Copy the example file
Copy-Item .env.example .env

# Edit with your actual credentials
notepad .env
```

### 2. Get AWS Credentials

#### Option A: Create New IAM User (Recommended)

1. Go to AWS IAM Console: https://console.aws.amazon.com/iam/
2. Click **Users** → **Create user**
3. User name: `ai-sandbox-app`
4. Click **Next**
5. Select **Attach policies directly**
6. Add these policies:
   - `AmazonEC2ReadOnlyAccess`
   - `AmazonS3ReadOnlyAccess`
   - `AmazonRDSReadOnlyAccess`
7. Click **Next** → **Create user**
8. Select the user → **Security credentials** tab
9. Click **Create access key**
10. Select **Application running outside AWS**
11. **Download the credentials CSV** or copy them immediately

#### Option B: Use Existing Credentials (Temporary)

```powershell
# View your current access key ID
aws configure get aws_access_key_id

# Secret key is in credentials file
Get-Content ~/.aws/credentials
```

### 3. Update `.env` File

Edit `AI_Sandbox/backend/.env`:

```env
AWS_ACCESS_KEY_ID=AKIA...  # Your actual access key
AWS_SECRET_ACCESS_KEY=...   # Your actual secret key
AWS_DEFAULT_REGION=ap-southeast-1
```

### 4. Add Other API Keys

Get API keys from:
- **Groq**: https://console.groq.com/keys
- **Google Gemini** (optional): https://makersuite.google.com/app/apikey

## 🔄 Rotating Compromised Credentials

If credentials were exposed:

### Step 1: Deactivate Old Keys

1. Go to AWS IAM Console: https://console.aws.amazon.com/iam/
2. Click **Users** → Select your user
3. **Security credentials** tab
4. Find the compromised access key
5. Click **Actions** → **Deactivate**
6. After verification, click **Delete**

### Step 2: Create New Keys

1. Same user page → **Create access key**
2. Download/copy the new credentials
3. Update `.env` file with new keys

### Step 3: Verify New Keys

```powershell
cd AI_Sandbox/backend

# Load environment variables (PowerShell)
Get-Content .env | ForEach-Object {
    if ($_ -match '^([^=]+)=(.+)$') {
        [System.Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process')
    }
}

# Test AWS connection
aws sts get-caller-identity
```

## 🚫 What NOT to Do

- ❌ **Never** commit `.env` file to git
- ❌ **Never** hardcode credentials in source code
- ❌ **Never** share credentials in chat logs or screenshots
- ❌ **Never** commit files like:
  - `credentials`
  - `*.pem`
  - `*.key`
  - Any file containing `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY`

## ✅ Best Practices

- ✅ Use `.env` files for local development
- ✅ Use GitHub Secrets for CI/CD pipelines
- ✅ Use AWS Secrets Manager for production
- ✅ Use IAM roles when running on AWS (EC2, EKS)
- ✅ Rotate credentials regularly (every 90 days)
- ✅ Use least-privilege permissions
- ✅ Enable MFA on AWS account

## 🐳 Docker Configuration

### Local Development

```powershell
# Load .env file automatically
docker-compose --env-file ./AI_Sandbox/backend/.env up
```

### Production (Kubernetes)

Use Kubernetes Secrets:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: aws-credentials
type: Opaque
stringData:
  AWS_ACCESS_KEY_ID: AKIA...
  AWS_SECRET_ACCESS_KEY: ...
```

## 🔍 Verify Your Setup

```powershell
cd AI_Sandbox/backend

# Check .env file exists
Test-Path .env

# Verify it's gitignored
git check-ignore .env

# Start backend with environment variables
python app.py
```

## 🆘 Troubleshooting

### "AWS credentials not found"

```powershell
# Ensure .env file exists in backend directory
cd AI_Sandbox/backend
Test-Path .env

# Check file contains AWS keys
Get-Content .env | Select-String "AWS_"
```

### "Invalid AWS credentials"

```powershell
# Test credentials directly
aws configure set aws_access_key_id YOUR_KEY
aws configure set aws_secret_access_key YOUR_SECRET
aws sts get-caller-identity
```

### ".env file is being tracked by git"

```powershell
# Remove from git (keeps local file)
git rm --cached AI_Sandbox/backend/.env

# Verify .gitignore includes .env
Get-Content .gitignore | Select-String ".env"
```

## 📚 Related Resources

- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [GitHub Secrets Documentation](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/)

---

**Remember**: Security is not a one-time setup. Regularly audit your credentials and rotate them periodically.
