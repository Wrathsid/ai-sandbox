# AI Sandbox - Quick Deployment Script
# Builds Docker images and pushes to ECR

Write-Host "AI Sandbox Deployment Script" -ForegroundColor Cyan
Write-Host "============================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$REGION = "ap-southeast-1"
$STACK_NAME = "ai-sandbox"
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text)
$CLUSTER_NAME = "dev-ai-sandbox-cluster"

Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  Region: $REGION"
Write-Host "  Stack: $STACK_NAME"
Write-Host "  Account ID: $ACCOUNT_ID"
Write-Host ""

# Step 1: Build Frontend
Write-Host "Step 1: Building Frontend..." -ForegroundColor Green
Set-Location -Path "AI_Sandbox\frontend"
Write-Host "  Running npm run build..." -ForegroundColor Yellow
npm run build
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend build failed!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Frontend build completed" -ForegroundColor Green

# Step 2: Build Backend Docker Image
Write-Host ""
Write-Host "Step 2: Building Backend Docker Image..." -ForegroundColor Green
Set-Location -Path "..\backend"
Write-Host "  Building image..." -ForegroundColor Yellow
docker build -t ai-sandbox-backend:latest .
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Backend Docker build failed!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Backend Docker image built" -ForegroundColor Green

# Step 3: Build Frontend Docker Image  
Write-Host ""
Write-Host "Step 3: Building Frontend Docker Image..." -ForegroundColor Green
Set-Location -Path "..\frontend"
Write-Host "  Building image..." -ForegroundColor Yellow
docker build -t ai-sandbox-frontend:latest .
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend Docker build failed!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Frontend Docker image built" -ForegroundColor Green

# Step 4: Login to ECR
Write-Host ""
Write-Host "Step 4: Logging into ECR..." -ForegroundColor Green
Set-Location -Path ".."
$ECR_PASSWORD = (aws ecr get-login-password --region $REGION)
if ([string]::IsNullOrEmpty($ECR_PASSWORD)) {
    Write-Host "ERROR: Failed to get ECR login password!" -ForegroundColor Red
    exit 1
}
$ECR_PASSWORD | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: ECR login failed!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Logged into ECR" -ForegroundColor Green

# Step 5: Tag and Push Backend Image
Write-Host ""
Write-Host "Step 5: Pushing Backend Image to ECR..." -ForegroundColor Green
docker tag ai-sandbox-backend:latest "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-backend:latest"
docker push "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-backend:latest"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to push backend image!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Backend image pushed to ECR" -ForegroundColor Green

# Step 6: Tag and Push Frontend Image
Write-Host ""
Write-Host "Step 6: Pushing Frontend Image to ECR..." -ForegroundColor Green
docker tag ai-sandbox-frontend:latest "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest"
docker push "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to push frontend image!" -ForegroundColor Red
    exit 1
}
Write-Host "SUCCESS: Frontend image pushed to ECR" -ForegroundColor Green

# Step 7: Update Kubernetes Deployment
Write-Host ""
Write-Host "Step 7: Updating Kubernetes Deployments..." -ForegroundColor Green

# Update kubeconfig
Write-Host "  Updating kubeconfig..." -ForegroundColor Yellow
aws eks update-kubeconfig --region $REGION --name $CLUSTER_NAME 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "WARNING: Could not update kubeconfig. Skipping Kubernetes deployment." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Deployment Complete (Images Only)!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Docker images have been pushed to ECR:" -ForegroundColor Cyan
    Write-Host "  Backend: $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-backend:latest"
    Write-Host "  Frontend: $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest"
    Write-Host ""
    Write-Host "To deploy to Kubernetes manually:" -ForegroundColor Yellow
    Write-Host "  1. Update kubeconfig: aws eks update-kubeconfig --region $REGION --name $CLUSTER_NAME"
    Write-Host "  2. Restart deployments: kubectl rollout restart deployment ai-sandbox-backend ai-sandbox-frontend -n ai-sandbox"
    exit 0
}

# Restart deployments to pull new images
Write-Host "  Restarting backend deployment..." -ForegroundColor Yellow
kubectl rollout restart deployment ai-sandbox-backend -n ai-sandbox 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Backend deployment restarted" -ForegroundColor Green
}
else {
    Write-Host "WARNING: Backend deployment not found or failed to restart" -ForegroundColor Yellow
}

Write-Host "  Restarting frontend deployment..." -ForegroundColor Yellow
kubectl rollout restart deployment ai-sandbox-frontend -n ai-sandbox 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "SUCCESS: Frontend deployment restarted" -ForegroundColor Green
}
else {
    Write-Host "WARNING: Frontend deployment not found or failed to restart" -ForegroundColor Yellow
}

# Get deployment status
Write-Host ""
Write-Host "Deployment Status:" -ForegroundColor Cyan
Write-Host ""
kubectl get pods -n ai-sandbox 2>$null
kubectl get svc -n ai-sandbox 2>$null

Write-Host ""
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Check pod status: kubectl get pods -n ai-sandbox"
Write-Host "  2. Check logs: kubectl logs -f deployment/ai-sandbox-backend -n ai-sandbox"
Write-Host "  3. Access application through ALB DNS"
