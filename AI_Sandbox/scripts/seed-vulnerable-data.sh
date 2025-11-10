#!/bin/bash
# Seed script to create sample vulnerable data for educational purposes

echo "=========================================="
echo "AI_Sandbox Data Seeding"
echo "=========================================="
echo ""

# Create data directory
mkdir -p data/uploads

# Create sample CSV
cat > data/sample.csv <<EOF
id,name,email,role
1,John Doe,john@example.com,admin
2,Jane Smith,jane@example.com,user
3,Bob Johnson,bob@example.com,user
4,Alice Williams,alice@example.com,moderator
EOF

echo "✅ Created sample.csv"

# Create sample vulnerable config (EDUCATIONAL ONLY)
cat > data/config.txt <<EOF
# VULNERABLE: Sample configuration file
# This file intentionally contains weak configurations for educational purposes
# DO NOT use these settings in production!

DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=admin
# VULNERABLE: Hardcoded password (BAD PRACTICE)
DATABASE_PASSWORD=admin123

API_KEY=sk_test_vulnerable_key_do_not_use
# VULNERABLE: Weak secret key
SECRET_KEY=secret123

# VULNERABLE: Debug mode enabled in production
DEBUG=true
ALLOW_CORS=*

# Remediation:
# 1. Use environment variables for secrets
# 2. Use strong, randomly generated passwords
# 3. Never commit secrets to version control
# 4. Disable debug mode in production
# 5. Restrict CORS to specific origins
EOF

echo "✅ Created config.txt (intentionally vulnerable)"

# Create sample log file
cat > data/access.log <<EOF
2024-01-15 10:23:45 INFO User john@example.com logged in from 192.168.1.100
2024-01-15 10:25:12 WARN Failed login attempt for admin from 203.0.113.45
2024-01-15 10:26:34 INFO User jane@example.com accessed /api/users
2024-01-15 10:28:01 ERROR Database connection failed: timeout
2024-01-15 10:30:15 INFO Background job started: backup_database
2024-01-15 10:35:22 INFO Background job completed: backup_database
EOF

echo "✅ Created access.log"

# Create sample test file
cat > data/test_suite.py <<EOF
#!/usr/bin/env python3
"""
Sample test suite for AI_Sandbox
"""

def test_addition():
    assert 1 + 1 == 2
    print("✅ test_addition passed")

def test_string_concat():
    assert "hello" + " " + "world" == "hello world"
    print("✅ test_string_concat passed")

def test_list_operations():
    lst = [1, 2, 3]
    lst.append(4)
    assert len(lst) == 4
    print("✅ test_list_operations passed")

if __name__ == "__main__":
    test_addition()
    test_string_concat()
    test_list_operations()
    print("\\n✅ All tests passed!")
EOF

chmod +x data/test_suite.py
echo "✅ Created test_suite.py"

# Create sample image placeholder
echo "📷 Sample Image" > data/uploads/sample_image.txt
echo "✅ Created sample_image.txt placeholder"

echo ""
echo "=========================================="
echo "✅ Data seeding complete!"
echo "=========================================="
echo ""
echo "Created files:"
echo "  - data/sample.csv"
echo "  - data/config.txt (vulnerable)"
echo "  - data/access.log"
echo "  - data/test_suite.py"
echo "  - data/uploads/sample_image.txt"
echo ""
echo "⚠️  WARNING: Some files contain intentional vulnerabilities"
echo "for educational purposes. Do not use in production!"
echo ""

