
$envFile = "c:\Users\Siddharth\OneDrive\Desktop\Cloud_demo_1\AI_Sandbox\.env"

Write-Host "AWS Credential Setup" -ForeColor Cyan
Write-Host "--------------------"

$accessKey = Read-Host "Enter your AWS Access Key ID"
$secretKey = Read-Host "Enter your AWS Secret Access Key"
$region = Read-Host "Enter your AWS Region [default: ap-southeast-1]"

if ([string]::IsNullOrWhiteSpace($region)) {
    $region = "ap-southeast-1"
}

$content = Get-Content $envFile -Raw
$newConfig = @"

# AWS Configuration
AWS_ACCESS_KEY_ID=$accessKey
AWS_SECRET_ACCESS_KEY=$secretKey
AWS_DEFAULT_REGION=$region
"@

if ($content -match "AWS_ACCESS_KEY_ID") {
    Write-Warning "AWS keys already exist in .env. Please remove them manually if you want to update."
} else {
    Add-Content -Path $envFile -Value $newConfig
    Write-Host "Credentials added to .env successfully!" -ForeColor Green
}

Write-Host "Restarting backend..."
Stop-Process -Name "python" -ErrorAction SilentlyContinue
Start-Process "python" -ArgumentList "app.py" -WorkingDirectory "c:\Users\Siddharth\OneDrive\Desktop\Cloud_demo_1\AI_Sandbox\backend"
