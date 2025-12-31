// Helper function to detect environment from target URL
export const detectEnvironment = (url) => {
    const environment = {
        isAWS: false,
        isS3: false,
        isCloudFront: false,
        isStatic: false,
        hasBackend: false,
        badges: [],
        confidence: 'low' // low | medium | high
    };

    if (!url) return environment;

    const lowerUrl = url.toLowerCase();
    let confidenceScore = 0;

    // AWS Detection (high confidence indicators)
    if (lowerUrl.includes('amazonaws.com')) {
        environment.isAWS = true;
        environment.badges.push({ text: 'AWS S3', color: 'cyan' });
        confidenceScore += 2;
    }

    // S3 Detection (high confidence)
    if (lowerUrl.includes('s3') || lowerUrl.includes('.s3-website-')) {
        environment.isS3 = true;
        if (!environment.badges.some(b => b.text === 'AWS S3')) {
            environment.badges.push({ text: 'S3 Static Website', color: 'slate' });
        }
        confidenceScore += 2;
    }

    // CloudFront Detection (high confidence)
    if (lowerUrl.includes('cloudfront.net')) {
        environment.isCloudFront = true;
        environment.badges.push({ text: 'CloudFront CDN', color: 'cyan' });
        confidenceScore += 2;
    }

    // Static vs Backend detection (medium confidence - heuristic)
    const hasBackendIndicators = [
        '.php', '.jsp', '.asp', '.aspx', '/api/', '/admin/',
        '/login', '/auth', '/dashboard'
    ].some(indicator => lowerUrl.includes(indicator));

    environment.hasBackend = hasBackendIndicators;

    if (!hasBackendIndicators) {
        environment.isStatic = true;
        if (!environment.badges.some(b => b.text.includes('Static'))) {
            environment.badges.push({ text: 'Static Website', color: 'slate' });
        }
        confidenceScore += 1; // Lower confidence for static detection
    }

    // Set confidence level based on score
    // High confidence: Clear AWS/S3 indicators (score >= 3)
    // Medium confidence: Some indicators (score 2)
    // Low confidence: Ambiguous (score <= 1)
    if (confidenceScore >= 3) {
        environment.confidence = 'high';
    } else if (confidenceScore >= 2) {
        environment.confidence = 'medium';
    } else {
        environment.confidence = 'low';
    }

    return environment;
};

// Helper to parse remediation text into structured options
export const parseRemediationOptions = (remediation, environment) => {
    if (!remediation) return [];

    // For now, we'll create a simple structure
    // In the future, backend can send structured remediation
    const options = [];

    // Option 1: CloudFront (only recommended for AWS S3 static sites with HIGH confidence)
    if (environment.isAWS || environment.isS3) {
        options.push({
            id: 'cloudfront',
            title: 'CloudFront (AWS)',
            recommended: environment.confidence === 'high', // Only recommend if highly confident
            advanced: false,
            stepCount: 4,
            riskReduction: 8, // Static predefined value
            effort: 3, // Static predefined value
            steps: [
                {
                    title: 'Configure',
                    description: 'Create CloudFront distribution with security headers',
                    code: `# AWS CLI - Create CloudFront Distribution
aws cloudfront create-distribution \\
  --origin-domain-name your-bucket.s3.amazonaws.com \\
  --default-root-object index.html`
                },
                {
                    title: 'Attach',
                    description: 'Attach response headers policy',
                    code: `# Add Security Headers Policy
aws cloudfront create-response-headers-policy \\
  --response-headers-policy-config '{
    "Name": "SecurityHeaders",
    "SecurityHeadersConfig": {
      "StrictTransportSecurity": {
        "AccessControlMaxAgeSec": 31536000,
        "IncludeSubdomains": true,
        "Override": true
      }
    }
  }'`
                },
                {
                    title: 'Update',
                    description: 'Update S3 bucket policy to require CloudFront',
                },
                {
                    title: 'Verify',
                    description: 'Test security headers are present',
                    code: `# Verify Headers
curl -I https://your-distribution.cloudfront.net | grep -i strict-transport-security`
                }
            ]
        });
    }

    // Option 2: Backend Server (Nginx/Apache)
    options.push({
        id: 'backend',
        title: 'Nginx / Apache / Node.js',
        recommended: false,
        advanced: false,
        stepCount: 3,
        riskReduction: 7,
        effort: 5,
        steps: [
            {
                title: 'Configure',
                description: 'Add security headers to server configuration',
                code: `# Nginx Configuration
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "SAMEORIGIN" always;`
            },
            {
                title: 'Restart',
                description: 'Reload server configuration',
                code: `# Reload Nginx
sudo nginx -t && sudo systemctl reload nginx`
            },
            {
                title: 'Verify',
                description: 'Test headers are applied',
                code: `# Check Headers
curl -I https://your-domain.com`
            }
        ]
    });

    // Option 3: Lambda@Edge (Advanced)
    if (environment.isAWS) {
        options.push({
            id: 'lambda-edge',
            title: 'Lambda@Edge',
            recommended: false,
            advanced: true,
            stepCount: 5,
            riskReduction: 9,
            effort: 8,
            steps: [
                {
                    title: 'Create',
                    description: 'Create Lambda function for header injection',
                    code: `// Lambda@Edge Function
exports.handler = async (event) => {
    const response = event.Records[0].cf.response;
    response.headers['strict-transport-security'] = [{
        key: 'Strict-Transport-Security',
        value: 'max-age=31536000; includeSubDomains'
    }];
    return response;
};`
                },
                {
                    title: 'Deploy',
                    description: 'Deploy function to Lambda@Edge'
                },
                {
                    title: 'Associate',
                    description: 'Attach to CloudFront distribution'
                },
                {
                    title: 'Test',
                    description: 'Verify function execution'
                },
                {
                    title: 'Monitor',
                    description: 'Set up CloudWatch monitoring'
                }
            ]
        });
    }

    return options;
};
