# Complete End-to-End Deployment Guide

> **Context for ChatGPT:** This is the comprehensive deployment guide for the AI Sandbox project. It provides step-by-step instructions to deploy the entire infrastructure from scratch on AWS, including EKS cluster, RDS database, ALB, S3 buckets, and all Kubernetes resources. Use this when setting up the environment for the first time or after a complete shutdown.

## 📋 Services Shut Down / Deleted

This document lists all services that were shut down or deleted, and provides complete step-by-step instructions to redeploy everything from scratch.

**Deployment Target:**
- **AWS Account:** 674171865029
- **Region:** ap-southeast-1 (Singapore)
- **Stack Name:** dev-ai-sandbox

### ✅ Services Deleted (Must Be Recreated):

| Service | Status | Action Taken | Redeployment Step | Cost Savings |
|---------|--------|--------------|-------------------|-------------|
| **EKS Cluster** | ❌ DELETED | `dev-ai-sandbox-cluster` completely deleted | Step 4 | ~$72/month |
| **EKS Node Group** | ❌ DELETED | `EKSNodeGroup-2ryYxnV2Hv0j` completely deleted | Step 5 | ~$60/month |
| **Application Load Balancer** | ❌ DELETED | `dev-ai-sandbox-alb` completely deleted | Step 11 | ~$16/month |
| **EC2 Instances** | ❌ DELETED | All worker nodes terminated (via node group deletion) | Step 5 (included in node group) | ~$60/month |

### 🔴 Services Stopped (Can Be Restarted):

| Service | Status | Action Taken | Redeployment Step | Cost Savings |
|---------|--------|--------------|-------------------|-------------|
| **RDS Database** | 🔴 STOPPED | `dev-ai-sandbox-db` stopped (data preserved) | Step 2 | ~$35/month |

### Services Preserved (Low/No Cost):

- ✅ S3 Buckets (preserved): `dev-ai-sandbox-frontend-674171865029-ap-southeast-1`, `dev-ai-sandbox-artifacts-674171865029-ap-southeast-1`
- ✅ ECR Repositories (preserved): `vulnerablecodesandbox-backend`, `vulnerablecodesandbox-frontend`
- ✅ CloudFormation Stack metadata (free)
- ✅ IAM Roles and Policies (free)
- ✅ VPC and Networking (free metadata)

**Total Savings:** ~$243/month  
**Remaining Cost:** ~$2-5/month (S3 + ECR storage only)

### 📝 Summary of What Was Deleted:

1. **EKS Cluster** (`dev-ai-sandbox-cluster`)
   - Cluster control plane deleted
   - All cluster resources removed
   - **Must recreate:** Step 4 in this guide

2. **EKS Node Group** (`EKSNodeGroup-2ryYxnV2Hv0j`)
   - Node group deleted
   - All EC2 worker instances terminated
   - **Must recreate:** Step 5 in this guide

3. **Application Load Balancer** (`dev-ai-sandbox-alb`)
   - Load balancer deleted
   - Target groups and listeners deleted
   - **Must recreate:** Step 11 in this guide

4. **RDS Database** (`dev-ai-sandbox-db`)
   - Database stopped (not deleted)
   - Data preserved on disk
   - **Can restart:** Step 2 in this guide

---

## 🚀 Complete Deployment Steps

Follow these steps **in order** to redeploy everything from scratch.

### Prerequisites

Before starting, ensure you have:

1. **AWS CLI** installed and configured with appropriate credentials
   ```powershell
   aws --version
   aws configure list
   ```

2. **kubectl** installed
   ```powershell
   kubectl version --client
   ```

3. **Docker** installed and running
   ```powershell
   docker --version
   ```

4. **Required AWS Permissions:**
   - EKS cluster creation
   - EC2 instance management
   - RDS instance management
   - Load Balancer creation
   - CloudFormation stack management
   - IAM role creation
   - ECR push/pull

5. **Git Repository** cloned and ready
   ```powershell
   cd C:\Users\Siddharth\OneDrive\Desktop\Cloud_demo_1
   ```

---

## Step 1: Deploy Infrastructure with CloudFormation

**Time:** 15-20 minutes (or 5-10 minutes if stack already exists)

This creates/updates the VPC, RDS database, ECR repositories, S3 buckets, and networking infrastructure.

**Note:** The CloudFormation stack may still exist (metadata preserved). If it does, we'll update it; if not, we'll create it.

