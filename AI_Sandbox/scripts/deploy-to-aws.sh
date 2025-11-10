#!/bin/bash

# AI Sandbox AWS Deployment Script
# This script builds Docker images, pushes to ECR, and deploys to EKS

set -e

# Configuration
ENVIRONMENT=${1:-dev}
AWS_REGION=${2:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

echo "🚀 Starting AI Sandbox deployment..."
echo "Environment: $ENVIRONMENT"
echo "AWS Region: $AWS_REGION"
echo "Account ID: $ACCOUNT_ID"

# Check if AWS CLI is configured
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS CLI not configured. Please run 'aws configure' first."
    exit 1
fi

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl not found. Please install kubectl first."
    exit 1
fi

# Update kubeconfig for EKS cluster
echo "📡 Updating kubeconfig for EKS cluster..."
aws eks update-kubeconfig --region $AWS_REGION --name $ENVIRONMENT-ai-sandbox-cluster

# Login to ECR
echo "🔐 Logging into ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Build and push backend image
echo "🏗️ Building backend Docker image..."
cd backend
docker build -t vulnerablecodesandbox-backend:latest .
docker tag vulnerablecodesandbox-backend:latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-backend:latest
docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-backend:latest
cd ..

# Build and push frontend image
echo "🏗️ Building frontend Docker image..."
cd frontend
docker build -t vulnerablecodesandbox-frontend:latest .
docker tag vulnerablecodesandbox-frontend:latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest
docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest
cd ..

# Update Kubernetes manifests with actual values
echo "📝 Updating Kubernetes manifests..."
sed -i "s/ACCOUNT_ID/$ACCOUNT_ID/g" k8s/*.yaml
sed -i "s/REGION/$AWS_REGION/g" k8s/*.yaml

# Get RDS endpoint from CloudFormation stack
RDS_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name $ENVIRONMENT-ai-sandbox \
    --query 'Stacks[0].Outputs[?OutputKey==`RDSEndpoint`].OutputValue' \
    --output text)

# Get S3 bucket name from CloudFormation stack
S3_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name $ENVIRONMENT-ai-sandbox \
    --query 'Stacks[0].Outputs[?OutputKey==`ArtifactsBucketName`].OutputValue' \
    --output text)

# Get ALB DNS name
ALB_DNS=$(aws cloudformation describe-stacks \
    --stack-name $ENVIRONMENT-ai-sandbox \
    --query 'Stacks[0].Outputs[?OutputKey==`ApplicationLoadBalancerDNS`].OutputValue' \
    --output text)

# Update config with actual values
sed -i "s/dev-ai-sandbox-artifacts-ACCOUNT_ID/$S3_BUCKET/g" k8s/config-secrets.yaml
sed -i "s/dev-ai-sandbox-db.xxxxx.rds.amazonaws.com/$RDS_ENDPOINT/g" k8s/config-secrets.yaml
sed -i "s|http://ai-sandbox-backend-service:5000|http://$ALB_DNS/api|g" k8s/config-secrets.yaml

# Create namespace if it doesn't exist
echo "📦 Creating Kubernetes namespace..."
kubectl create namespace ai-sandbox --dry-run=client -o yaml | kubectl apply -f -

# Apply Kubernetes manifests
echo "🚀 Deploying applications to EKS..."
kubectl apply -f k8s/config-secrets.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml

# Wait for deployments to be ready
echo "⏳ Waiting for deployments to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/ai-sandbox-backend -n ai-sandbox
kubectl wait --for=condition=available --timeout=300s deployment/ai-sandbox-frontend -n ai-sandbox

# Get service status
echo "📊 Deployment status:"
kubectl get pods -n ai-sandbox
kubectl get services -n ai-sandbox

echo "✅ Deployment completed!"
echo "🌐 Your application is available at: http://$ALB_DNS"
echo ""
echo "📋 Next steps:"
echo "1. Update your DNS to point to the ALB if you have a custom domain"
echo "2. Set up SSL/TLS certificates for HTTPS"
echo "3. Configure monitoring and logging"
echo "4. Test all application functionality"
