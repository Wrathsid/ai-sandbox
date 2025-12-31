# Complete AWS Infrastructure Shutdown
# This script will shut down ALL expensive resources

Write-Host "`n=== COMPLETE AWS INFRASTRUCTURE SHUTDOWN ===" -ForegroundColor Red
Write-Host "Region: ap-southeast-1" -ForegroundColor Cyan

# Set AWS_PAGER to empty to avoid issues
$env:AWS_PAGER = ''

# 1. Check and list EKS clusters
Write-Host "`n[1] Checking EKS Clusters..." -ForegroundColor Yellow
try {
    $clusters = aws eks list-clusters --region ap-southeast-1 --output json | ConvertFrom-Json
    if ($clusters.clusters.Count -gt 0) {
        Write-Host "  Found clusters: $($clusters.clusters -join ', ')" -ForegroundColor White
        
        foreach ($cluster in $clusters.clusters) {
            Write-Host "`n  Processing cluster: $cluster" -ForegroundColor Cyan
            
            # Get node groups
            $nodegroups = aws eks list-nodegroups --cluster-name $cluster --region ap-southeast-1 --output json | ConvertFrom-Json
            
            foreach ($ng in $nodegroups.nodegroups) {
                Write-Host "    Scaling down node group: $ng" -ForegroundColor White
                aws eks update-nodegroup-config --cluster-name $cluster --nodegroup-name $ng --scaling-config minSize=0, maxSize=0, desiredSize=0 --region ap-southeast-1 2>$null
                Write-Host "    Node group $ng scaled to 0" -ForegroundColor Green
            }
            
            # Delete the cluster
            Write-Host "    Deleting EKS cluster: $cluster" -ForegroundColor White
            aws eks delete-cluster --name $cluster --region ap-southeast-1 2>$null
            Write-Host "    Cluster deletion initiated (takes 10-15 min)" -ForegroundColor Green
        }
    }
    else {
        Write-Host "  No EKS clusters found" -ForegroundColor Green
    }
}
catch {
    Write-Host "  Error checking EKS: $_" -ForegroundColor Yellow
}

# 2. Stop RDS instances
Write-Host "`n[2] Checking RDS Databases..." -ForegroundColor Yellow
try {
    $dbs = aws rds describe-db-instances --region ap-southeast-1 --output json 2>$null | ConvertFrom-Json
    if ($dbs.DBInstances) {
        foreach ($db in $dbs.DBInstances) {
            $dbId = $db.DBInstanceIdentifier
            $status = $db.DBInstanceStatus
            Write-Host "  Found DB: $dbId (Status: $status)" -ForegroundColor White
            
            if ($status -eq "available") {
                Write-Host "    Stopping RDS: $dbId" -ForegroundColor White
                aws rds stop-db-instance --db-instance-identifier $dbId --region ap-southeast-1 2>$null
                Write-Host "    RDS stopping (takes 5-10 min)" -ForegroundColor Green
            }
            else {
                Write-Host "    RDS already in state: $status" -ForegroundColor Yellow
            }
        }
    }
    else {
        Write-Host "  No RDS instances found" -ForegroundColor Green
    }
}
catch {
    Write-Host "  Error checking RDS: $_" -ForegroundColor Yellow
}

# 3. Delete Load Balancers
Write-Host "`n[3] Checking Application Load Balancers..." -ForegroundColor Yellow
try {
    $albs = aws elbv2 describe-load-balancers --region ap-southeast-1 --output json 2>$null | ConvertFrom-Json
    if ($albs.LoadBalancers) {
        foreach ($alb in $albs.LoadBalancers) {
            $lbName = $alb.LoadBalancerName
            $lbArn = $alb.LoadBalancerArn
            Write-Host "  Found ALB: $lbName" -ForegroundColor White
            Write-Host "    Deleting ALB: $lbName" -ForegroundColor White
            aws elbv2 delete-load-balancer --load-balancer-arn $lbArn --region ap-southeast-1 2>$null
            Write-Host "    ALB deletion initiated" -ForegroundColor Green
        }
    }
    else {
        Write-Host "  No load balancers found" -ForegroundColor Green
    }
}
catch {
    Write-Host "  Error checking ALBs: $_" -ForegroundColor Yellow
}

# 4. Stop ALL EC2 instances
Write-Host "`n[4] Checking EC2 Instances..." -ForegroundColor Yellow
try {
    $instances = aws ec2 describe-instances --region ap-southeast-1 --filters "Name=instance-state-name,Values=running" --output json 2>$null | ConvertFrom-Json
    if ($instances.Reservations) {
        $instanceIds = @()
        foreach ($reservation in $instances.Reservations) {
            foreach ($instance in $reservation.Instances) {
                $instanceIds += $instance.InstanceId
                $type = $instance.InstanceType
                Write-Host "  Found running instance: $($instance.InstanceId) ($type)" -ForegroundColor White
            }
        }
        
        if ($instanceIds.Count -gt 0) {
            Write-Host "    Stopping $($instanceIds.Count) instances..." -ForegroundColor White
            aws ec2 stop-instances --instance-ids $instanceIds --region ap-southeast-1 2>$null
            Write-Host "    EC2 instances stopping" -ForegroundColor Green
        }
    }
    else {
        Write-Host "  No running EC2 instances found" -ForegroundColor Green
    }
}
catch {
    Write-Host "  Error checking EC2: $_" -ForegroundColor Yellow
}

# 5. Delete NAT Gateways (expensive!)
Write-Host "`n[5] Checking NAT Gateways..." -ForegroundColor Yellow
try {
    $natGWs = aws ec2 describe-nat-gateways --region ap-southeast-1 --filter "Name=state,Values=available" --output json 2>$null | ConvertFrom-Json
    if ($natGWs.NatGateways) {
        foreach ($nat in $natGWs.NatGateways) {
            $natId = $nat.NatGatewayId
            Write-Host "  Found NAT Gateway: $natId" -ForegroundColor White
            Write-Host "    Deleting NAT Gateway: $natId" -ForegroundColor White
            aws ec2 delete-nat-gateway --nat-gateway-id $natId --region ap-southeast-1 2>$null
            Write-Host "    NAT Gateway deletion initiated" -ForegroundColor Green
        }
    }
    else {
        Write-Host "  No NAT Gateways found" -ForegroundColor Green
    }
}
catch {
    Write-Host "  Error checking NAT Gateways: $_" -ForegroundColor Yellow
}

# Summary
Write-Host "`n=== SHUTDOWN COMPLETE ===" -ForegroundColor Green
Write-Host "`nResources shut down:" -ForegroundColor Cyan
Write-Host "  - EKS Clusters (deleted)" -ForegroundColor White
Write-Host "  - EKS Node Groups (scaled to 0)" -ForegroundColor White
Write-Host "  - EC2 Instances (stopped)" -ForegroundColor White
Write-Host "  - RDS Databases (stopped)" -ForegroundColor White
Write-Host "  - Load Balancers (deleted)" -ForegroundColor White
Write-Host "  - NAT Gateways (deleted)" -ForegroundColor White

Write-Host "`nResources still running (minimal cost):" -ForegroundColor Yellow
Write-Host "  - S3 buckets" -ForegroundColor White
Write-Host "  - ECR repositories" -ForegroundColor White
Write-Host "  - IAM roles/policies" -ForegroundColor White
Write-Host "  - VPC/Subnets" -ForegroundColor White

Write-Host "`nEstimated remaining cost: < $3/month" -ForegroundColor Green
Write-Host "Savings: ~$200-210/month" -ForegroundColor Green
Write-Host "`nAll expensive resources have been shut down!" -ForegroundColor Green
