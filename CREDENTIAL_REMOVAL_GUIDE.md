# Manual Credential Removal Guide

## 🔐 Step-by-Step Guide to Remove Credentials from Git History

### Prerequisites
- Backup created automatically
- Git repository status checked

### Method 1: Using BFG Repo-Cleaner (Recommended - Fastest)

#### Step 1: Download BFG
```powershell
# Download BFG (Java required)
Invoke-WebRequest -Uri "https://repo1.maven.org/maven2/com/madgag/bfg/1.14.0/bfg-1.14.0.jar" -OutFile "bfg.jar"
```

#### Step 2: Create credentials file
```powershell
# Create a file with credentials to remove
@"
AKIAZZ56GI7C2FXHOSH6
L1w8uv4QsKAIWi9S8PFAmBmtDEgYZrBkU/MvsJCj
"@ | Out-File -FilePath "credentials.txt" -Encoding utf8
```

#### Step 3: Run BFG
```powershell
# Remove credentials from all history
java -jar bfg.jar --replace-text credentials.txt .git

# Clean up
git reflog expire --expire=now --all
git gc --prune=now --aggressive
```

#### Step 4: Verify and Push
```powershell
# Verify credentials are gone
git log --all --patch -S "<YOUR_ACCESS_KEY_ID>"
# Should return nothing

# Force push (CAREFUL!)
git push origin --force --all
git push origin --force --tags
```

---

### Method 2: Using git filter-branch (Built-in, Slower)

```powershell
# Remove credentials from all branches and history
git filter-branch --force --index-filter `
  "git rm --cached --ignore-unmatch -r ." `
  --prune-empty --tag-name-filter cat -- --all

# Replace credentials in all commits
git filter-branch --force --tree-filter `
  'find . -type f -exec sed -i "s/<YOUR_ACCESS_KEY_ID>/***REDACTED***/g" {} +; find . -type f -exec sed -i "s/<YOUR_SECRET_ACCESS_KEY>/***REDACTED***/g" {} +' `
  --tag-name-filter cat -- --all

# Clean up
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# Force push
git push origin --force --all
git push origin --force --tags
```

---

#### Example: Searching for Exposed Credentials

### Finding Hardcoded Credentials

```bash
# Search for AWS access keys (example pattern)
git log --all --patch -S "AKIA[EXAMPLE]"

# Search in current files
git grep "AKIA[EXAMPLE]"

# Search in all historical commits  
git grep "AKIA[EXAMPLE]" $(git rev-list --all)
```

### Removing Credentials from Git History

```bash
# Using git-filter-repo (recommended)
pip install git-filter-repo

# Remove specific secret patterns
git filter-repo --replace-text <(echo 'AKIA[EXAMPLE]==>***REDACTED***')
```

---

### Method 3: GitHub Secret Scanning Alert (Alternative)

If GitHub has already detected the credentials:

1. **Go to GitHub Repository Settings**:
   - Your repo → Settings → Security → Secret scanning alerts

2. **Review the alert** and click "Close alert"

3. **Follow GitHub's remediation steps**:
   - Revoke the exposed secret in AWS IAM
   - Generate new credentials
   - Remove history using one of the methods above

---

### Quick Manual Method (Only removes from current files, not history)

```powershell
# Commit current changes first
git add .
git commit -m "Add security setup and .env management"

# Push to remote (this doesn't remove from history!)
git push origin main
```

**⚠️ WARNING**: This only removes from current files. **History still contains credentials** until you use Method 1 or 2 above!

---

## ✅ Verification Steps

After cleaning history:

```powershell
# 1. Check git history is clean
git log --all --patch -S "AKIAZZ56GI7C2FXHOSH6" | Select-String "AKIA"
# Should return NOTHING

# 2. Check grep through all history
git grep "AKIAZZ56GI7C2FXHOSH6" $(git rev-list --all)
# Should retu nothing

# 3. Check current files
git grep "AKIAZZ56GI7C2FXHOSH6"
# Should return nothing
```

---

## 🔄 What to Do After Removal

### 1. Rotate AWS Credentials

```powershell
# Login to AWS Console
# Go to: IAM → Users → [Your User] → Security Credentials
```

Steps:
1. **Deactivate** the old access key (`AKIAZZ56GI7C2FXHOSH6`)
2. **Create** a new access key
3. **Download** the new credentials CSV
4. **Delete** the old access key

### 2. Update Local .env File

```powershell
cd AI_Sandbox/backend

# Edit .env with new credentials
notepad .env
```

Add your new credentials:
```env
AWS_ACCESS_KEY_ID=<new-access-key>
AWS_SECRET_ACCESS_KEY=<new-secret-key>
AWS_DEFAULT_REGION=ap-southeast-1
```

### 3. Test New Credentials

```powershell
# Set environment variables temporarily
$env:AWS_ACCESS_KEY_ID = "<new-access-key>"
$env:AWS_SECRET_ACCESS_KEY = "<new-secret-key>"

# Test AWS connection
aws sts get-caller-identity
```

---

## 📋 Complete Checklist

- [ ] Git history cleaned using Method 1 or 2
- [ ] Verified credentials removed from history
- [ ] Force pushed to GitHub
- [ ] Old AWS credentials deactivated in IAM
- [ ] New AWS credentials created
- [ ] `.env` file updated with new credentials
- [ ] `.env` is gitignored (verified)
- [ ] New credentials tested and working
- [ ] Backup created (automatic)
- [ ] Team notified to re-clone repository

---

## 🆘 Troubleshooting

### "Protected branch" error during force push
```powershell
# Temporarily disable branch protection on GitHub
# Settings → Branches → Edit main branch → Uncheck "Require pull request reviews"
# Push, then re-enable
```

### "Git history still shows credentials"
```powershell
# Ensure you cleaned ALL branches
git branch -a  # List all branches
# Run filter-branch on each branch
```

### "BFG doesn't work"
```powershell
# Ensure Java is installed
java -version

# If not installed, install from: https://www.oracle.com/java/technologies/downloads/
```

---

**Remember**: After force push, any collaborators must:
```bash
git fetch origin
git reset --hard origin/main
```
