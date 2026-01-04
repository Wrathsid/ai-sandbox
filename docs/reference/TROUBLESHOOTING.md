# Troubleshooting Guide

This guide covers common issues you might encounter when deploying and using the AI Security Sandbox.

## 📋 Table of Contents

- [Deployment Issues](#deployment-issues)
- [EKS & Kubernetes Issues](#eks--kubernetes-issues)
- [Database Connection Problems](#database-connection-problems)
- [Frontend Build Errors](#frontend-build-errors)
- [Network & Security](#network--security)
- [Performance Issues](#performance-issues)

---

## Deployment Issues

### AWS CLI Authentication Fails

**Problem**: `Unable to locate credentials` or `Access Denied` errors.

**Solution**:
```bash
# Configure AWS credentials
aws configure

# Verify credentials
aws sts get-caller-identity

# Ensure you have the necessary IAM permissions
aws iam get-user
```

### CloudFormation Stack Creation Fails

**Problem**: Stack stays in `CREATE_IN_PROGRESS` or rolls back.

**Solution**:
1. Check CloudFormation events in AWS Console
2. Common causes:
   - Insufficient IAM permissions
   - Resource limits (VPC, EIP, etc.)
   - Invalid parameter values
3. Delete failed stack and retry:
   ```bash
   aws cloudformation delete-stack --stack-name ai-sandbox
   ```

### ECR Image Push Fails

**Problem**: `no basic auth credentials` or `denied: requested access to the resource is denied`.

**Solution**:
```bash
# Re-authenticate with ECR
aws ecr get-login-password --region ap-southeast-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.ap-southeast-1.amazonaws.com

# Verify repository exists
aws ecr describe-repositories --repository-names ai-sandbox-backend
```

---

## EKS & Kubernetes Issues

### kubectl Cannot Connect to Cluster

**Problem**: `The connection to the server localhost:8080 was refused`.

**Solution**:
```bash
# Update kubeconfig
aws eks update-kubeconfig --name dev-ai-sandbox-cluster --region ap-southeast-1

# Verify connection
kubectl get nodes
```

### Pods Stuck in Pending State

**Problem**: Pods not starting, stuck in `Pending`.

**Solution**:
```bash
# Check pod events
kubectl describe pod <pod-name>

# Common causes:
# 1. Insufficient node resources
kubectl get nodes
kubectl top nodes

# 2. Image pull errors
kubectl get events --sort-by='.lastTimestamp'

# 3. PVC not bound
kubectl get pvc
```

### ImagePullBackOff Error

**Problem**: `ErrImagePull` or `ImagePullBackOff` status.

**Solution**:
```bash
# Verify image exists in ECR
aws ecr describe-images --repository-name ai-sandbox-backend

# Check pod for detailed error
kubectl describe pod <pod-name>

# Verify ECR permissions on node IAM role
# Ensure nodes have `AmazonEC2ContainerRegistryReadOnly` policy
```

---

## Database Connection Problems

### Cannot Connect to RDS

**Problem**: Backend cannot connect to PostgreSQL database.

**Solution**:
1. **Check Security Group Rules**:
   ```bash
   # RDS should allow inbound from EKS node Security Group on port 5432
   aws ec2 describe-security-groups --group-ids <rds-sg-id>
   ```

2. **Verify Connection String**:
   - Check secrets/configmap in Kubernetes
   - Ensure hostname, port, database name are correct

3. **Test Connection from Pod**:
   ```bash
   kubectl exec -it <backend-pod> -- psql -h <rds-endpoint> -U postgres -d ai_sandbox
   ```

### Database Migrations Fail

**Problem**: Migration scripts fail or schema is outdated.

**Solution**:
```bash
# Run migrations manually
kubectl exec -it <backend-pod> -- python migrate.py

# Reset database (WARNING: deletes all data)
kubectl exec -it <backend-pod> -- python reset_db.py
```

---

## Frontend Build Errors

### npm install Fails

**Problem**: Dependency installation errors.

**Solution**:
```bash
cd AI_Sandbox/frontend

# Clear cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Build Fails with Memory Error

**Problem**: `JavaScript heap out of memory`.

**Solution**:
```bash
# Increase Node memory limit
export NODE_OPTIONS="--max-old-space-size=4096"
npm run build
```

### S3 Static Website Not Accessible

**Problem**: 403 Forbidden or website not loading.

**Solution**:
1. **Check S3 Bucket Policy**:
   - Ensure bucket allows public read access
   - Verify bucket policy is correctly applied

2. **Verify Static Website Hosting**:
   ```bash
   aws s3api get-bucket-website --bucket <bucket-name>
   ```

3. **Check index.html exists**:
   ```bash
   aws s3 ls s3://<bucket-name>/
   ```

---

## Network & Security

### ALB Health Checks Failing

**Problem**: ALB shows unhealthy targets.

**Solution**:
```bash
# Check backend pod health endpoint
kubectl exec -it <backend-pod> -- curl localhost:5000/health

# Verify ALB target group settings
aws elbv2 describe-target-health --target-group-arn <tg-arn>

# Check Security Group allows ALB -> EKS Node Port 30080
```

### GuardDuty Not Detecting Threats

**Problem**: Expected security findings not appearing.

**Solution**:
1. Verify GuardDuty is enabled:
   ```bash
   aws guardduty list-detectors
   aws guardduty get-detector --detector-id <detector-id>
   ```

2. Note: GuardDuty findings may take 15-60 minutes to appear
3. Check CloudTrail is enabled for API activity logging

### VPC Flow Logs Not Working

**Problem**: No logs appearing in S3.

**Solution**:
```bash
# Verify flow log is active
aws ec2 describe-flow-logs

# Check S3 bucket permissions
# Flow log role needs PutObject permission to bucket
```

---

## Performance Issues

### Slow Scan Performance

**Problem**: Security scans taking too long.

**Solution**:
1. **Reduce scan intensity** - Use "Low" instead of "High"
2. **Check EKS node resources**:
   ```bash
   kubectl top nodes
   kubectl top pods
   ```
3. **Scale up node group** if needed

### High AWS Costs

**Problem**: Unexpected billing.

**Solution**:
1. **Check running resources**:
   ```bash
   # Running EC2 instances
   aws ec2 describe-instances --filters "Name=instance-state-name,Values=running"
   
   # NAT Gateways (expensive!)
   aws ec2 describe-nat-gateways
   
   # Load Balancers
   aws elbv2 describe-load-balancers
   ```

2. **Shut down when not in use**:
   - Follow [`docs/ops/shutdown-guide.md`](../ops/shutdown-guide.md)

3. **Use Cost Explorer** in AWS Console to identify expensive resources

---

## Still Having Issues?

If your problem isn't covered here:

1. **Check AWS Console**:
   - CloudWatch Logs for detailed error messages
   - CloudTrail for API call history
   - GuardDuty for security findings

2. **Enable Debug Logging**:
   - Set `LOG_LEVEL=DEBUG` in backend configmap
   - Check pod logs: `kubectl logs <pod-name>`

3. **Open an Issue**:
   - Use the [Bug Report Template](/.github/ISSUE_TEMPLATE/bug_report.md)
   - Include environment details and error messages

4. **Review Documentation**:
   - [Deployment Guide](../setup/deployment-guide.md)
   - [Security Setup](../setup/security-setup.md)
   - [Project Context](project-context.md)
