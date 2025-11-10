#!/bin/bash

# Database Migration Script: Supabase to RDS PostgreSQL
# This script exports data from Supabase and imports to RDS

set -e

# Configuration
ENVIRONMENT=${1:-dev}
AWS_REGION=${2:-us-east-1}

echo "🗄️ Starting database migration from Supabase to RDS..."
echo "Environment: $ENVIRONMENT"
echo "AWS Region: $AWS_REGION"

# Check if required tools are installed
if ! command -v pg_dump &> /dev/null; then
    echo "❌ pg_dump not found. Please install PostgreSQL client tools."
    exit 1
fi

if ! command -v psql &> /dev/null; then
    echo "❌ psql not found. Please install PostgreSQL client tools."
    exit 1
fi

# Get RDS endpoint from CloudFormation
RDS_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name $ENVIRONMENT-ai-sandbox \
    --query 'Stacks[0].Outputs[?OutputKey==`RDSEndpoint`].OutputValue' \
    --output text)

if [ -z "$RDS_ENDPOINT" ]; then
    echo "❌ Could not find RDS endpoint. Make sure CloudFormation stack is deployed."
    exit 1
fi

echo "📡 RDS Endpoint: $RDS_ENDPOINT"

# Supabase connection details (update these with your actual values)
SUPABASE_URL="https://gypuodctimmludpilfrn.supabase.co"
SUPABASE_DB_HOST="db.gypuodctimmludpilfrn.supabase.co"
SUPABASE_DB_PORT="5432"
SUPABASE_DB_NAME="postgres"
SUPABASE_DB_USER="postgres"
SUPABASE_DB_PASSWORD="your-supabase-password"

# RDS connection details
RDS_DB_NAME="ai_sandbox"
RDS_DB_USER="postgres"
RDS_DB_PASSWORD="devAiSandbox2024!"

echo "📤 Exporting data from Supabase..."

# Export schema and data from Supabase
pg_dump "postgresql://$SUPABASE_DB_USER:$SUPABASE_DB_PASSWORD@$SUPABASE_DB_HOST:$SUPABASE_DB_PORT/$SUPABASE_DB_NAME" \
    --verbose \
    --clean \
    --if-exists \
    --create \
    --format=plain \
    --file=supabase_export.sql

echo "📥 Importing data to RDS..."

# Create database if it doesn't exist
psql "postgresql://$RDS_DB_USER:$RDS_DB_PASSWORD@$RDS_ENDPOINT:5432/postgres" \
    -c "CREATE DATABASE $RDS_DB_NAME;" || echo "Database may already exist"

# Import data to RDS
psql "postgresql://$RDS_DB_USER:$RDS_DB_PASSWORD@$RDS_ENDPOINT:5432/$RDS_DB_NAME" \
    -f supabase_export.sql

echo "✅ Database migration completed!"

# Verify migration
echo "🔍 Verifying migration..."
TABLE_COUNT=$(psql "postgresql://$RDS_DB_USER:$RDS_DB_PASSWORD@$RDS_ENDPOINT:5432/$RDS_DB_NAME" \
    -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")

echo "📊 Tables migrated: $TABLE_COUNT"

# Clean up
rm -f supabase_export.sql

echo "🎉 Migration completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Update your application configuration to use RDS"
echo "2. Test database connectivity from your application"
echo "3. Verify all data integrity"
echo "4. Update backup procedures for RDS"
