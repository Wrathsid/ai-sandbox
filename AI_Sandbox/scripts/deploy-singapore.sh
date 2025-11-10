#!/bin/bash

# AI Sandbox - Singapore Deployment Script
# Deploys to ap-southeast-1 region

set -e

echo "🚀 AI Sandbox - Singapore Deployment"
echo "===================================="
echo ""

# Configuration
ENVIRONMENT="dev"
AWS_REGION="ap-southeast-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

echo "Environment: $ENVIRONMENT"
echo "AWS Region: $AWS_REGION"
echo "Account ID: $ACCOUNT_ID"
echo ""

# Step 1: Check CloudFormation status
echo "☁️  Checking CloudFormation stack status..."
STATUS=$(aws cloudformation describe-stacks --stack-name ${ENVIRONMENT}-ai-sandbox --region ${AWS_REGION} --query 'Stacks[0].StackStatus' --output text)
echo "Stack status: $STATUS"

if [ "$STATUS" != "CREATE_COMPLETE" ]; then
    echo "⏳ Waiting for CloudFormation stack to complete..."
    aws cloudformation wait stack-create-complete --stack-name ${ENVIRONMENT}-ai-sandbox --region ${AWS_REGION}
    echo "✅ CloudFormation stack completed!"
else
    echo "✅ CloudFormation stack is ready!"
fi
echo ""

# Step 2: Configure kubectl for EKS
echo "🔧 Configuring kubectl for EKS cluster..."
aws eks update-kubeconfig --region ${AWS_REGION} --name ${ENVIRONMENT}-ai-sandbox-cluster
echo "✅ kubectl configured"
echo ""

# Step 3: Verify cluster connection
echo "📡 Verifying cluster connection..."
kubectl get nodes
echo ""

# Step 4: Login to ECR
echo "🔐 Logging into ECR..."
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
echo "✅ Logged into ECR"
echo ""

# Step 5: Push Docker images
echo "📦 Pushing Docker images to ECR..."

# Backend
echo "Pushing backend image..."
docker tag ai-sandbox-backend:latest ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/vulnerablecodesandbox-backend:latest
docker push ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/vulnerablecodesandbox-backend:latest
echo "✅ Backend image pushed"

# Frontend
echo "Pushing frontend image..."
docker tag ai-sandbox-frontend:latest ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/vulnerablecodesandbox-frontend:latest
docker push ${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/vulnerablecodesandbox-frontend:latest
echo "✅ Frontend image pushed"
echo ""

# Step 6: Get infrastructure details
echo "📋 Getting infrastructure details..."
RDS_ENDPOINT=$(aws cloudformation describe-stacks --stack-name ${ENVIRONMENT}-ai-sandbox --region ${AWS_REGION} --query 'Stacks[0].Outputs[?OutputKey==`RDSEndpoint`].OutputValue' --output text)
S3_BUCKET=$(aws cloudformation describe-stacks --stack-name ${ENVIRONMENT}-ai-sandbox --region ${AWS_REGION} --query 'Stacks[0].Outputs[?OutputKey==`ArtifactsBucketName`].OutputValue' --output text)
ALB_DNS=$(aws cloudformation describe-stacks --stack-name ${ENVIRONMENT}-ai-sandbox --region ${AWS_REGION} --query 'Stacks[0].Outputs[?OutputKey==`ApplicationLoadBalancerDNS`].OutputValue' --output text)

echo "RDS Endpoint: $RDS_ENDPOINT"
echo "S3 Bucket: $S3_BUCKET"
echo "ALB DNS: $ALB_DNS"
echo ""

# Step 7: Update Kubernetes config with actual values
echo "📝 Updating Kubernetes configuration..."
cd k8s

# Update config-secrets.yaml
sed -i.bak "s/dev-ai-sandbox-artifacts-ACCOUNT_ID/$S3_BUCKET/g" config-secrets.yaml
sed -i.bak "s/dev-ai-sandbox-db.xxxxx.rds.amazonaws.com/$RDS_ENDPOINT/g" config-secrets.yaml
sed -i.bak "s|arn:aws:iam::ACCOUNT_ID:role|arn:aws:iam::$ACCOUNT_ID:role|g" config-secrets.yaml

cd ..
echo "✅ Kubernetes config updated"
echo ""

# Step 8: Deploy to Kubernetes
echo "🚀 Deploying to Kubernetes..."
kubectl apply -f k8s/config-secrets.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml
echo ""

# Step 9: Wait for deployments
echo "⏳ Waiting for deployments to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/ai-sandbox-backend -n ai-sandbox
kubectl wait --for=condition=available --timeout=300s deployment/ai-sandbox-frontend -n ai-sandbox
echo ""

# Step 10: Check status
echo "📊 Deployment status:"
kubectl get pods -n ai-sandbox
kubectl get services -n ai-sandbox
echo ""

echo "✅ Deployment completed!"
echo ""
echo "🌐 Your application is available at: http://$ALB_DNS"
echo ""
echo "📋 Next steps:"
echo "1. Test the application: curl http://$ALB_DNS/api/health"
echo "2. Check logs: kubectl logs -f deployment/ai-sandbox-backend -n ai-sandbox"
echo "3. Monitor resources: kubectl top pods -n ai-sandbox"

