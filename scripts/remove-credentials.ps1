# Script to remove exposed AWS credentials from git history
# This uses git-filter-repo to rewrite git history

# IMPORTANT: This will rewrite git history!
# Any collaborators will need to re-clone the repository after this runs.

Write-Host "🔐 AWS Credential Removal Script" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""

# Check if git-filter-repo is installed
Write-Host "Checking for git-filter-repo..." -ForegroundColor Yellow
try {
    git-filter-repo --version 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing git-filter-repo..." -ForegroundColor Yellow
        python -m pip install git-filter-repo
    }
} catch {
    Write-Host "Installing git-filter-repo..." -ForegroundColor Yellow
    python -m pip install git-filter-repo
}

Write-Host "✓ git-filter-repo is ready" -ForegroundColor Green
Write-Host ""

# Create expressions file for git-filter-repo
$expressionsFile = "credential_patterns.txt"
$patterns = @(
    "AKIAZZ56GI7C2FXHOSH6",
    "L1w8uv4QsKAIWi9S8PFAmBmtDEgYZrBkU/MvsJCj",
    "regex:AWS_ACCESS_KEY_ID=AKIA[0-9A-Z]{16}",
    "regex:AWS_SECRET_ACCESS_KEY=[A-Za-z0-9+/]{40}"
)

Write-Host "Creating credential patterns file..." -ForegroundColor Yellow
$patterns | Out-File -FilePath $expressionsFile -Encoding utf8
Write-Host "✓ Patterns file created: $expressionsFile" -ForegroundColor Green
Write-Host ""

# Show what will be removed
Write-Host "The following patterns will be removed from git history:" -ForegroundColor Yellow
$patterns | ForEach-Object {
    Write-Host "  - $_" -ForegroundColor Gray
}
Write-Host ""

# Warning
Write-Host "⚠️  WARNING ⚠️" -ForegroundColor Red
Write-Host "This operation will:" -ForegroundColor Yellow
Write-Host "  1. Rewrite the entire git history" -ForegroundColor Yellow
Write-Host "  2. Remove all instances of the exposed credentials" -ForegroundColor Yellow
Write-Host "  3. Require a FORCE PUSH to GitHub" -ForegroundColor Yellow
Write-Host "  4. Require collaborators to re-clone the repository" -ForegroundColor Yellow
Write-Host ""

# Confirmation
$confirmation = Read-Host "Do you want to proceed? (yes/no)"
if ($confirmation -ne "yes") {
    Write-Host "Operation cancelled." -ForegroundColor Red
    Remove-Item $expressionsFile -ErrorAction SilentlyContinue
    exit 0
}

Write-Host ""
Write-Host "🔧 Creating backup..." -ForegroundColor Yellow

# Create backup
$backupDir = "..\Cloud_demo_1_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
Write-Host "Backing up to: $backupDir" -ForegroundColor Gray
Copy-Item -Path . -Destination $backupDir -Recurse -Force
Write-Host "✓ Backup created" -ForegroundColor Green
Write-Host ""

# Get current branch
$currentBranch = git branch --show-current

Write-Host "🔧 Removing credentials from git history..." -ForegroundColor Yellow
Write-Host "This may take a few minutes..." -ForegroundColor Gray
Write-Host ""

# Run git-filter-repo to replace credentials with [REDACTED]
try {
    # Method 1: Try using --replace-text
    git-filter-repo --replace-text $expressionsFile --force
    
    Write-Host "✓ Git history has been rewritten!" -ForegroundColor Green
    Write-Host ""
    
    # Verify credentials are gone
    Write-Host "🔍 Verifying removal..." -ForegroundColor Yellow
    $found = git log --all --patch -S "AKIAZZ56GI7C2FXHOSH6" 2>$null
    
    if ([string]::IsNullOrEmpty($found)) {
        Write-Host "✓ Credentials successfully removed from git history!" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Some instances may still exist. Manual verification needed." -ForegroundColor Yellow
    }
    
    Write-Host ""
    Write-Host "📌 Next Steps:" -ForegroundColor Cyan
    Write-Host "1. Review the changes: git log --oneline" -ForegroundColor White
    Write-Host "2. Force push to GitHub: git push origin --force --all" -ForegroundColor White
    Write-Host "3. Also force push tags: git push origin --force --tags" -ForegroundColor White
    Write-Host "4. Rotate AWS credentials in AWS IAM Console" -ForegroundColor White
    Write-Host "5. Update .env file with new credentials" -ForegroundColor White
    Write-Host ""
    Write-Host "⚠️  Remember: After force push, collaborators must:" -ForegroundColor Yellow
    Write-Host "   git fetch origin" -ForegroundColor Gray
    Write-Host "   git reset --hard origin/$currentBranch" -ForegroundColor Gray
    Write-Host ""
    
} catch {
    Write-Host "❌ Error during credential removal:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ""
    Write-Host "You can restore from backup at: $backupDir" -ForegroundColor Yellow
    exit 1
} finally {
    # Clean up
    Remove-Item $expressionsFile -ErrorAction SilentlyContinue
}

Write-Host "✅ Credential removal complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Backup location: $backupDir" -ForegroundColor Cyan
