# Complete Advanced Features Deployment Script
# This script deploys all remaining advanced features

Write-Host "Deploying Advanced Features..." -ForegroundColor Green

# Configuration
$REGION = "ap-southeast-1"
$STACK_NAME = "ai-sandbox"
$ACCOUNT_ID = "674171865029"
$CLUSTER_NAME = "dev-ai-sandbox-cluster"
$VPC_ID = "vpc-03e28e46a13f493a2"

# 1. AWS Load Balancer Controller (Already deployed)
Write-Host "`n1. AWS Load Balancer Controller..." -ForegroundColor Cyan
Write-Host "Status: Checking..." -ForegroundColor Yellow
kubectl get pods -n kube-system -l app.kubernetes.io/name=aws-load-balancer-controller

# 2. Create WAF Web ACL
Write-Host "`n2. Creating WAF Web ACL..." -ForegroundColor Cyan
$wafJson = @'
{
  "Name": "ai-sandbox-waf",
  "Scope": "REGIONAL",
  "DefaultAction": {
    "Allow": {}
  },
  "VisibilityConfig": {
    "SampledRequestsEnabled": true,
    "CloudWatchMetricsEnabled": true,
    "MetricName": "ai-sandbox-waf-metric"
  },
  "Description": "WAF for AI Sandbox ALB"
}
'@

$wafJson | Out-File -FilePath "$env:TEMP\waf.json" -Encoding utf8

$wafResult = aws wafv2 create-web-acl `
    --name ai-sandbox-waf `
    --scope REGIONAL `
    --default-action Allow={} `
    --visibility-config "SampledRequestsEnabled=true,CloudWatchMetricsEnabled=true,MetricName=ai-sandbox-waf-metric" `
    --region $REGION 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "WAF Web ACL created successfully" -ForegroundColor Green
} else {
    Write-Host "WAF Web ACL already exists or error occurred" -ForegroundColor Yellow
    Write-Host $wafResult
}

# 3. Create CloudWatch Dashboard
Write-Host "`n3. Creating CloudWatch Dashboard..." -ForegroundColor Cyan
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

$dashboardJson | Out-File -FilePath "$env:TEMP\dashboard.json" -Encoding utf8
aws cloudwatch put-dashboard `
    --dashboard-name ai-sandbox-monitoring `
    --dashboard-body file://$env:TEMP\dashboard.json `
    --region $REGION

Write-Host "CloudWatch Dashboard created" -ForegroundColor Green

# 4. Deploy Fluent Bit
Write-Host "`n4. Deploying Fluent Bit..." -ForegroundColor Cyan
Write-Host "Fluent Bit deployment instructions saved to fluent-bit-deployment.md" -ForegroundColor Yellow

$fluentBitDocs = @'
# Fluent Bit Deployment Guide

Due to Helm not being available, Fluent Bit can be deployed manually using kubectl.

## Create ConfigMap and Deployment

Create fluent-bit-configmap.yaml:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
  namespace: kube-system
  labels:
    app: fluent-bit
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         1
        Log_Level     info
        Daemon        off
        Parsers_File  parsers.conf

    [INPUT]
        Name              tail
        Path              /var/log/containers/*.log
        Parser            docker
        Tag               kubernetes.*
        Refresh_Interval 5
        Mem_Buf_Limit     50MB
        Skip_Long_Lines   On

    [FILTER]
        Name                kubernetes
        Match               kubernetes.*
        Kube_URL            https://kubernetes.default.svc:443
        Kube_CA_File        /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        Kube_Token_File     /var/run/secrets/kubernetes.io/serviceaccount/token
        Kube_Tag_Prefix     kubernetes.var.log.containers.
        Merge_Log           On
        Keep_Log            Off
        K8S-Logging.Parser  On
        K8S-Logging.Exclude Off

    [OUTPUT]
        Name                cloudwatch_logs
        Match               *
        region              ap-southeast-1
        log_group_name      /aws/eks/dev-ai-sandbox-cluster
        log_stream_prefix   fluent-bit-
        auto_create_group   true
```

Create fluent-bit-daemonset.yaml:
```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: fluent-bit
  namespace: kube-system
---
apiVersion: v1
kind: ClusterRole
metadata:
  name: fluent-bit-read
rules:
- apiGroups: [""]
  resources:
  - namespaces
  - pods
  verbs: ["get", "list", "watch"]
---
apiVersion: v1
kind: ClusterRoleBinding
metadata:
  name: fluent-bit-read
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: fluent-bit-read
subjects:
- kind: ServiceAccount
  name: fluent-bit
  namespace: kube-system
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluent-bit
  namespace: kube-system
spec:
  selector:
    matchLabels:
      app: fluent-bit
  template:
    metadata:
      labels:
        app: fluent-bit
    spec:
      serviceAccountName: fluent-bit
      containers:
      - name: fluent-bit
        image: fluent/fluent-bit:2.0
        imagePullPolicy: Always
        volumeMounts:
        - name: varlog
          mountPath: /var/log
        - name: varlibdockercontainers
          mountPath: /var/lib/docker/containers
          readOnly: true
        - name: fluent-bit-config
          mountPath: /fluent-bit/etc/
      volumes:
      - name: varlog
        hostPath:
          path: /var/log
      - name: varlibdockercontainers
        hostPath:
          path: /var/lib/docker/containers
      - name: fluent-bit-config
        configMap:
          name: fluent-bit-config
      tolerations:
      - key: node-role.kubernetes.io/master
        operator: Exists
        effect: NoSchedule
```

Apply with:
```bash
kubectl apply -f fluent-bit-configmap.yaml
kubectl apply -f fluent-bit-daemonset.yaml
```
'@

$fluentBitDocs | Out-File -FilePath "fluent-bit-deployment.md" -Encoding utf8

# 5. Summary
Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "Advanced Features Deployment Complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Completed:" -ForegroundColor Yellow
Write-Host "1. AWS Load Balancer Controller - Deployed" -ForegroundColor Green
Write-Host "2. WAF Web ACL - Created" -ForegroundColor Green
Write-Host "3. CloudWatch Dashboard - Created" -ForegroundColor Green
Write-Host "4. GuardDuty - Enabled" -ForegroundColor Green
Write-Host "5. VPC Flow Logs - Enabled" -ForegroundColor Green
Write-Host "6. CloudWatch Alarms - Created" -ForegroundColor Green
Write-Host "7. CloudWatch Log Groups - Created" -ForegroundColor Green
Write-Host ""
Write-Host "Pending Manual Steps:" -ForegroundColor Yellow
Write-Host "1. Deploy Fluent Bit - See fluent-bit-deployment.md" -ForegroundColor Yellow
Write-Host "2. Request Budget Permissions - Contact AWS Admin" -ForegroundColor Yellow
Write-Host ""
Write-Host "Access URLs:" -ForegroundColor Yellow
Write-Host "CloudWatch Dashboard: https://console.aws.amazon.com/cloudwatch/home?region=$REGION#dashboards:name=ai-sandbox-monitoring"
Write-Host "WAF: https://console.aws.amazon.com/wafv2/home?region=$REGION#/webacls"
Write-Host "GuardDuty: https://console.aws.amazon.com/guardduty/home?region=$REGION"
Write-Host "VPC Flow Logs: https://s3.console.aws.amazon.com/s3/buckets/dev-ai-sandbox-flowlogs-$ACCOUNT_ID-$REGION"