```powershell
# Navigate to AI_Sandbox directory
cd AI_Sandbox

# Check if stack exists
$STACK_EXISTS = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].StackStatus' `
  --output text `
  2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "Stack exists. Updating..." -ForegroundColor Yellow
    
    # Update existing stack
    aws cloudformation update-stack `
      --stack-name dev-ai-sandbox `
      --template-body file://cloudformation-template.yaml `
      --parameters ParameterKey=Environment,ParameterValue=dev `
                   ParameterKey=DBPassword,ParameterValue=devAiSandbox2024! `
                   ParameterKey=GeminiApiKey,ParameterValue=AIzaSyDgnP4pYq1MxsG8qGpGzF5wjJKqLmNpQr0 `
      --capabilities CAPABILITY_NAMED_IAM `
      --region ap-southeast-1
    
    # Wait for stack update
    aws cloudformation wait stack-update-complete `
      --stack-name dev-ai-sandbox `
      --region ap-southeast-1
} else {
    Write-Host "Stack does not exist. Creating..." -ForegroundColor Yellow
    
    # Create new stack
    aws cloudformation create-stack `
      --stack-name dev-ai-sandbox `
      --template-body file://cloudformation-template.yaml `
      --parameters ParameterKey=Environment,ParameterValue=dev `
                   ParameterKey=DBPassword,ParameterValue=devAiSandbox2024! `
                   ParameterKey=GeminiApiKey,ParameterValue=AIzaSyDgnP4pYq1MxsG8qGpGzF5wjJKqLmNpQr0 `
      --capabilities CAPABILITY_NAMED_IAM `
      --region ap-southeast-1
    
    # Wait for stack creation (this takes 15-20 minutes)
    aws cloudformation wait stack-create-complete `
      --stack-name dev-ai-sandbox `
      --region ap-southeast-1
}

# Verify stack status
aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].StackStatus' `
  --output text
```

**Expected Output:** `CREATE_COMPLETE` or `UPDATE_COMPLETE`

---

## Step 2: Start RDS Database

**Time:** 5-10 minutes

The RDS database was stopped but not deleted, so we just need to start it.

```powershell
# Start the RDS database
aws rds start-db-instance `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1

# Wait for database to be available
aws rds wait db-instance-available `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1

# Verify database status
aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].DBInstanceStatus' `
  --output text
```

**Expected Output:** `available`

**Get RDS Endpoint:**
```powershell
$RDS_ENDPOINT = aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].Endpoint.Address' `
  --output text

Write-Host "RDS Endpoint: $RDS_ENDPOINT"
```

---

## Step 3: Verify CloudFormation Resources

**Time:** 2 minutes

Get all necessary resource identifiers from CloudFormation outputs.

```powershell
# Get all stack outputs
aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs' `
  --output table

# Get specific values we'll need
$VPC_ID = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`VpcId`].OutputValue' `
  --output text

$SUBNET_IDS = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`PrivateSubnetIds`].OutputValue' `
  --output text

$CLUSTER_ROLE_ARN = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`EKSClusterRoleArn`].OutputValue' `
  --output text

$NODE_ROLE_ARN = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`EKSNodeRoleArn`].OutputValue' `
  --output text

Write-Host "VPC ID: $VPC_ID"
Write-Host "Subnet IDs: $SUBNET_IDS"
Write-Host "Cluster Role: $CLUSTER_ROLE_ARN"
Write-Host "Node Role: $NODE_ROLE_ARN"
```

---

## Step 4: Create EKS Cluster

**Time:** 10-15 minutes

Create the EKS cluster control plane.

```powershell
# Create EKS cluster
aws eks create-cluster `
  --name dev-ai-sandbox-cluster `
  --version 1.28 `
  --role-arn $CLUSTER_ROLE_ARN `
  --resources-vpc-config subnetIds=$SUBNET_IDS,securityGroupIds=$SECURITY_GROUP_ID,endpointPublicAccess=true,endpointPrivateAccess=false,publicAccessCidrs=0.0.0.0/0 `
  --region ap-southeast-1

# Wait for cluster to be active (takes 10-15 minutes)
aws eks wait cluster-active `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1

# Verify cluster status
aws eks describe-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1 `
  --query 'cluster.status' `
  --output text
