#!/bin/bash

# AI Sandbox - Pre-Deployment Preparation Script
# Run this while waiting for CloudFormation stack to deploy

set -e

echo "🚀 AI Sandbox - Pre-Deployment Preparation"
echo "=========================================="
echo ""

# Configuration
ENVIRONMENT=${1:-dev}
AWS_REGION=${2:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

echo "Environment: $ENVIRONMENT"
echo "AWS Region: $AWS_REGION"
echo "Account ID: $ACCOUNT_ID"
echo ""

# Step 1: Check Docker
echo "📦 Step 1: Checking Docker..."
if docker ps > /dev/null 2>&1; then
    echo "✅ Docker is running"
else
    echo "❌ Docker is not running. Please start Docker Desktop."
    echo "   You can still continue with other preparations."
fi
echo ""

# Step 2: Build Docker images locally (if Docker is running)
if docker ps > /dev/null 2>&1; then
    echo "🏗️  Step 2: Building Docker images..."
    
    echo "Building backend image..."
    cd backend
    docker build -t ai-sandbox-backend:latest .
    docker tag ai-sandbox-backend:latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-backend:latest
    cd ..
    
    echo "Building frontend image..."
    cd frontend
    docker build -t ai-sandbox-frontend:latest .
    docker tag ai-sandbox-frontend:latest $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest
    cd ..
    
    echo "✅ Docker images built successfully"
else
    echo "⏭️  Step 2: Skipping Docker build (Docker not running)"
fi
echo ""

# Step 3: Update Kubernetes manifests
echo "📝 Step 3: Preparing Kubernetes manifests..."
cd k8s

# Backup original files
cp config-secrets.yaml config-secrets.yaml.bak
cp backend-deployment.yaml backend-deployment.yaml.bak

# Update ACCOUNT_ID placeholder
sed -i.bak "s/ACCOUNT_ID/$ACCOUNT_ID/g" config-secrets.yaml backend-deployment.yaml

# Update REGION placeholder
sed -i.bak "s/REGION/$AWS_REGION/g" backend-deployment.yaml

# Update role ARN in config-secrets.yaml
sed -i.bak "s|arn:aws:iam::ACCOUNT_ID:role|arn:aws:iam::$ACCOUNT_ID:role|g" config-secrets.yaml

cd ..
echo "✅ Kubernetes manifests prepared"
echo ""

# Step 4: Check kubectl
echo "🔧 Step 4: Checking kubectl..."
if command -v kubectl &> /dev/null; then
    echo "✅ kubectl is installed"
    kubectl version --client
else
    echo "❌ kubectl not found. Please install kubectl."
    echo "   Visit: https://kubernetes.io/docs/tasks/tools/"
fi
echo ""

# Step 5: Check CloudFormation stack status
echo "☁️  Step 5: Checking CloudFormation stack..."
if aws cloudformation describe-stacks --stack-name $ENVIRONMENT-ai-sandbox --query 'Stacks[0].StackStatus' --output text 2>/dev/null; then
    STATUS=$(aws cloudformation describe-stacks --stack-name $ENVIRONMENT-ai-sandbox --query 'Stacks[0].StackStatus' --output text)
    echo "Stack status: $STATUS"
    
    if [ "$STATUS" == "CREATE_COMPLETE" ]; then
        echo "✅ Stack is ready!"
    elif [ "$STATUS" == "CREATE_IN_PROGRESS" ]; then
        echo "⏳ Stack is still deploying..."
    else
        echo "⚠️  Stack status: $STATUS"
    fi
else
    echo "❌ Stack not found or not yet created"
fi
echo ""

# Step 6: Display next steps
echo "📋 Next Steps:"
echo "=============="
echo ""
echo "1. Wait for CloudFormation stack to complete (if not done)"
echo "   Check status: aws cloudformation describe-stacks --stack-name $ENVIRONMENT-ai-sandbox"
echo ""
echo "2. Configure kubectl for EKS:"
echo "   aws eks update-kubeconfig --region $AWS_REGION --name $ENVIRONMENT-ai-sandbox-cluster"
echo ""
echo "3. Login to ECR:"
echo "   aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
echo ""
echo "4. Push Docker images to ECR:"
echo "   docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-backend:latest"
echo "   docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/vulnerablecodesandbox-frontend:latest"
echo ""
echo "5. Deploy to Kubernetes:"
echo "   kubectl apply -f k8s/config-secrets.yaml"
echo "   kubectl apply -f k8s/backend-deployment.yaml"
echo "   kubectl apply -f k8s/frontend-deployment.yaml"
echo ""
echo "6. Check deployment status:"
echo "   kubectl get pods -n ai-sandbox"
echo "   kubectl get services -n ai-sandbox"
echo ""
echo "✅ Preparation complete!"
echo ""
echo "💡 Tip: Run './scripts/deploy-to-aws.sh $ENVIRONMENT $AWS_REGION' for automated deployment"

