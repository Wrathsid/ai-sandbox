# Shutdown AWS Infrastructure Guide

> **Context for ChatGPT:** This guide provides cost-saving shutdown procedures for the AI Sandbox AWS infrastructure. It includes commands to stop/delete expensive services (EKS, RDS, ALB) while preserving data in S3/ECR. Use this when the sandbox is not actively being used.

## ⚠️ Budget Alert - Shutting Down Services

To save costs, here's what to shut down and estimated savings.

**Current Infrastructure:**
- **AWS Account:** 674171865029
- **Region:** ap-southeast-1 (Singapore)
- **Cluster:** dev-ai-sandbox-cluster
- **Database:** dev-ai-sandbox-db

---

## 💰 Currently Running (Expensive Services)

| Service | Status | Estimated Cost/Day |
|---------|--------|-------------------|
| **EKS Cluster** | Running | $0.10/hour = **$2.40/day** |
| **EKS Node Group** (2x EC2) | Running | $0.05/hour/node = **$2.40/day** |
| **Application Load Balancer** | Active | $0.0225/hour = **$0.54/day** |
| **RDS Database** (db.t3.small) | Available | $0.048/hour = **$1.15/day** |
| **Data Transfer** | Variable | ~$0.50/day |
| **Total Daily Cost** | | **~$6-7/day** |

**Monthly:** ~$180-210/month

---

## 🛑 Quick Shutdown Commands

### Option 1: Stop Everything (Recommended)

```powershell
# Run the shutdown script
.\shutdown-infrastructure.ps1
```

### Option 2: Manual Shutdown

#### 1. Stop RDS Database
```bash
aws rds stop-db-instance \
  --db-instance-identifier dev-ai-sandbox-db \
  --region ap-southeast-1
```
**Saves:** ~$1.15/day
**Time:** 5-10 minutes

#### 2. Scale Down EKS Node Group to 0
```bash
aws eks update-nodegroup-config \
  --cluster-name dev-ai-sandbox-cluster \
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j \
  --scaling-config minSize=0,maxSize=0,desiredSize=0 \
  --region ap-southeast-1
```
**Saves:** ~$2.40/day (per instance)
**Time:** 5-10 minutes

#### 3. Delete Application Load Balancer
```bash
# Get ALB ARN first
ALB_ARN=$(aws elbv2 describe-load-balancers \
  --region ap-southeast-1 \
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" \
  --output text)

# Delete ALB
aws elbv2 delete-load-balancer \
  --load-balancer-arn $ALB_ARN \
  --region ap-southeast-1
```
**Saves:** ~$0.54/day
**Time:** 2-3 minutes

#### 4. Delete EKS Cluster (Optional - Most Expensive)
```bash
aws eks delete-cluster \
  --name dev-ai-sandbox-cluster \
  --region ap-southeast-1
```
**Saves:** ~$2.40/day
**Time:** 10-20 minutes
**Warning:** Cannot be undone easily - must redeploy

---

## ✅ What Stays Running (Low Cost)

These services have minimal/no cost:

- ✅ **S3 Buckets** - Only pay for storage (~$0.023/GB/month)
  - `dev-ai-sandbox-frontend-...` (~50MB = $0.001/month)
  - `dev-ai-sandbox-artifacts-...` (~100MB = $0.002/month)
  - `dev-ai-sandbox-flowlogs-...` (~500MB = $0.012/month)

- ✅ **ECR Repositories** - Only pay for storage (~$0.10/GB/month)
  - Container images (~500MB = $0.05/month)

- ✅ **IAM Roles/Policies** - FREE

- ✅ **CloudFormation Stack** - FREE

- ✅ **GuardDuty** - FREE tier (first 50GB events/month)

- ✅ **CloudTrail** - First 90 days FREE, then ~$2/100K events

**Total Remaining Cost:** < $5/month

---

## 🚀 How to Restart Later

### Quick Restart Steps:

