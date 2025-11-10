#!/bin/bash
# Build Docker images and load them into kind cluster

set -e

CLUSTER_NAME="ai-sandbox"

echo "=========================================="
echo "Building and Loading Images to Kind"
echo "=========================================="
echo ""

# Check if kind cluster exists
if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
    echo "❌ Error: Kind cluster '$CLUSTER_NAME' does not exist"
    echo "Run: ./scripts/kind-deploy.sh create"
    exit 1
fi

# Build backend
echo "Building backend image..."
cd backend
docker build -t ai-sandbox-backend:latest .
cd ..
echo "✅ Backend built"
echo ""

# Build frontend
echo "Building frontend image..."
cd frontend
docker build -t ai-sandbox-frontend:latest .
cd ..
echo "✅ Frontend built"
echo ""

# Load into kind
echo "Loading images into kind cluster..."
kind load docker-image ai-sandbox-backend:latest --name "$CLUSTER_NAME"
kind load docker-image ai-sandbox-frontend:latest --name "$CLUSTER_NAME"
echo "✅ Images loaded"
echo ""

echo "=========================================="
echo "✅ Complete!"
echo "=========================================="
echo ""
echo "Images loaded into cluster: $CLUSTER_NAME"
echo "  - ai-sandbox-backend:latest"
echo "  - ai-sandbox-frontend:latest"
echo ""

