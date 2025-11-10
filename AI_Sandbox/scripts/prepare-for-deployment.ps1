# AI Sandbox - Pre-Deployment Preparation Script (PowerShell)
# Run this while waiting for CloudFormation stack to deploy

param(
    [string]$Environment = "dev",
    [string]$AwsRegion = "us-east-1"
)

Write-Host "🚀 AI Sandbox - Pre-Deployment Preparation" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Get AWS Account ID
try {
    $accountId = aws sts get-caller-identity --query Account --output text
    Write-Host "Environment: $Environment" -ForegroundColor Green
    Write-Host "AWS Region: $AwsRegion" -ForegroundColor Green
    Write-Host "Account ID: $accountId" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ AWS CLI not configured. Please run 'aws configure' first." -ForegroundColor Red
    exit 1
}

# Step 1: Check Docker
Write-Host "📦 Step 1: Checking Docker..." -ForegroundColor Yellow
try {
    docker ps | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
    $dockerRunning = $true
} catch {
    Write-Host "❌ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    Write-Host "   You can still continue with other preparations." -ForegroundColor Yellow
    $dockerRunning = $false
}
Write-Host ""

# Step 2: Build Docker images locally (if Docker is running)
if ($dockerRunning) {
    Write-Host "🏗️  Step 2: Building Docker images..." -ForegroundColor Yellow
    
    Write-Host "Building backend image..." -ForegroundColor Cyan
    Set-Location backend
    docker build -t ai-sandbox-backend:latest .
    docker tag ai-sandbox-backend:latest "${accountId}.dkr.ecr.${AwsRegion}.amazonaws.com/vulnerablecodesandbox-backend:latest"
    Set-Location ..
    
    Write-Host "Building frontend image..." -ForegroundColor Cyan
    Set-Location frontend
    docker build -t ai-sandbox-frontend:latest .
    docker tag ai-sandbox-frontend:latest "${accountId}.dkr.ecr.${AwsRegion}.amazonaws.com/vulnerablecodesandbox-frontend:latest"
    Set-Location ..
    
    Write-Host "✅ Docker images built successfully" -ForegroundColor Green
} else {
    Write-Host "⏭️  Step 2: Skipping Docker build (Docker not running)" -ForegroundColor Yellow
}
Write-Host ""

# Step 3: Update Kubernetes manifests
Write-Host "📝 Step 3: Preparing Kubernetes manifests..." -ForegroundColor Yellow
Set-Location k8s

# Backup original files
Copy-Item config-secrets.yaml config-secrets.yaml.bak -ErrorAction SilentlyContinue
Copy-Item backend-deployment.yaml backend-deployment.yaml.bak -ErrorAction SilentlyContinue

# Update ACCOUNT_ID placeholder
(Get-Content config-secrets.yaml) -replace 'ACCOUNT_ID', $accountId | Set-Content config-secrets.yaml
(Get-Content backend-deployment.yaml) -replace 'ACCOUNT_ID', $accountId | Set-Content backend-deployment.yaml

# Update REGION placeholder
(Get-Content backend-deployment.yaml) -replace 'REGION', $AwsRegion | Set-Content backend-deployment.yaml

# Update role ARN in config-secrets.yaml
(Get-Content config-secrets.yaml) -replace 'arn:aws:iam::ACCOUNT_ID:role', "arn:aws:iam::$accountId:role" | Set-Content config-secrets.yaml

Set-Location ..
Write-Host "✅ Kubernetes manifests prepared" -ForegroundColor Green
Write-Host ""

# Step 4: Check kubectl
Write-Host "🔧 Step 4: Checking kubectl..." -ForegroundColor Yellow
if (Get-Command kubectl -ErrorAction SilentlyContinue) {
    Write-Host "✅ kubectl is installed" -ForegroundColor Green
    kubectl version --client
} else {
    Write-Host "❌ kubectl not found. Please install kubectl." -ForegroundColor Red
    Write-Host "   Visit: https://kubernetes.io/docs/tasks/tools/" -ForegroundColor Yellow
}
Write-Host ""

# Step 5: Check CloudFormation stack status
Write-Host "☁️  Step 5: Checking CloudFormation stack..." -ForegroundColor Yellow
try {
    $status = aws cloudformation describe-stacks --stack-name "${Environment}-ai-sandbox" --query 'Stacks[0].StackStatus' --output text
    Write-Host "Stack status: $status" -ForegroundColor Cyan
    
    if ($status -eq "CREATE_COMPLETE") {
        Write-Host "✅ Stack is ready!" -ForegroundColor Green
    } elseif ($status -eq "CREATE_IN_PROGRESS") {
        Write-Host "⏳ Stack is still deploying..." -ForegroundColor Yellow
    } else {
        Write-Host "⚠️  Stack status: $status" -ForegroundColor Yellow
    }
} catch {
    Write-Host "❌ Stack not found or not yet created" -ForegroundColor Red
}
Write-Host ""

# Step 6: Display next steps
Write-Host "📋 Next Steps:" -ForegroundColor Cyan
Write-Host "==============" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Wait for CloudFormation stack to complete (if not done)" -ForegroundColor White
Write-Host "   Check status: aws cloudformation describe-stacks --stack-name ${Environment}-ai-sandbox" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Configure kubectl for EKS:" -ForegroundColor White
Write-Host "   aws eks update-kubeconfig --region $AwsRegion --name ${Environment}-ai-sandbox-cluster" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Login to ECR:" -ForegroundColor White
Write-Host "   aws ecr get-login-password --region $AwsRegion | docker login --username AWS --password-stdin ${accountId}.dkr.ecr.${AwsRegion}.amazonaws.com" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Push Docker images to ECR:" -ForegroundColor White
Write-Host "   docker push ${accountId}.dkr.ecr.${AwsRegion}.amazonaws.com/vulnerablecodesandbox-backend:latest" -ForegroundColor Gray
Write-Host "   docker push ${accountId}.dkr.ecr.${AwsRegion}.amazonaws.com/vulnerablecodesandbox-frontend:latest" -ForegroundColor Gray
Write-Host ""
Write-Host "5. Deploy to Kubernetes:" -ForegroundColor White
Write-Host "   kubectl apply -f k8s/config-secrets.yaml" -ForegroundColor Gray
Write-Host "   kubectl apply -f k8s/backend-deployment.yaml" -ForegroundColor Gray
Write-Host "   kubectl apply -f k8s/frontend-deployment.yaml" -ForegroundColor Gray
Write-Host ""
Write-Host "6. Check deployment status:" -ForegroundColor White
Write-Host "   kubectl get pods -n ai-sandbox" -ForegroundColor Gray
Write-Host "   kubectl get services -n ai-sandbox" -ForegroundColor Gray
Write-Host ""
Write-Host "✅ Preparation complete!" -ForegroundColor Green
Write-Host ""
Write-Host "💡 Tip: Check your CloudFormation stack status regularly" -ForegroundColor Cyan

