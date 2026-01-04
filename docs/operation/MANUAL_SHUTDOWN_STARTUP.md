# Manual Shutdown & Startup Guide

> **Context for ChatGPT:** This document provides step-by-step manual commands for shutting down and restarting the AI Sandbox infrastructure. It includes PowerShell commands for Windows users, verification steps, and time estimates. Use this for precise control over infrastructure lifecycle.

## 🔴 SHUTDOWN STEPS (Manual)

Follow these steps in order to shut down all expensive services.

**Infrastructure Details:**
- **AWS Account:** 674171865029
- **Region:** ap-southeast-1 (Singapore)
- **Cluster:** dev-ai-sandbox-cluster
- **Node Group:** EKSNodeGroup-2ryYxnV2Hv0j
- **Database:** dev-ai-sandbox-db

---

### Step 1: Scale Down EKS Node Group (EC2 Instances)

**What this does:** Scales EC2 instances to 0, saving ~$60/month

```powershell
# Command
aws eks update-nodegroup-config `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --scaling-config minSize=0,maxSize=0,desiredSize=0 `
  --region ap-southeast-1

# Wait for completion (takes 5-10 minutes)
aws eks wait nodegroup-active `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check node group status
aws eks describe-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1 `
  --query 'nodegroup.scalingConfig.desiredSize'

# Should show: 0
```

**Saves:** ~$60/month (2x t3.small instances)

---

### Step 2: Stop RDS Database

**What this does:** Stops the database (preserves data), saving ~$35/month

```powershell
# Command
aws rds stop-db-instance `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1

# Wait for completion (takes 5-10 minutes)
aws rds wait db-instance-stopped `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check database status
aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].DBInstanceStatus'

# Should show: stopped
```

**Saves:** ~$35/month  
**Data:** Preserved (not deleted)

---

### Step 3: Delete Application Load Balancer

**What this does:** Deletes the load balancer, saving ~$16/month

```powershell
# First, get the ALB ARN
$albArn = aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" `
  --output text

# Delete the load balancer
aws elbv2 delete-load-balancer `
  --load-balancer-arn $albArn `
  --region ap-southeast-1

# Wait for deletion (takes 2-3 minutes)
# ALB deletion happens immediately but cleanup takes a few minutes
```

**Verification:**
```powershell
# Check if ALB still exists
aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerName" `
  --output text

# Should return: empty (nothing found)
```

**Saves:** ~$16/month

---

### Step 4: (Optional) Delete EKS Cluster

**What this does:** Deletes the entire EKS cluster, saving ~$72/month  
**⚠️ Warning:** This cannot be undone. You'll need to recreate it later.

```powershell
# First, ensure node group is deleted or scaled to 0
# Then delete the cluster
aws eks delete-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1

# Wait for deletion (takes 10-20 minutes)
aws eks wait cluster-deleted `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check if cluster exists
aws eks list-clusters `
  --region ap-southeast-1 `
  --query 'clusters[?contains(@, `ai-sandbox`)]'

# Should return: empty array []
```

**Saves:** ~$72/month  
**Note:** Only do this if you won't need it for weeks. Otherwise skip this step.

---

### Step 5: Verify No EC2 Instances Running

```powershell
# Check for any running EC2 instances
aws ec2 describe-instances `
  --region ap-southeast-1 `
  --filters "Name=tag:Name,Values=*ai-sandbox*" "Name=instance-state-name,Values=running" `
  --query 'Reservations[*].Instances[*].[InstanceId,State.Name,InstanceType]' `
  --output table

# Should show: No running instances
```

---

### ✅ Shutdown Complete Checklist

- [ ] EKS Node Group scaled to 0 (or deleted)
- [ ] RDS Database stopped
- [ ] Application Load Balancer deleted
- [ ] (Optional) EKS Cluster deleted
- [ ] No EC2 instances running
- [ ] Verified in AWS Console

**Total Savings:** ~$111-183/month (depending on whether EKS cluster is deleted)

**Remaining Cost:** ~$3-5/month (S3 + ECR storage)

---

## 🟢 STARTUP STEPS (Manual)

When you're ready to perform attacks, follow these steps to restart everything.

---

### Step 1: (If Deleted) Recreate EKS Cluster

**Only needed if you deleted the cluster in Step 4.**