```

**Expected Output:** `ACTIVE`

**Note:** If you get the security group ID, you can get it with:
```powershell
$SECURITY_GROUP_ID = aws ec2 describe-security-groups `
  --filters "Name=vpc-id,Values=$VPC_ID" "Name=tag:Name,Values=*ai-sandbox*eks*" `
  --query 'SecurityGroups[0].GroupId' `
  --output text
```

Or use the cluster's default security group created by CloudFormation.

---

## Step 5: Create EKS Node Group

**Time:** 5-10 minutes

Create worker nodes for the EKS cluster.

```powershell
# Get subnet IDs for node group (private subnets)
$NODE_SUBNETS = aws ec2 describe-subnets `
  --filters "Name=vpc-id,Values=$VPC_ID" "Name=tag:Name,Values=*private*" `
  --query 'Subnets[*].SubnetId' `
  --output text

# Create node group
aws eks create-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --node-role $NODE_ROLE_ARN `
  --subnets $NODE_SUBNETS `
  --instance-types t3.small `
  --scaling-config minSize=2,maxSize=4,desiredSize=2 `
  --ami-type AL2_x86_64 `
  --disk-size 20 `
  --region ap-southeast-1

# Wait for node group to be active
aws eks wait nodegroup-active `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1

# Verify node group status
aws eks describe-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1 `
  --query 'nodegroup.{Status:status,DesiredSize:scalingConfig.desiredSize}' `
  --output json
```

**Expected Output:** `{"Status": "ACTIVE", "DesiredSize": 2}`

---

## Step 6: Configure kubectl

**Time:** 1 minute

Configure kubectl to connect to your EKS cluster.

```powershell
# Update kubeconfig
aws eks update-kubeconfig `
  --region ap-southeast-1 `
  --name dev-ai-sandbox-cluster

# Verify connection
kubectl get nodes

# Verify you can see the cluster
kubectl cluster-info
```

**Expected Output:** You should see 2 nodes in `Ready` state.

---

## Step 7: Install AWS Load Balancer Controller

**Time:** 5 minutes

Install the AWS Load Balancer Controller for managing ALB from Kubernetes.

```powershell
# Create IAM service account for load balancer controller (if not exists)
# Check if the service account exists in CloudFormation stack
kubectl apply -f k8s/aws-load-balancer-controller-sa.yaml

# Install AWS Load Balancer Controller
kubectl apply -f k8s/aws-load-balancer-controller.yaml

# Wait for controller to be ready
kubectl wait --for=condition=available --timeout=300s deployment/aws-load-balancer-controller -n kube-system

# Verify installation
kubectl get deployment -n kube-system aws-load-balancer-controller
```

---

## Step 8: Build and Push Docker Images

**Time:** 5-10 minutes (depending on internet speed)

Build and push backend and frontend Docker images to ECR.

```powershell
# Get account ID and region
$ACCOUNT_ID = aws sts get-caller-identity --query Account --output text
$REGION = "ap-southeast-1"

# Login to ECR
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com

# Build and push backend image
cd backend
docker build -t vulnerablecodesandbox-backend:latest .
docker tag vulnerablecodesandbox-backend:latest ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/vulnerablecodesandbox-backend:latest
docker push ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/vulnerablecodesandbox-backend:latest
cd ..

# Build and push frontend image
cd frontend
docker build -t vulnerablecodesandbox-frontend:latest .
docker tag vulnerablecodesandbox-frontend:latest ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/vulnerablecodesandbox-frontend:latest
docker push ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/vulnerablecodesandbox-frontend:latest
cd ..
```

**Verify images were pushed:**
```powershell
aws ecr describe-images `
  --repository-name vulnerablecodesandbox-backend `
  --region ap-southeast-1 `
  --query 'imageDetails[*].imageTags' `
  --output table

aws ecr describe-images `
  --repository-name vulnerablecodesandbox-frontend `
  --region ap-southeast-1 `
  --query 'imageDetails[*].imageTags' `
  --output table
```

---

## Step 9: Update Kubernetes Configuration

**Time:** 2 minutes

Update Kubernetes configuration files with actual values from AWS.

```powershell
# Get infrastructure details
$RDS_ENDPOINT = aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].Endpoint.Address' `
  --output text

$S3_BUCKET = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`ArtifactsBucketName`].OutputValue' `
  --output text

$ACCOUNT_ID = aws sts get-caller-identity --query Account --output text

