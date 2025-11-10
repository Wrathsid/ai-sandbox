# Advanced Cloud-Native Deployment Script (PowerShell)
# This script deploys advanced AWS features for production-ready infrastructure

Write-Host "Starting Advanced Deployment..." -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Cyan

# Configuration
$REGION = "ap-southeast-1"
$STACK_NAME = "ai-sandbox"
$ACCOUNT_ID = "674171865029"
$CLUSTER_NAME = "dev-ai-sandbox"
$NAMESPACE = "ai-sandbox"

# Get VPC ID from CloudFormation
Write-Host "`nGetting VPC ID from CloudFormation..." -ForegroundColor Yellow
$VPC_ID = aws cloudformation describe-stacks `
    --stack-name $STACK_NAME `
    --region $REGION `
    --query 'Stacks[0].Outputs[?OutputKey==`VpcId`].OutputValue' `
    --output text

Write-Host "VPC ID: $VPC_ID" -ForegroundColor Green

# Get OIDC ID
Write-Host "`nGetting OIDC Provider ID..." -ForegroundColor Yellow
$OIDC_URL = aws eks describe-cluster `
    --name $CLUSTER_NAME `
    --region $REGION `
    --query 'cluster.identity.oidc.issuer' `
    --output text

$OIDC_ID = $OIDC_URL.Split('/')[-1]
Write-Host "OIDC ID: $OIDC_ID" -ForegroundColor Green

# 1. Enable GuardDuty
Write-Host "`nStep 1: Enabling GuardDuty..." -ForegroundColor Cyan
$guardDutyDetectors = aws guardduty list-detectors --region $REGION --query 'DetectorIds' --output text
if ($guardDutyDetectors) {
    Write-Host "GuardDuty already enabled" -ForegroundColor Green
} else {
    aws guardduty create-detector --enable --region $REGION
    Write-Host "GuardDuty enabled" -ForegroundColor Green
}

# 2. Enable VPC Flow Logs
Write-Host "`nStep 2: Enabling VPC Flow Logs..." -ForegroundColor Cyan
$FLOW_LOG_BUCKET = "dev-ai-sandbox-flowlogs-${ACCOUNT_ID}-${REGION}"

try {
    aws s3 ls s3://$FLOW_LOG_BUCKET --region $REGION 2>&1 | Out-Null
    Write-Host "Flow logs bucket already exists" -ForegroundColor Green
} catch {
    aws s3 mb s3://$FLOW_LOG_BUCKET --region $REGION
    Write-Host "Created flow logs bucket" -ForegroundColor Green
}

$existingFlowLogs = aws ec2 describe-flow-logs --region $REGION --filter "Name=resource-id,Values=$VPC_ID" --query 'FlowLogs' --output text
if ($existingFlowLogs) {
    Write-Host "VPC Flow Logs already enabled" -ForegroundColor Green
} else {
    aws ec2 create-flow-logs `
        --resource-type VPC `
        --resource-ids $VPC_ID `
        --traffic-type ALL `
        --log-destination-type s3 `
        --log-destination "arn:aws:s3:::$FLOW_LOG_BUCKET" `
        --region $REGION
    Write-Host "VPC Flow Logs enabled" -ForegroundColor Green
}

# 3. Create CloudWatch Log Groups
Write-Host "`nStep 3: Creating CloudWatch Log Groups..." -ForegroundColor Cyan
$LOG_GROUPS = @(
    "/aws/eks/$CLUSTER_NAME",
    "/aws/eks/$CLUSTER_NAME/containers",
    "/aws/applicationelb/dev-ai-sandbox-alb"
)

foreach ($logGroup in $LOG_GROUPS) {
    $existing = aws logs describe-log-groups --log-group-name-prefix $logGroup --region $REGION --query "logGroups[?logGroupName=='$logGroup']" --output text
    if ($existing) {
        Write-Host "Log group $logGroup already exists" -ForegroundColor Green
    } else {
        aws logs create-log-group --log-group-name $logGroup --region $REGION
        aws logs put-retention-policy --log-group-name $logGroup --retention-in-days 7 --region $REGION
        Write-Host "Created log group: $logGroup" -ForegroundColor Green
    }
}