```powershell
# If you deleted the cluster, recreate it using CloudFormation
aws cloudformation create-stack `
  --stack-name dev-ai-sandbox-eks `
  --template-body file://AI_Sandbox/cloudformation-template.yaml `
  --region ap-southeast-1 `
  --capabilities CAPABILITY_NAMED_IAM

# Wait for cluster creation (takes 10-15 minutes)
aws cloudformation wait stack-create-complete `
  --stack-name dev-ai-sandbox-eks `
  --region ap-southeast-1

# Or if you have the EKS creation command in a script:
cd AI_Sandbox
.\scripts\deploy-to-aws.sh
```

**Time:** 10-15 minutes

---

### Step 2: (If Deleted) Recreate Node Group

**Only needed if you deleted the node group completely.**

If you just scaled to 0, skip to Step 3.

```powershell
# Get cluster details first
aws eks describe-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1 `
  --query 'cluster.resourcesVpcConfig.subnetIds'

# Create node group (adjust subnet IDs and instance types)
aws eks create-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --node-role arn:aws:iam::674171865029:role/ai-sandbox-node-role `
  --subnets subnet-10-0-101-0 subnet-10-0-102-0 `
  --instance-types t3.small `
  --scaling-config minSize=2,maxSize=4,desiredSize=2 `
  --region ap-southeast-1

# Wait for node group creation
aws eks wait nodegroup-active `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1
```

**Time:** 5-10 minutes

---

### Step 3: Scale Up EKS Node Group

**If you only scaled to 0, use this to restart:**

```powershell
# Scale up node group to 2 instances
aws eks update-nodegroup-config `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --scaling-config minSize=2,maxSize=4,desiredSize=2 `
  --region ap-southeast-1

# Wait for nodes to be ready (takes 5-10 minutes)
aws eks wait nodegroup-active `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check node group status
aws eks describe-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1 `
  --query 'nodegroup.{DesiredSize:scalingConfig.desiredSize,Status:status}'

# Should show: DesiredSize: 2, Status: ACTIVE
```

**Time:** 5-10 minutes

---

### Step 4: Start RDS Database

```powershell
# Start the database
aws rds start-db-instance `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1

# Wait for database to be available (takes 5-10 minutes)
aws rds wait db-instance-available `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check database status
aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].DBInstanceStatus'

# Should show: available
```

**Time:** 5-10 minutes

---

### Step 5: Recreate Application Load Balancer

**Option A: Using CloudFormation (Recommended)**
```powershell
# If ALB is defined in CloudFormation template
aws cloudformation update-stack `
  --stack-name dev-ai-sandbox `
  --template-body file://AI_Sandbox/cloudformation-template.yaml `
  --region ap-southeast-1 `
  --capabilities CAPABILITY_NAMED_IAM

# Wait for stack update
aws cloudformation wait stack-update-complete `
  --stack-name dev-ai-sandbox `
  --region ap-southeast-1
```

**Option B: Manual Creation**
```powershell
# Create ALB
aws elbv2 create-load-balancer `
  --name dev-ai-sandbox-alb `
  --subnets subnet-10-0-1-0 subnet-10-0-2-0 `
  --security-groups sg-xxxxx `
  --region ap-southeast-1

# Create target group
aws elbv2 create-target-group `
  --name ai-sandbox-targets `
  --protocol HTTP `
  --port 30080 `
  --vpc-id vpc-031e8e0d424265908 `
  --target-type ip `
  --region ap-southeast-1

# Create listener
$albArn = (aws elbv2 describe-load-balancers --region ap-southeast-1 --query "LoadBalancers[?LoadBalancerName=='dev-ai-sandbox-alb'].LoadBalancerArn" --output text)
$tgArn = (aws elbv2 describe-target-groups --region ap-southeast-1 --query "TargetGroups[?TargetGroupName=='ai-sandbox-targets'].TargetGroupArn" --output text)

aws elbv2 create-listener `
  --load-balancer-arn $albArn `
  --protocol HTTP `
  --port 80 `
  --default-actions Type=forward,TargetGroupArn=$tgArn `
  --region ap-southeast-1
```

**Verification:**
```powershell
# Check ALB status
aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].{Name:LoadBalancerName,State:State.Code,DNS:DNSName}" `
  --output table

# Should show: State: active, DNS: xxx.elb.amazonaws.com
```

**Time:** 5-10 minutes

---

### Step 6: Deploy Kubernetes Resources

```powershell
# Configure kubectl for your cluster
aws eks update-kubeconfig `
  --region ap-southeast-1 `
  --name dev-ai-sandbox-cluster

# Verify connection
kubectl get nodes

# Deploy all Kubernetes resources
cd AI_Sandbox
kubectl apply -f k8s/