# Update config-secrets.yaml
cd k8s

# Backup original file
Copy-Item config-secrets.yaml config-secrets.yaml.backup

# Update values using sed (if available) or PowerShell
# For PowerShell:
$content = Get-Content config-secrets.yaml -Raw
$content = $content -replace 'dev-ai-sandbox-artifacts-674171865029-ap-southeast-1', $S3_BUCKET
$content = $content -replace 'dev-ai-sandbox-db\.c50cqo6iy30v\.ap-southeast-1\.rds\.amazonaws\.com', $RDS_ENDPOINT
$content = $content -replace '674171865029', $ACCOUNT_ID
Set-Content config-secrets.yaml -Value $content

# Also update backend-deployment.yaml and frontend-deployment.yaml with ECR image URIs
cd ..
```

**Update deployment files with ECR image URIs:**

Edit `k8s/backend-deployment.yaml` and `k8s/frontend-deployment.yaml` to use:
```yaml
image: ${ACCOUNT_ID}.dkr.ecr.ap-southeast-1.amazonaws.com/vulnerablecodesandbox-backend:latest
image: ${ACCOUNT_ID}.dkr.ecr.ap-southeast-1.amazonaws.com/vulnerablecodesandbox-frontend:latest
```

---

## Step 10: Deploy Kubernetes Resources

**Time:** 5-10 minutes

Deploy all Kubernetes resources to the cluster.

```powershell
# Ensure you're in the AI_Sandbox directory
cd AI_Sandbox

# Apply namespace
kubectl apply -f k8s/namespace.yaml

# Apply RBAC
kubectl apply -f k8s/rbac.yaml

# Apply network policy
kubectl apply -f k8s/networkpolicy.yaml

# Apply config and secrets
kubectl apply -f k8s/config-secrets.yaml

# Apply backend deployment
kubectl apply -f k8s/backend-deployment.yaml

# Apply frontend deployment (if separate)
# kubectl apply -f k8s/frontend-deployment.yaml

# Apply job runner template
kubectl apply -f k8s/job-runner-template.yaml

# Apply Fluent Bit for logging (optional)
kubectl apply -f k8s/fluent-bit-configmap.yaml
kubectl apply -f k8s/fluent-bit-daemonset.yaml

# Wait for deployments to be ready
kubectl wait --for=condition=available --timeout=300s deployment/ai-sandbox-backend -n ai-sandbox

# Verify all resources
kubectl get all -n ai-sandbox
kubectl get pods -n ai-sandbox
kubectl get services -n ai-sandbox
```

**Expected Output:**
- Pods should be in `Running` state
- Services should be created
- Deployments should show `AVAILABLE`

---

## Step 11: Create Application Load Balancer

**Time:** 5-10 minutes

Create an Application Load Balancer to expose the backend service.

### Option A: Using CloudFormation (if ALB is in template)

```powershell
# Update the CloudFormation stack to create ALB
aws cloudformation update-stack `
  --stack-name dev-ai-sandbox `
  --template-body file://cloudformation-template.yaml `
  --parameters ParameterKey=Environment,ParameterValue=dev `
               ParameterKey=DBPassword,ParameterValue=devAiSandbox2024! `
               ParameterKey=GeminiApiKey,ParameterValue=AIzaSyDgnP4pYq1MxsG8qGpGzF5wjJKqLmNpQr0 `
  --capabilities CAPABILITY_NAMED_IAM `
  --region ap-southeast-1

# Wait for update
aws cloudformation wait stack-update-complete `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1
```

### Option B: Manual Creation

```powershell
# Get subnet IDs (public subnets for ALB)
$PUBLIC_SUBNETS = aws ec2 describe-subnets `
  --filters "Name=vpc-id,Values=$VPC_ID" "Name=tag:Name,Values=*public*" `
  --query 'Subnets[*].SubnetId' `
  --output text

# Get security group for ALB
$ALB_SG = aws ec2 describe-security-groups `
  --filters "Name=vpc-id,Values=$VPC_ID" "Name=tag:Name,Values=*alb*" `
  --query 'SecurityGroups[0].GroupId' `
  --output text

# Create ALB
$ALB_ARN = aws elbv2 create-load-balancer `
  --name dev-ai-sandbox-alb `
  --subnets $PUBLIC_SUBNETS `
  --security-groups $ALB_SG `
  --scheme internet-facing `
  --type application `
  --ip-address-type ipv4 `
  --region ap-southeast-1 `
  --query 'LoadBalancers[0].LoadBalancerArn' `
  --output text

