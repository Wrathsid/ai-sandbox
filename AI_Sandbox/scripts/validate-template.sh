#!/bin/bash

# CloudFormation Template Validation Script

echo "🔍 Validating CloudFormation template..."

# Check if AWS CLI is available
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not found. Please install AWS CLI first."
    echo "   You can validate the template manually by checking for:"
    echo "   - Proper YAML indentation"
    echo "   - All !Ref and !GetAtt references point to existing resources"
    echo "   - No unclosed quotes or brackets"
    exit 1
fi

# Validate the template
echo "📋 Validating template syntax..."
if aws cloudformation validate-template --template-body file://AI_Sandbox/cloudformation-template.yaml > /dev/null 2>&1; then
    echo "✅ Template syntax is valid!"
else
    echo "❌ Template validation failed!"
    echo "Running validation with error details..."
    aws cloudformation validate-template --template-body file://AI_Sandbox/cloudformation-template.yaml
    exit 1
fi

echo ""
echo "🎯 Template is ready for deployment!"
echo ""
echo "📋 Next steps:"
echo "1. Get your Gemini API key from https://aistudio.google.com/"
echo "2. Run the deployment command:"
echo "   aws cloudformation create-stack \\"
echo "     --stack-name dev-ai-sandbox \\"
echo "     --template-body file://AI_Sandbox/cloudformation-template.yaml \\"
echo "     --parameters ParameterKey=GeminiApiKey,ParameterValue=YOUR_API_KEY \\"
echo "     --capabilities CAPABILITY_IAM \\"
echo "     --region us-east-1"