# 4. Create CloudWatch Dashboard
Write-Host "`nStep 4: Creating CloudWatch Dashboard..." -ForegroundColor Cyan
$dashboardJson = @'
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/ApplicationELB", "RequestCount", {"stat": "Sum", "label": "Requests"}],
          ["...", "TargetResponseTime", {"stat": "Average", "label": "Response Time"}],
          ["...", "HTTPCode_Target_5XX_Count", {"stat": "Sum", "label": "5XX Errors"}],
          ["...", "HTTPCode_Target_2XX_Count", {"stat": "Sum", "label": "2XX Success"}]
        ],
        "period": 300,
        "stat": "Sum",
        "region": "ap-southeast-1",
        "title": "ALB Metrics",
        "yAxis": {
          "left": {
            "min": 0
          }
        }
      }
    },
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/RDS", "CPUUtilization", {"stat": "Average", "label": "CPU"}],
          ["...", "DatabaseConnections", {"stat": "Average", "label": "Connections"}],
          ["...", "FreeStorageSpace", {"stat": "Average", "label": "Free Storage"}]
        ],
        "period": 300,
        "stat": "Average",
        "region": "ap-southeast-1",
        "title": "RDS Metrics"
      }
    },
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["AWS/EKS", "ClusterFailedNodeCount", {"stat": "Maximum", "label": "Failed Nodes"}],
          ["...", "ClusterInServiceNodeCount", {"stat": "Maximum", "label": "In-Service Nodes"}]
        ],
        "period": 300,
        "stat": "Maximum",
        "region": "ap-southeast-1",
        "title": "EKS Cluster Metrics"
      }
    }
  ]
}
'@

$dashboardFilePath = Join-Path $env:TEMP "dashboard.json"
$dashboardJson | Out-File -FilePath $dashboardFilePath -Encoding utf8
aws cloudwatch put-dashboard `
    --dashboard-name ai-sandbox-monitoring `
    --dashboard-body file://$dashboardFilePath `
    --region $REGION

Write-Host "CloudWatch Dashboard created" -ForegroundColor Green

# 5. Create CloudWatch Alarms
Write-Host "`nStep 5: Creating CloudWatch Alarms..." -ForegroundColor Cyan

# Get ALB ARN
$ALB_ARN = aws elbv2 describe-load-balancers `
    --region $REGION `
    --query 'LoadBalancers[?LoadBalancerName==`dev-ai-sandbox-alb`].LoadBalancerArn' `
    --output text

Write-Host "ALB ARN: $ALB_ARN" -ForegroundColor Gray

# 5XX Alarm
aws cloudwatch put-metric-alarm `
    --alarm-name ai-sandbox-alb-5xx-high `
    --alarm-description "Alert when ALB 5xx errors exceed threshold" `
    --metric-name HTTPCode_Target_5XX_Count `
    --namespace AWS/ApplicationELB `
    --statistic Sum `
    --period 300 `
    --threshold 10 `
    --comparison-operator GreaterThanThreshold `
    --evaluation-periods 2 `
    --dimensions Name=LoadBalancer,Value=$ALB_ARN `
    --region $REGION 2>&1 | Out-Null

Write-Host "Created 5XX alarm" -ForegroundColor Green

# RDS Storage Alarm
aws cloudwatch put-metric-alarm `
    --alarm-name ai-sandbox-rds-storage-low `
    --alarm-description "Alert when RDS storage is low" `
    --metric-name FreeStorageSpace `
    --namespace AWS/RDS `
    --statistic Average `
    --period 300 `
    --threshold 1000000000 `
    --comparison-operator LessThanThreshold `
    --evaluation-periods 1 `
    --dimensions Name=DBInstanceIdentifier,Value=dev-ai-sandbox-db `
    --region $REGION 2>&1 | Out-Null

Write-Host "Created RDS storage alarm" -ForegroundColor Green

# 6. Create Cost Budget
Write-Host "`nStep 6: Creating Cost Budget..." -ForegroundColor Cyan
$budgetJson = @'
{
  "BudgetName": "ai-sandbox-monthly-budget",
  "BudgetLimit": {
    "Amount": "100",
    "Unit": "USD"
  },
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}
'@

$budgetFilePath = Join-Path $env:TEMP "budget.json"
$budgetJson | Out-File -FilePath $budgetFilePath -Encoding utf8

$existingBudget = aws budgets describe-budgets --account-id $ACCOUNT_ID --query "Budgets[?BudgetName=='ai-sandbox-monthly-budget']" --output text
if ($existingBudget) {
    Write-Host "Budget already exists" -ForegroundColor Green
} else {
    aws budgets create-budget `
        --account-id $ACCOUNT_ID `
        --budget file://$budgetFilePath `
        --region us-east-1
    Write-Host "Cost budget created" -ForegroundColor Green
}

Write-Host "`nAdvanced features deployment complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. View CloudWatch Dashboard: https://console.aws.amazon.com/cloudwatch/home?region=$REGION#dashboards:name=ai-sandbox-monitoring"
Write-Host "2. Check GuardDuty findings: https://console.aws.amazon.com/guardduty/home?region=$REGION"
Write-Host "3. Monitor costs: https://console.aws.amazon.com/billing/home"
Write-Host "4. View VPC Flow Logs: https://s3.console.aws.amazon.com/s3/buckets/$FLOW_LOG_BUCKET?region=$REGION"