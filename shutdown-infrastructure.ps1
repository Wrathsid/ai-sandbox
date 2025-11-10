# Shutdown AWS Infrastructure Script
# This script will shut down expensive resources to save costs

Write-Host "`n=== AWS Infrastructure Shutdown ===" -ForegroundColor Yellow
Write-Host "This will stop/delete expensive resources!" -ForegroundColor Red
Write-Host "`nResources to be shut down:" -ForegroundColor Cyan
Write-Host "  1. EKS Cluster (expensive!)" -ForegroundColor White
Write-Host "  2. EKS Node Group (EC2 instances)" -ForegroundColor White
Write-Host "  3. Application Load Balancer" -ForegroundColor White
Write-Host "  4. RDS Database (will be stopped, not deleted)" -ForegroundColor White
Write-Host "`nS3 buckets and ECR will remain (minimal cost)" -ForegroundColor Green

$confirm = Read-Host "`nType 'SHUTDOWN' to confirm"
if ($confirm -ne "SHUTDOWN") {
    Write-Host "Shutdown cancelled." -ForegroundColor Yellow
    exit
}

$region = "ap-southeast-1"

Write-Host "`n[1/4] Stopping RDS Database..." -ForegroundColor Yellow
aws rds stop-db-instance --db-instance-identifier dev-ai-sandbox-db --region $region 2>&1 | Out-Null
Write-Host "  ✓ RDS database stopping (takes 5-10 minutes)" -ForegroundColor Green

Write-Host "`n[2/4] Scaling down EKS Node Group to 0..." -ForegroundColor Yellow
aws eks update-nodegroup-config --cluster-name dev-ai-sandbox-cluster --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j --scaling-config minSize=0,maxSize=0,desiredSize=0 --region $region 2>&1 | Out-Null
Write-Host "  ✓ Node group scaling to 0 instances" -ForegroundColor Green

Write-Host "`n[3/4] Deleting Application Load Balancer..." -ForegroundColor Yellow
$albArn = (aws elbv2 describe-load-balancers --region $region --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" --output text)
if ($albArn) {
    # Delete ALB
    aws elbv2 delete-load-balancer --load-balancer-arn $albArn --region $region 2>&1 | Out-Null
    Write-Host "  ✓ Load balancer deletion initiated" -ForegroundColor Green
}

Write-Host "`n[4/4] Deleting EKS Cluster (THIS IS EXPENSIVE)..." -ForegroundColor Yellow
Write-Host "  ⚠️  This will take 10-20 minutes and cannot be undone!" -ForegroundColor Red
$deleteCluster = Read-Host "  Delete EKS cluster? (yes/no)"
if ($deleteCluster -eq "yes") {
    aws eks delete-cluster --name dev-ai-sandbox-cluster --region $region 2>&1 | Out-Null
    Write-Host "  ✓ EKS cluster deletion initiated" -ForegroundColor Green
} else {
    Write-Host "  ⊘ EKS cluster deletion skipped (still running)" -ForegroundColor Yellow
}

Write-Host "`n=== Shutdown Complete ===" -ForegroundColor Green
Write-Host "`nRemaining resources (low cost):" -ForegroundColor Cyan
Write-Host "  • S3 buckets (minimal storage cost)" -ForegroundColor White
Write-Host "  • ECR repositories (minimal storage cost)" -ForegroundColor White
Write-Host "  • IAM roles and policies (free)" -ForegroundColor White
Write-Host "  • CloudFormation stack (free)" -ForegroundColor White
Write-Host "  • GuardDuty (free tier or minimal)" -ForegroundColor White
Write-Host "  • CloudTrail (minimal storage)" -ForegroundColor White

Write-Host "`nEstimated remaining cost: < $5/month" -ForegroundColor Green
Write-Host "`nTo restart later, see: restart-infrastructure.md" -ForegroundColor Yellow