# Create target group
$TG_ARN = aws elbv2 create-target-group `
  --name ai-sandbox-targets `
  --protocol HTTP `
  --port 30080 `
  --vpc-id $VPC_ID `
  --target-type ip `
  --health-check-path /health `
  --health-check-protocol HTTP `
  --region ap-southeast-1 `
  --query 'TargetGroups[0].TargetGroupArn' `
  --output text

# Create listener
aws elbv2 create-listener `
  --load-balancer-arn $ALB_ARN `
  --protocol HTTP `
  --port 80 `
  --default-actions Type=forward,TargetGroupArn=$TG_ARN `
  --region ap-southeast-1

# Get ALB DNS name
$ALB_DNS = aws elbv2 describe-load-balancers `
  --load-balancer-arns $ALB_ARN `
  --region ap-southeast-1 `
  --query 'LoadBalancers[0].DNSName' `
  --output text

Write-Host "ALB DNS: $ALB_DNS"
```

**Register Kubernetes service endpoints as targets:**

```powershell
# Get service endpoints from Kubernetes
$SERVICE_ENDPOINTS = kubectl get endpoints ai-sandbox-backend-service -n ai-sandbox -o jsonpath='{.subsets[*].addresses[*].ip}'

# Register each endpoint as a target
foreach ($endpoint in $SERVICE_ENDPOINTS) {
    aws elbv2 register-targets `
      --target-group-arn $TG_ARN `
      --targets Id=$endpoint,Port=30080 `
      --region ap-southeast-1
}
```

---

## Step 12: Verify Deployment

**Time:** 5 minutes

Verify all services are running correctly.

```powershell
# 1. Check EKS cluster
aws eks describe-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1 `
  --query 'cluster.status' `
  --output text
# Expected: ACTIVE

# 2. Check node group
aws eks describe-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1 `
  --query 'nodegroup.{Status:status,DesiredSize:scalingConfig.desiredSize}' `
  --output json
# Expected: Status: ACTIVE, DesiredSize: 2

# 3. Check RDS
aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].DBInstanceStatus' `
  --output text
# Expected: available

# 4. Check ALB
aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].{Name:LoadBalancerName,State:State.Code,DNS:DNSName}" `
  --output table
# Expected: State: active

# 5. Check Kubernetes pods
kubectl get pods -n ai-sandbox
# Expected: All pods in Running state

# 6. Check Kubernetes services
kubectl get svc -n ai-sandbox
# Expected: Services created and have endpoints

# 7. Test health endpoint
$ALB_DNS = aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].DNSName" `
  --output text

curl http://$ALB_DNS/health
# Expected: {"status": "healthy", ...}
```

---

## Step 13: Deploy Frontend to S3 (Optional)

If you want to deploy the frontend as a static website to S3:

```powershell
# Build frontend
cd frontend
npm install
npm run build
cd ..

# Get S3 bucket name
$S3_BUCKET = aws cloudformation describe-stacks `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1 `
  --query 'Stacks[0].Outputs[?OutputKey==`FrontendBucketName`].OutputValue' `
  --output text

# Sync build files to S3
aws s3 sync frontend/build/ s3://$S3_BUCKET/ --region ap-southeast-1 --delete

# Set bucket policy for public read access
aws s3api put-bucket-policy `
  --bucket $S3_BUCKET `
  --policy '{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Sid": "PublicReadGetObject",
        "Effect": "Allow",
        "Principal": "*",
        "Action": "s3:GetObject",
        "Resource": "arn:aws:s3:::' + $S3_BUCKET + '/*"
      }
    ]
  }' `
  --region ap-southeast-1

# Enable static website hosting
aws s3 website s3://$S3_BUCKET/ `
  --index-document index.html `
  --error-document index.html `
  --region ap-southeast-1
