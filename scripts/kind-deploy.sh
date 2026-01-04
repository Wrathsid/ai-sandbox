#!/bin/bash
set -e

# AI_Sandbox Kind Deployment Script
# This script creates a kind cluster and deploys the AI Sandbox

CLUSTER_NAME="ai-sandbox"
NAMESPACE="ai-sandbox"

echo "=========================================="
echo "AI_Sandbox Kind Deployment"
echo "=========================================="
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "Checking prerequisites..."

if ! command_exists kind; then
    echo "❌ Error: kind is not installed"
    echo "Install from: https://kind.sigs.k8s.io/docs/user/quick-start/#installation"
    exit 1
fi

if ! command_exists kubectl; then
    echo "❌ Error: kubectl is not installed"
    echo "Install from: https://kubernetes.io/docs/tasks/tools/"
    exit 1
fi

if ! command_exists docker; then
    echo "❌ Error: docker is not installed"
    exit 1
fi

echo "✅ All prerequisites installed"
echo ""

# Parse command
COMMAND=${1:-deploy}

if [ "$COMMAND" == "create" ]; then
    echo "Creating kind cluster: $CLUSTER_NAME"
    
    # Check if cluster already exists
    if kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
        echo "⚠️  Cluster '$CLUSTER_NAME' already exists"
        read -p "Delete and recreate? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "Deleting existing cluster..."
            kind delete cluster --name "$CLUSTER_NAME"
        else
            echo "Using existing cluster"
            exit 0
        fi
    fi
    
    # Create kind cluster with custom config
    cat <<EOF | kind create cluster --name "$CLUSTER_NAME" --config=-
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
- role: control-plane
  extraPortMappings:
  - containerPort: 30000
    hostPort: 5000
    protocol: TCP
  - containerPort: 30001
    hostPort: 3000
    protocol: TCP
EOF
    
    echo "✅ Kind cluster created successfully"
    echo ""

elif [ "$COMMAND" == "deploy" ]; then
    echo "Deploying AI_Sandbox to kind cluster..."
    echo ""
    
    # Ensure cluster exists
    if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
        echo "⚠️  Cluster '$CLUSTER_NAME' does not exist. Creating it..."
        $0 create
    fi
    
    # Set kubectl context
    kubectl config use-context "kind-${CLUSTER_NAME}"
    echo "✅ Switched to kind-${CLUSTER_NAME} context"
    echo ""
    
    # Build backend image
    echo "Building backend Docker image..."
    cd AI_Sandbox/backend
    docker build -t ai-sandbox-backend:latest .
    cd ..
    echo "✅ Backend image built"
    echo ""
    
    # Build frontend image
    echo "Building frontend Docker image..."
    cd AI_Sandbox/frontend
    docker build -t ai-sandbox-frontend:latest .
    cd ..
    echo "✅ Frontend image built"
    echo ""
    
    # Load images into kind
    echo "Loading images into kind cluster..."
    kind load docker-image ai-sandbox-backend:latest --name "$CLUSTER_NAME"
    kind load docker-image ai-sandbox-frontend:latest --name "$CLUSTER_NAME"
    echo "✅ Images loaded into kind"
    echo ""
    
    # Apply Kubernetes manifests
    echo "Applying Kubernetes manifests..."
    kubectl apply -f k8s/namespace.yaml
    kubectl apply -f k8s/rbac.yaml
    kubectl apply -f k8s/networkpolicy.yaml
    kubectl apply -f k8s/job-runner-template.yaml
    echo "✅ Manifests applied"
    echo ""
    
    # Wait for resources
    echo "Waiting for namespace to be ready..."
    kubectl wait --for=condition=Active namespace/$NAMESPACE --timeout=30s || true
    echo "✅ Namespace ready"
    echo ""
    
    echo "=========================================="
    echo "✅ Deployment Complete!"
    echo "=========================================="
    echo ""
    echo "Cluster: $CLUSTER_NAME"
    echo "Namespace: $NAMESPACE"
    echo "Context: kind-$CLUSTER_NAME"
    echo ""
    echo "Useful commands:"
    echo "  kubectl get all -n $NAMESPACE"
    echo "  kubectl get jobs -n $NAMESPACE"
    echo "  kubectl get pods -n $NAMESPACE"
    echo "  kubectl logs -n $NAMESPACE <pod-name>"
    echo ""
    echo "To delete the cluster:"
    echo "  kind delete cluster --name $CLUSTER_NAME"
    echo ""

elif [ "$COMMAND" == "status" ]; then
    echo "Checking AI_Sandbox status..."
    echo ""
    
    kubectl config use-context "kind-${CLUSTER_NAME}" 2>/dev/null || {
        echo "❌ Cluster '$CLUSTER_NAME' not found"
        exit 1
    }
    
    echo "Cluster Info:"
    kubectl cluster-info
    echo ""
    
    echo "Namespace Resources:"
    kubectl get all -n "$NAMESPACE"
    echo ""
    
    echo "Recent Jobs:"
    kubectl get jobs -n "$NAMESPACE" --sort-by=.metadata.creationTimestamp
    echo ""

elif [ "$COMMAND" == "logs" ]; then
    JOB_NAME=${2:-}
    
    if [ -z "$JOB_NAME" ]; then
        echo "Usage: $0 logs <job-name>"
        echo ""
        echo "Available jobs:"
        kubectl get jobs -n "$NAMESPACE"
        exit 1
    fi
    
    echo "Fetching logs for job: $JOB_NAME"
    POD_NAME=$(kubectl get pods -n "$NAMESPACE" -l "job-name=$JOB_NAME" -o jsonpath='{.items[0].metadata.name}')
    
    if [ -z "$POD_NAME" ]; then
        echo "❌ No pod found for job: $JOB_NAME"
        exit 1
    fi
    
    kubectl logs -n "$NAMESPACE" "$POD_NAME"

elif [ "$COMMAND" == "clean" ]; then
    echo "Cleaning up completed jobs..."
    kubectl delete jobs -n "$NAMESPACE" --field-selector status.successful=1
    kubectl delete jobs -n "$NAMESPACE" --field-selector status.failed=1
    echo "✅ Cleanup complete"

else
    echo "Usage: $0 {create|deploy|status|logs|clean}"
    echo ""
    echo "Commands:"
    echo "  create  - Create kind cluster"
    echo "  deploy  - Build and deploy to kind cluster"
    echo "  status  - Show cluster and job status"
    echo "  logs    - View logs for a specific job"
    echo "  clean   - Clean up completed/failed jobs"
    exit 1
fi

