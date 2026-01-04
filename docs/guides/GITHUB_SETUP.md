# GitHub Repository Setup Guide

## Step 1: Create GitHub Repository

1. Go to [GitHub](https://github.com) and sign in
2. Click the **"+"** icon in the top right corner
3. Select **"New repository"**
4. Fill in the repository details:
   - **Repository name**: `ai-sandbox` (GitHub will convert "ai sandbox" to "ai-sandbox")
   - **Description**: "AI-powered vulnerable code sandbox with cloud deployment"
   - **Visibility**: Choose Public or Private
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
5. Click **"Create repository"**

## Step 2: Connect Local Repository to GitHub

After creating the repository, GitHub will show you commands. Use these commands in your terminal:

```bash
# Add the remote repository (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/ai-sandbox.git

# Or if you prefer SSH:
git remote add origin git@github.com:YOUR_USERNAME/ai-sandbox.git
```

## Step 3: Push to GitHub

```bash
# Push your code to GitHub
git branch -M main
git push -u origin main
```

If you're using HTTPS, GitHub will prompt you for credentials. You may need to use a Personal Access Token instead of your password.

## Alternative: Using GitHub CLI

If you have GitHub CLI installed:

```bash
# Create and push in one command
gh repo create ai-sandbox --public --source=. --remote=origin --push
```

## Verify

After pushing, visit your repository on GitHub:
`https://github.com/YOUR_USERNAME/ai-sandbox`

You should see all your files there!

