# GitHub Secrets Setup Guide

## ✅ What's Already Done

- ✅ ECR Repositories created successfully
- ✅ Backend: `674171865029.dkr.ecr.ap-southeast-1.amazonaws.com/ai-sandbox-backend`
- ✅ Frontend: `674171865029.dkr.ecr.ap-southeast-1.amazonaws.com/ai-sandbox-frontend`

## 📋 What You Need to Do

### Option 1: Using GitHub CLI (Recommended)

```bash
# Install GitHub CLI if not already installed
# Windows: winget install GitHub.cli
# Mac: brew install gh
# Linux: sudo apt install gh

# Login to GitHub
gh auth login

# Set secrets
gh secret set AWS_ACCESS_KEY_ID
gh secret set AWS_SECRET_ACCESS_KEY
gh secret set AWS_ACCOUNT_ID --body "674171865029"
```

### Option 2: Using GitHub Web Interface

1. Go to your repository: `https://github.com/YOUR_USERNAME/YOUR_REPO`
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add these secrets:

**Secret 1:**
- Name: `AWS_ACCESS_KEY_ID`
- Value: `[Your AWS access key ID - run: `aws configure list` to see it]`

**Secret 2:**
- Name: `AWS_SECRET_ACCESS_KEY`  
- Value: `[Your AWS secret key - stored in ~/.aws/credentials]`

**Secret 3:**
- Name: `AWS_ACCOUNT_ID`
- Value: `674171865029`

### Option 3: Quick One-Liner Script

Create a file `set-github-secrets.sh`:

```bash
#!/bin/bash
# Get AWS credentials
AWS_ACCESS_KEY_ID=$(aws configure get aws_access_key_id)
AWS_SECRET_ACCESS_KEY=$(aws configure get aws_secret_access_key)

# Set GitHub secrets
gh secret set AWS_ACCESS_KEY_ID --body "$AWS_ACCESS_KEY_ID"
gh secret set AWS_SECRET_ACCESS_KEY --body "$AWS_SECRET_ACCESS_KEY"
gh secret set AWS_ACCOUNT_ID --body "674171865029"

echo "✅ GitHub secrets configured!"
```

Run it:
```bash
chmod +x set-github-secrets.sh
./set-github-secrets.sh
```

## 🔍 Get Your AWS Credentials

```bash
# View your AWS access key ID
aws configure get aws_access_key_id

# View your AWS region
aws configure get region

# Your account ID (already known)
echo "674171865029"
```

**Note:** For security, AWS secret key is not shown by default. You can find it in:
- `C:\Users\Siddharth\.aws\credentials` (Windows)
- Or run: `aws configure list`

## ⚠️ Security Reminder

Your AWS secret key is sensitive. Never:
- ❌ Commit it to version control
- ❌ Share it in public forums
- ❌ Email it
- ✅ Store it in GitHub Secrets (encrypted)

## 🧪 Test Your Setup

After setting secrets, test with a simple workflow:

```bash
# Create a test branch
git checkout -b test-cicd

# Make a small change
echo "# Test" >> README.md

# Commit and push
git add .
git commit -m "Test CI/CD pipeline"
git push origin test-cicd

# Watch the workflow
gh run watch
```

## ✅ Verification Checklist

- [ ] AWS credentials are in GitHub Secrets
- [ ] AWS_ACCOUNT_ID is set to `674171865029`
- [ ] All three secrets are configured
- [ ] You've pushed code to trigger the pipeline

## 🚀 Next: Push Your Code

Once secrets are configured:

```bash
# Initialize git if needed
git init

# Add remote (replace with your actual repo URL)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git

# Add all files
git add .

# Commit
git commit -m "Add CI/CD pipeline"

# Push to main
git push -u origin main
```

## 📊 Monitor Your Pipeline

After pushing, view your workflows at:
- `https://github.com/YOUR_USERNAME/YOUR_REPO/actions`

Or from terminal:
```bash
gh run list
gh run watch
```

## 🆘 Troubleshooting

**"Permission denied"**
```bash
# Ensure you're logged into GitHub
gh auth login
```

**"Secret not found"**
```bash
# Verify secrets are set
gh secret list
```

**"AWS credentials invalid"**
```bash
# Test AWS CLI
aws sts get-caller-identity
```

**"ECR login failed"**
```bash
# Test ECR login
aws ecr get-login-password --region ap-southeast-1 | docker login --username AWS --password-stdin 674171865029.dkr.ecr.ap-southeast-1.amazonaws.com
```

## 📞 Need Help?

- Check logs: `gh run view --log`
- View failed jobs: `gh run list --status failure`
- Rerun failed jobs: `gh run rerun`

---

**Current Status:**
- ✅ ECR repositories: CREATED
- ✅ AWS CLI: CONFIGURED
- ✅ Account ID: 674171865029
- ⏳ GitHub Secrets: NEED CONFIGURATION (you need to do this step)
- ⏳ First Deployment: PENDING

