#!/bin/bash
# Advanced Cloud-Native Deployment Script
# This script deploys advanced AWS features for production-ready infrastructure

set -e

echo "🚀 Starting Advanced Deployment..."
echo "=================================="

# Configuration
REGION="ap-southeast-1"
STACK_NAME="ai-sandbox"
ACCOUNT_ID="674171865029"
CLUSTER_NAME="dev-ai-sandbox"
NAMESPACE="ai-sandbox"

# Get VPC ID from CloudFormation
echo "📋 Getting VPC ID from CloudFormation..."
VPC_ID=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME \
  --region $REGION \
  --query 'Stacks[0].Outputs[?OutputKey==`VpcId`].OutputValue' \
  --output text)

echo "✅ VPC ID: $VPC_ID"

# Get OIDC ID
echo "📋 Getting OIDC Provider ID..."
OIDC_ID=$(aws eks describe-cluster \
  --name $CLUSTER_NAME \
  --region $REGION \
  --query 'cluster.identity.oidc.issuer' \
  --output text | cut -d '/' -f 5)

echo "✅ OIDC ID: $OIDC_ID"

# 1. Enable GuardDuty
echo ""
echo "🔒 Step 1: Enabling GuardDuty..."
if aws guardduty list-detectors --region $REGION --query 'DetectorIds' --output text | grep -q .; then
    echo "✅ GuardDuty already enabled"
else
    aws guardduty create-detector \
      --enable \
      --region $REGION
    echo "✅ GuardDuty enabled"
fi

# 2. Enable VPC Flow Logs
echo ""
echo "📊 Step 2: Enabling VPC Flow Logs..."
FLOW_LOG_BUCKET="dev-ai-sandbox-flowlogs-${ACCOUNT_ID}-${REGION}"
if aws s3 ls s3://$FLOW_LOG_BUCKET --region $REGION 2>/dev/null; then
    echo "✅ Flow logs bucket already exists"
else
    aws s3 mb s3://$FLOW_LOG_BUCKET --region $REGION
    echo "✅ Created flow logs bucket"
fi

if aws ec2 describe-flow-logs --region $REGION --filter "Name=resource-id,Values=$VPC_ID" --query 'FlowLogs' --output text | grep -q .; then
    echo "✅ VPC Flow Logs already enabled"
else
    aws ec2 create-flow-logs \
      --resource-type VPC \
      --resource-ids $VPC_ID \
      --traffic-type ALL \
      --log-destination-type s3 \
      --log-destination "arn:aws:s3:::$FLOW_LOG_BUCKET" \
      --region $REGION
    echo "✅ VPC Flow Logs enabled"
fi

# 3. Create CloudWatch Log Groups
echo ""
echo "📝 Step 3: Creating CloudWatch Log Groups..."
LOG_GROUPS=(
    "/aws/eks/$CLUSTER_NAME"
    "/aws/eks/$CLUSTER_NAME/containers"
    "/aws/applicationelb/dev-ai-sandbox-alb"
)

for log_group in "${LOG_GROUPS[@]}"; do
    if aws logs describe-log-groups --log-group-name-prefix "$log_group" --region $REGION --query 'logGroups[?logGroupName==`'"$log_group"'`]' --output text | grep -q .; then
        echo "✅ Log group $log_group already exists"
    else
        aws logs create-log-group \
          --log-group-name "$log_group" \
          --region $REGION
        aws logs put-retention-policy \
          --log-group-name "$log_group" \
          --retention-in-days 7 \
          --region $REGION
        echo "✅ Created log group: $log_group"
    fi
done

# 4. Create CloudWatch Dashboard
echo ""
echo "📈 Step 4: Creating CloudWatch Dashboard..."
cat > /tmp/dashboard.json <<EOF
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
        "region": "$REGION",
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
        "region": "$REGION",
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
        "region": "$REGION",
        "title": "EKS Cluster Metrics"
      }
    }
  ]
}
EOF

aws cloudwatch put-dashboard \
  --dashboard-name ai-sandbox-monitoring \
  --dashboard-body file:///tmp/dashboard.json \
  --region $REGION

echo "✅ CloudWatch Dashboard created"

# 5. Create CloudWatch Alarms
echo ""
echo "🔔 Step 5: Creating CloudWatch Alarms..."

# Get ALB ARN
ALB_ARN=$(aws elbv2 describe-load-balancers \
  --region $REGION \
  --query 'LoadBalancers[?LoadBalancerName==`dev-ai-sandbox-alb`].LoadBalancerArn' \
  --output text)

# 5XX Alarm
aws cloudwatch put-metric-alarm \
  --alarm-name ai-sandbox-alb-5xx-high \
  --alarm-description "Alert when ALB 5xx errors exceed threshold" \
  --metric-name HTTPCode_Target_5XX_Count \
  --namespace AWS/ApplicationELB \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=LoadBalancer,Value=$ALB_ARN \
  --region $REGION || echo "Alarm already exists"

# RDS Storage Alarm
aws cloudwatch put-metric-alarm \
  --alarm-name ai-sandbox-rds-storage-low \
  --alarm-description "Alert when RDS storage is low" \
  --metric-name FreeStorageSpace \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 1000000000 \
  --comparison-operator LessThanThreshold \
  --evaluation-periods 1 \
  --dimensions Name=DBInstanceIdentifier,Value=dev-ai-sandbox-db \
  --region $REGION || echo "Alarm already exists"

echo "✅ CloudWatch Alarms created"

# 6. Create Cost Budget
echo ""
echo "💰 Step 6: Creating Cost Budget..."
cat > /tmp/budget.json <<EOF
{
  "BudgetName": "ai-sandbox-monthly-budget",
  "BudgetLimit": {
    "Amount": "100",
    "Unit": "USD"
  },
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}
EOF

if aws budgets describe-budgets --account-id $ACCOUNT_ID --query 'Budgets[?BudgetName==`ai-sandbox-monthly-budget`]' --output text | grep -q .; then
    echo "✅ Budget already exists"
else
    aws budgets create-budget \
      --account-id $ACCOUNT_ID \
      --budget file:///tmp/budget.json \
      --region us-east-1
    echo "✅ Cost budget created"
fi

echo ""
echo "✅ Advanced features deployment complete!"
echo "=========================================="
echo ""
echo "📊 Next Steps:"
echo "1. View CloudWatch Dashboard: https://console.aws.amazon.com/cloudwatch/home?region=$REGION#dashboards:name=ai-sandbox-monitoring"
echo "2. Check GuardDuty findings: https://console.aws.amazon.com/guardduty/home?region=$REGION"
echo "3. Monitor costs: https://console.aws.amazon.com/billing/home"
echo "4. View VPC Flow Logs: https://s3.console.aws.amazon.com/s3/buckets/$FLOW_LOG_BUCKET?region=$REGION"