1. **Start RDS:**
```bash
aws rds start-db-instance \
  --db-instance-identifier dev-ai-sandbox-db \
  --region ap-southeast-1
```

2. **Scale Up Node Group:**
```bash
aws eks update-nodegroup-config \
  --cluster-name dev-ai-sandbox-cluster \
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j \
  --scaling-config minSize=2,maxSize=4,desiredSize=2 \
  --region ap-southeast-1
```

3. **If ALB was deleted, redeploy:**
```bash
# Use your CloudFormation template
aws cloudformation update-stack \
  --stack-name dev-ai-sandbox \
  --template-body file://cloudformation-template.yaml \
  --region ap-southeast-1
```

4. **Redeploy EKS resources:**
```bash
kubectl apply -f k8s/
```

---

## 📊 Cost Breakdown

### Current Running Costs:
- **EKS Control Plane:** $72/month
- **EC2 Node Instances (2x):** $72/month (at t3.medium)
- **Application Load Balancer:** $16/month
- **RDS Database (db.t3.small):** $35/month
- **Data Transfer:** ~$15/month
- **Storage (S3 + ECR):** ~$1/month
- **Total:** ~$211/month

### After Shutdown:
- **Storage Only:** ~$3/month
- **Savings:** ~$208/month (~99%)

---

## ⚡ Recommended Shutdown Strategy

**Option A: Complete Shutdown (Maximum Savings)**
- Delete EKS cluster
- Delete ALB
- Stop RDS
- Keep S3/ECR
- **Savings:** 99%
- **Restart time:** 30-45 minutes

**Option B: Suspend (Quick Restart)**
- Scale node group to 0
- Delete ALB
- Stop RDS
- Keep EKS cluster
- **Savings:** 80%
- **Restart time:** 10-15 minutes

**Option C: Minimal (Recommended)**
- Scale node group to 0 (saves most)
- Stop RDS
- Keep ALB (cheap)
- Keep EKS cluster
- **Savings:** 75%
- **Restart time:** 5-10 minutes

---

## 🎯 Recommended: Option C

**Commands:**
```bash
# 1. Scale down nodes (biggest savings)
aws eks update-nodegroup-config \
  --cluster-name dev-ai-sandbox-cluster \
  --nodegroup-name EKSNodeGroup-2ryYxnV2Hv0j \
  --scaling-config minSize=0,maxSize=0,desiredSize=0 \
  --region ap-southeast-1

# 2. Stop RDS
aws rds stop-db-instance \
  --db-instance-identifier dev-ai-sandbox-db \
  --region ap-southeast-1

# 3. Delete ALB
ALB_ARN=$(aws elbv2 describe-load-balancers \
  --region ap-southeast-1 \
  --query "LoadBalancers[?contains(LoadBalancerName, 'ai-sandbox')].LoadBalancerArn" \
  --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $ALB_ARN --region ap-southeast-1
```

**Cost after:** ~$50/month (EKS control plane only)  
**Savings:** ~$160/month (75%)  
**Restart:** 5-10 minutes

---

## ⚠️ Important Notes

1. **EKS Control Plane** ($72/month) - Cannot be stopped, only deleted
   - Decision: Keep it if you'll restart within days, delete if shutting down for weeks

2. **RDS** - Can be stopped (not deleted)
   - Data is preserved
   - Takes 5-10 minutes to start

3. **S3/ECR** - Keep running (minimal cost)
   - Your data and images stay available

4. **CloudFormation** - Keep stack (free)
   - Makes restart easier

---

## 📝 Quick Checklist

- [ ] Scale EKS node group to 0 instances
- [ ] Stop RDS database
- [ ] Delete Application Load Balancer
- [ ] (Optional) Delete EKS cluster if not using for weeks
- [ ] Verify no running EC2 instances
- [ ] Check AWS Cost Explorer for confirmation

---

**Estimated Savings: $160-200/month**  
**Restart Time: 5-45 minutes depending on option**

Run `.\shutdown-infrastructure.ps1` for automated shutdown!