# Wait for pods to be ready
kubectl wait --for=condition=ready pod `
  --all `
  -n ai-sandbox `
  --timeout=300s
```

**Verification:**
```powershell
# Check pod status
kubectl get pods -n ai-sandbox

# Check services
kubectl get svc -n ai-sandbox

# All pods should be: Running
```

**Time:** 5-10 minutes

---

### Step 7: Verify Everything is Running

```powershell
# 1. Check EKS cluster
aws eks describe-cluster `
  --name dev-ai-sandbox-cluster `
  --region ap-southeast-1 `
  --query 'cluster.status'

# Should show: ACTIVE

# 2. Check node group
aws eks describe-nodegroup `
  --cluster-name dev-ai-sandbox-cluster `
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j `
  --region ap-southeast-1 `
  --query 'nodegroup.scalingConfig.desiredSize'

# Should show: 2

# 3. Check RDS
aws rds describe-db-instances `
  --db-instance-identifier dev-ai-sandbox-db `
  --region ap-southeast-1 `
  --query 'DBInstances[0].DBInstanceStatus'

# Should show: available

# 4. Check ALB
aws elbv2 describe-load-balancers `
  --region ap-southeast-1 `
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].State.Code" `
  --output text

# Should show: active

# 5. Check EC2 instances
aws ec2 describe-instances `
  --region ap-southeast-1 `
  --filters "Name=tag:Name,Values=*ai-sandbox*" "Name=instance-state-name,Values=running" `
  --query 'Reservations[*].Instances[*].[InstanceId,State.Name]' `
  --output table

# Should show: 2 running instances

# 6. Test API endpoint
$albUrl = (aws elbv2 describe-load-balancers --region ap-southeast-1 --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].DNSName" --output text)
curl http://$albUrl/health

# Should return: {"status": "healthy", ...}
```

---

### ✅ Startup Complete Checklist

- [ ] EKS Cluster active (or recreated)
- [ ] Node Group scaled to 2 instances (or recreated)
- [ ] RDS Database available
- [ ] Application Load Balancer active
- [ ] Kubernetes pods running
- [ ] API endpoint responding
- [ ] All services verified

**Total Startup Time:** 20-45 minutes (depending on whether cluster was deleted)

---

## 📋 Quick Reference Commands

### Shutdown (Copy-Paste)
```powershell
# 1. Scale down nodes
aws eks update-nodegroup-config --cluster-name dev-ai-sandbox-cluster --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j --scaling-config minSize=0,maxSize=0,desiredSize=0 --region ap-southeast-1

# 2. Stop RDS
aws rds stop-db-instance --db-instance-identifier dev-ai-sandbox-db --region ap-southeast-1

# 3. Delete ALB
$albArn = (aws elbv2 describe-load-balancers --region ap-southeast-1 --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $albArn --region ap-southeast-1
```

### Startup (Copy-Paste)
```powershell
# 1. Scale up nodes
aws eks update-nodegroup-config --cluster-name dev-ai-sandbox-cluster --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j --scaling-config minSize=2,maxSize=4,desiredSize=2 --region ap-southeast-1

# 2. Start RDS
aws rds start-db-instance --db-instance-identifier dev-ai-sandbox-db --region ap-southeast-1

# 3. Recreate ALB (use CloudFormation or manual steps above)

# 4. Deploy K8s resources
aws eks update-kubeconfig --region ap-southeast-1 --name dev-ai-sandbox-cluster
kubectl apply -f AI_Sandbox/k8s/
```

---

## ⏱️ Time Estimates

### Shutdown:
- Scale down nodes: **5-10 minutes**
- Stop RDS: **5-10 minutes**
- Delete ALB: **2-3 minutes**
- **Total:** ~15 minutes

### Startup:
- Scale up nodes: **5-10 minutes**
- Start RDS: **5-10 minutes**
- Recreate ALB: **5-10 minutes**
- Deploy K8s: **5-10 minutes**
- **Total:** ~20-40 minutes

---

## 💰 Cost Impact

**Before Shutdown:** ~$183/month  
**After Shutdown:** ~$3-5/month  
**Savings:** ~$180/month (98%)

---

## ⚠️ Important Notes

1. **RDS Data:** Preserved when stopped (not deleted)
2. **S3/ECR:** Keep running (minimal cost)
3. **EKS Cluster:** Cannot be stopped, only deleted (decide based on restart timeline)
4. **ALB:** Must be recreated (not just restarted)
5. **Kubernetes Resources:** Must be redeployed after restart

---

**All commands ready to copy-paste!** 🚀