```

---

## ✅ Deployment Complete Checklist

- [ ] CloudFormation stack created successfully
- [ ] RDS database started and available
- [ ] EKS cluster created and active
- [ ] EKS node group created with 2 nodes
- [ ] kubectl configured and connected
- [ ] AWS Load Balancer Controller installed
- [ ] Docker images built and pushed to ECR
- [ ] Kubernetes configuration updated with correct values
- [ ] All Kubernetes resources deployed
- [ ] Application Load Balancer created
- [ ] All services verified and healthy
- [ ] Frontend deployed to S3 (if applicable)

---

## 📊 Expected Infrastructure

After deployment, you should have:

### Compute:
- **EKS Cluster:** `dev-ai-sandbox-cluster` (1 control plane)
- **EKS Node Group:** 2x t3.small EC2 instances
- **Kubernetes Pods:** Backend and frontend services running

### Database:
- **RDS PostgreSQL:** `dev-ai-sandbox-db` (db.t3.small)
- **Status:** Available and accessible

### Networking:
- **Application Load Balancer:** `dev-ai-sandbox-alb`
- **VPC:** With public and private subnets
- **Security Groups:** Configured for EKS, RDS, and ALB

### Storage:
- **S3 Buckets:** Frontend static website, artifacts storage
- **ECR Repositories:** Backend and frontend Docker images

---

## 🧪 Testing Your Deployment

### Test Backend Health:
```powershell
$ALB_DNS = aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].DNSName" `
  --output text

curl http://$ALB_DNS/health
```

### Test API Endpoint:
```powershell
curl http://$ALB_DNS/api/v1/status/test
```

### Check Kubernetes Logs:
```powershell
kubectl logs -f deployment/ai-sandbox-backend -n ai-sandbox
```

### Check Pod Status:
```powershell
kubectl get pods -n ai-sandbox -w
```

---

## 🔧 Troubleshooting

### Issue: EKS Cluster Creation Fails
- **Check:** IAM role has proper permissions
- **Check:** Subnets and security groups are correct
- **Check:** AWS service quotas haven't been exceeded

### Issue: Pods Not Starting
- **Check:** ECR images exist and are accessible
- **Check:** Service account has proper IAM role
- **Check:** ConfigMap and Secrets are correct
- **Check:** Node group has sufficient resources

### Issue: ALB Not Routing Traffic
- **Check:** Target group has healthy targets
- **Check:** Security groups allow traffic on port 30080
- **Check:** Kubernetes service is correctly configured

### Issue: Database Connection Failed
- **Check:** RDS security group allows traffic from EKS nodes
- **Check:** Database endpoint and credentials are correct
- **Check:** Database is in `available` state

---

## 📝 Important Notes

1. **Database Password:** Default is `devAiSandbox2024!` (change for production)
2. **Region:** All resources deployed to `ap-southeast-1` (Singapore)
3. **Account ID:** Replace `674171865029` with your actual account ID if different
4. **Subnet IDs:** Will be different in your deployment - get them from CloudFormation outputs
5. **Security Groups:** Will be created by CloudFormation - use the outputs
6. **IAM Roles:** Created by CloudFormation - reference them from outputs

---

## ⏱️ Time Estimates

| Step | Estimated Time |
|------|----------------|
| CloudFormation Stack | 15-20 minutes |
| Start RDS Database | 5-10 minutes |
| Create EKS Cluster | 10-15 minutes |
| Create Node Group | 5-10 minutes |
| Build & Push Images | 5-10 minutes |
| Deploy K8s Resources | 5-10 minutes |
| Create ALB | 5-10 minutes |
| **Total** | **50-85 minutes** |

---

## 💰 Expected Monthly Costs

After full deployment:
- EKS Cluster: ~$72/month
- EC2 Instances (2x t3.small): ~$60/month
- RDS Database (db.t3.small): ~$35/month
- Application Load Balancer: ~$16/month
- Storage (S3 + ECR): ~$2/month
- **Total: ~$185/month**

---

## 🔄 Quick Shutdown Again

To shut down everything again:

```powershell
# 1. Scale down nodes
aws eks update-nodegroup-config `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --scaling-config minSize=0,maxSize=1,desiredSize=0 `
  --region ap-southeast-1

# 2. Stop RDS
aws rds stop-db-instance `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1

# 3. Delete ALB
$ALB_ARN = aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" `
  --output text
aws elbv2 delete-load-balancer --load-balancer-arn $ALB_ARN --region ap-southeast-1

# 4. Delete node group (optional)
aws eks delete-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1

# 5. Delete cluster (optional)
aws eks delete-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1
```

---

**Document Created:** 2025-11-01  
**Last Updated:** 2025-11-01

**Ready to redeploy! Follow the steps above to get everything running again.** 🚀

