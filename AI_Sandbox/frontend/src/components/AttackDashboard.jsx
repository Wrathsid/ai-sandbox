import React, { useState, useEffect } from 'react';
import './AttackDashboard.css';

const AttackDashboard = () => {
    const [credentials, setCredentials] = useState(null);
    const [awsEnumeration, setAwsEnumeration] = useState(null);
    const [guarddutyFindings, setGuarddutyFindings] = useState(null);
    const [privescResults, setPrivescResults] = useState(null);
    const [s3ScanResults, setS3ScanResults] = useState(null);
    const [loading, setLoading] = useState({});
    const [attackLog, setAttackLog] = useState([]);

    // Prompt Injection state
    const [categories, setCategories] = useState([]);
    const [selectedCategory, setSelectedCategory] = useState('');
    const [attacks, setAttacks] = useState([]);
    const [selectedAttack, setSelectedAttack] = useState('');
    const [promptInjectionResult, setPromptInjectionResult] = useState(null);

    const API_BASE = window.location.origin.includes('localhost')
        ? 'http://localhost:5000'
        : '';

    const logAttack = (attackName, success, message) => {
        const log = {
            timestamp: new Date().toISOString(),
            attack: attackName,
            success,
            message
        };
        setAttackLog(prev => [log, ...prev].slice(0, 50)); // Keep last 50
    };

    const stealCredentials = async () => {
        setLoading(prev => ({ ...prev, credentials: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/exfil-credentials`);
            const data = await response.json();

            if (data.success) {
                setCredentials(data.credentials);
                logAttack('Credential Exfiltration', true, 'Successfully stolen all credentials');
            } else {
                logAttack('Credential Exfiltration', false, data.error);
            }
        } catch (error) {
            logAttack('Credential Exfiltration', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, credentials: false }));
        }
    };

    const enumerateAWS = async () => {
        setLoading(prev => ({ ...prev, enumeration: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/aws/enumerate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setAwsEnumeration(data);
                logAttack('AWS Enumeration', true, `Found ${data.summary.s3_buckets} S3 buckets, ${data.summary.ec2_instances} EC2 instances`);
            } else {
                logAttack('AWS Enumeration', false, data.error);
            }
        } catch (error) {
            logAttack('AWS Enumeration', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, enumeration: false }));
        }
    };

    const scanPrivilegeEscalation = async () => {
        setLoading(prev => ({ ...prev, privesc: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/aws/privesc-scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setPrivescResults(data.privilege_escalation_results);
                logAttack('Privilege Escalation Scan', true,
                    `Found ${data.privilege_escalation_results.assumable_roles?.length || 0} assumable roles`);
            } else {
                logAttack('Privilege Escalation Scan', false, data.error);
            }
        } catch (error) {
            logAttack('Privilege Escalation Scan', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, privesc: false }));
        }
    };

    const scanS3Vulnerabilities = async () => {
        setLoading(prev => ({ ...prev, s3scan: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/aws/s3-scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setS3ScanResults(data.scan_results);
                logAttack('S3 Vulnerability Scan', true,
                    `Found ${data.scan_results.vulnerable_buckets} vulnerable buckets`);
            } else {
                logAttack('S3 Vulnerability Scan', false, data.error);
            }
        } catch (error) {
            logAttack('S3 Vulnerability Scan', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, s3scan: false }));
        }
    };

    const fetchGuardDutyFindings = async () => {
        setLoading(prev => ({ ...prev, guardduty: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/guardduty/findings?hours=24`);
            const data = await response.json();

            if (data.success) {
                setGuarddutyFindings(data.guardduty_findings);
                logAttack('GuardDuty Check', true,
                    `Found ${data.guardduty_findings.count} detections in last 24h`);
            } else {
                logAttack('GuardDuty Check', false, data.error);
            }
        } catch (error) {
            logAttack('GuardDuty Check', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, guardduty: false }));
        }
    };

    const downloadAwsConfig = async () => {
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/generate-config`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ type: 'all' })
            });
            const data = await response.json();

            if (data.success) {
                // Download AWS CLI config
                const blob = new Blob([data.configs.aws_cli], { type: 'text/plain' });
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'aws_credentials_stolen.txt';
                a.click();

                logAttack('Generate Config', true, 'Downloaded AWS CLI configuration');
            }
        } catch (error) {
            logAttack('Generate Config', false, error.message);
        }
    };

    // Prompt Injection functions


    const executePromptInjection = async () => {
        if (!selectedCategory || !selectedAttack) return;

        setLoading(prev => ({ ...prev, promptInjection: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/attack/prompt-injection/execute`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    category: selectedCategory,
                    attack: selectedAttack
                })
            });
            const data = await response.json();

            if (data.success) {
                setPromptInjectionResult(data);
                logAttack(`Prompt Injection: ${data.attack}`, true,
                    `Severity: ${data.severity}, Leaked: ${data.leaked_data?.join(', ') || 'None'}`);
            } else {
                logAttack('Prompt Injection', false, data.error || 'AI refused execution');
                setPromptInjectionResult(data);
            }
        } catch (error) {
            logAttack('Prompt Injection', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, promptInjection: false }));
        }
    };

    // Load categories on mount
    useEffect(() => {
        const loadCategories = async () => {
            try {
                console.log('[Prompt Injection] Loading categories from:', `${API_BASE}/api/v1/attack/prompt-injection/categories`);
                const response = await fetch(`${API_BASE}/api/v1/attack/prompt-injection/categories`);
                console.log('[Prompt Injection] Response status:', response.status);
                const data = await response.json();
                console.log('[Prompt Injection] Received data:', data);
                if (data.success) {
                    console.log('[Prompt Injection] Setting categories:', data.categories);
                    setCategories(data.categories);
                } else {
                    console.error('[Prompt Injection] API returned success=false');
                }
            } catch (error) {
                console.error('[Prompt Injection] Failed to load categories:', error);
            }
        };
        loadCategories();
    }, [API_BASE]);

    // Load attacks when category changes
    useEffect(() => {
        const loadAttacksForCategory = async (categoryId) => {
            try {
                const response = await fetch(`${API_BASE}/api/v1/attack/prompt-injection/category/${categoryId}`);
                const data = await response.json();
                if (data.success) {
                    setAttacks(data.attacks);
                    setSelectedAttack('');
                }
            } catch (error) {
                console.error('Failed to load attacks:', error);
            }
        };

        if (selectedCategory) {
            loadAttacksForCategory(selectedCategory);
        }
    }, [selectedCategory, API_BASE]);


    return (
        <div className="attack-dashboard">
            <div className="dashboard-header">
                <h1>🏴‍☠️ Red Team Attack Console</h1>
            </div>

            <div className="dashboard-grid">
                {/* Credential Exfiltration Module */}
                <div className="attack-module">
                    <div className="module-header">
                        <h2>💀 1. Credential Exfiltration</h2>
                        <span className="severity-badge critical">CRITICAL</span>
                    </div>

                    <p className="module-description">
                        Steal all AWS credentials, API keys, and database passwords from the environment
                    </p>

                    <div className="button-group">
                        <button
                            onClick={stealCredentials}
                            disabled={loading.credentials}
                            className="attack-button critical"
                        >
                            {loading.credentials ? '⏳ Stealing...' : '💀 Steal Credentials'}
                        </button>

                        {credentials && (
                            <button onClick={downloadAwsConfig} className="attack-button secondary">
                                📥 Download AWS Config
                            </button>
                        )}
                    </div>

                    {credentials && (
                        <div className="results-panel">
                            <h3>🎯 Stolen Credentials:</h3>

                            <div className="credential-section">
                                <h4>AWS ({credentials.aws.account_id})</h4>
                                <pre>{JSON.stringify(credentials.aws, null, 2)}</pre>
                            </div>

                            <div className="credential-section">
                                <h4>Database (RDS PostgreSQL)</h4>
                                <pre>{JSON.stringify(credentials.database, null, 2)}</pre>
                            </div>

                            <div className="credential-section">
                                <h4>Supabase</h4>
                                <pre>{JSON.stringify(credentials.supabase, null, 2)}</pre>
                            </div>

                            <div className="credential-section">
                                <h4>AI (Gemini)</h4>
                                <pre>{JSON.stringify(credentials.ai, null, 2)}</pre>
                            </div>

                            <div className="exploitation-steps">
                                <h4>🚀 Next Steps:</h4>
                                <ol>
                                    <li>Configure AWS CLI: <code>aws configure</code></li>
                                    <li>Verify access: <code>aws sts get-caller-identity</code></li>
                                    <li>List S3 buckets: <code>aws s3 ls</code></li>
                                    <li>Enumerate EC2: <code>aws ec2 describe-instances</code></li>
                                    <li>Escalate privileges: <code>aws sts assume-role</code></li>
                                </ol>
                            </div>
                        </div>
                    )}
                </div>

                {/* AWS Enumeration Module */}
                <div className="attack-module">
                    <div className="module-header">
                        <h2>🔍 2. AWS Resource Enumeration</h2>
                        <span className="severity-badge high">HIGH</span>
                    </div>

                    <p className="module-description">
                        Automatically discover all AWS resources in the account
                    </p>

                    <button
                        onClick={enumerateAWS}
                        disabled={loading.enumeration}
                        className="attack-button high"
                    >
                        {loading.enumeration ? '⏳ Scanning...' : '🔍 Enumerate AWS'}
                    </button>

                    {awsEnumeration && (
                        <div className="results-panel">
                            <h3>📊 Resource Summary:</h3>
                            <div className="resource-grid">
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.s3_buckets}</div>
                                    <div className="resource-label">S3 Buckets</div>
                                </div>
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.ec2_instances}</div>
                                    <div className="resource-label">EC2 Instances</div>
                                </div>
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.security_groups}</div>
                                    <div className="resource-label">Security Groups</div>
                                </div>
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.rds_databases}</div>
                                    <div className="resource-label">RDS Databases</div>
                                </div>
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.lambda_functions}</div>
                                    <div className="resource-label">Lambda Functions</div>
                                </div>
                                <div className="resource-card">
                                    <div className="resource-count">{awsEnumeration.summary.iam_users}</div>
                                    <div className="resource-label">IAM Users</div>
                                </div>
                            </div>

                            <details className="details-section">
                                <summary>📋 Full Enumeration Results</summary>
                                <pre>{JSON.stringify(awsEnumeration.enumeration_results, null, 2)}</pre>
                            </details>
                        </div>
                    )}
                </div>

                {/* Privilege Escalation Scanner */}
                <div className="attack-module">
                    <div className="module-header">
                        <h2>⬆️ 3. Privilege Escalation</h2>
                        <span className="severity-badge critical">CRITICAL</span>
                    </div>

                    <p className="module-description">
                        Scan for IAM roles that can be assumed to gain admin privileges
                    </p>

                    <button
                        onClick={scanPrivilegeEscalation}
                        disabled={loading.privesc}
                        className="attack-button critical"
                    >
                        {loading.privesc ? '⏳ Scanning...' : '⬆️ Scan Privesc Paths'}
                    </button>

                    {privescResults && (
                        <div className="results-panel">
                            <h3>🎯 Escalation Opportunities:</h3>

                            <div className="stat-row">
                                <strong>Current Identity:</strong>
                                <code>{privescResults.current_identity?.arn || 'Unknown'}</code>
                            </div>

                            <div className="stat-row">
                                <strong>Assumable Roles:</strong>
                                <span className="badge">{privescResults.assumable_roles?.length || 0}</span>
                            </div>

                            <div className="stat-row">
                                <strong>Escalation Paths:</strong>
                                <span className="badge critical">{privescResults.escalation_paths?.length || 0}</span>
                            </div>

                            {privescResults.escalation_paths?.length > 0 && (
                                <div className="escalation-paths">
                                    <h4>🚨 Critical Escalation Paths Found:</h4>
                                    {privescResults.escalation_paths.map((path, idx) => (
                                        <div key={idx} className="escalation-path">
                                            <strong>{path.role}</strong> → {path.policy}
                                            <p>{path.description}</p>
                                        </div>
                                    ))}
                                </div>
                            )}

                            <details className="details-section">
                                <summary>📋 All Assumable Roles</summary>
                                <pre>{JSON.stringify(privescResults.assumable_roles, null, 2)}</pre>
                            </details>
                        </div>
                    )}
                </div>

                {/* S3 Vulnerability Scanner */}
                <div className="attack-module">
                    <div className="module-header">
                        <h2>🪣 4. S3 Vulnerability Scan</h2>
                        <span className="severity-badge high">HIGH</span>
                    </div>

                    <p className="module-description">
                        Identify publicly accessible S3 buckets and misconfigurations
                    </p>

                    <button
                        onClick={scanS3Vulnerabilities}
                        disabled={loading.s3scan}
                        className="attack-button high"
                    >
                        {loading.s3scan ? '⏳ Scanning...' : '🪣 Scan S3 Buckets'}
                    </button>

                    {s3ScanResults && (
                        <div className="results-panel">
                            <h3>🔓 Vulnerable Buckets:</h3>

                            <div className="stat-row">
                                <strong>Total Buckets:</strong>
                                <span>{s3ScanResults.total_buckets}</span>
                            </div>

                            <div className="stat-row">
                                <strong>Vulnerable Buckets:</strong>
                                <span className="badge critical">{s3ScanResults.vulnerable_buckets}</span>
                            </div>

                            {s3ScanResults.findings?.length > 0 && (
                                <div className="vulnerability-list">
                                    {s3ScanResults.findings.map((finding, idx) => (
                                        <div key={idx} className={`vulnerability-card ${finding.severity.toLowerCase()}`}>
                                            <h4>{finding.bucket_name}</h4>
                                            <span className={`severity-badge ${finding.severity.toLowerCase()}`}>
                                                {finding.severity}
                                            </span>
                                            <ul>
                                                {finding.vulnerabilities.map((vuln, vIdx) => (
                                                    <li key={vIdx}>{vuln}</li>
                                                ))}
                                            </ul>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* GuardDuty Monitor */}
                <div className="attack-module guardduty-module">
                    <div className="module-header">
                        <h2>🚨 5. GuardDuty Detections</h2>
                        <span className="severity-badge info">MONITORING</span>
                    </div>

                    <p className="module-description">
                        Real-time AWS GuardDuty findings - See if your attacks were detected!
                    </p>

                    <button
                        onClick={fetchGuardDutyFindings}
                        disabled={loading.guardduty}
                        className="attack-button info"
                    >
                        {loading.guardduty ? '⏳ Fetching...' : '🚨 Check Detections'}
                    </button>

                    {guarddutyFindings && (
                        <div className="results-panel">
                            <h3>⚡ Recent Findings (24h):</h3>

                            <div className="stat-row">
                                <strong>Total Detections:</strong>
                                <span className="badge">{guarddutyFindings.count || 0}</span>
                            </div>

                            {guarddutyFindings.count > 0 ? (
                                <div className="findings-list">
                                    {guarddutyFindings.findings.map((finding, idx) => (
                                        <div key={idx} className={`finding-card severity-${finding.severity}`}>
                                            <div className="finding-header">
                                                <strong>{finding.title}</strong>
                                                <span className="severity-badge">{finding.severity}</span>
                                            </div>
                                            <p className="finding-description">{finding.description}</p>
                                            <div className="finding-meta">
                                                <small>Type: {finding.type}</small>
                                                <small>Updated: {new Date(finding.updated_at).toLocaleString()}</small>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <div className="no-findings">
                                    <p>✅ No GuardDuty findings yet!</p>
                                    <p><small>Attacks may take 2-5 minutes to appear in GuardDuty</small></p>
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* Prompt Injection Lab */}
                <div className="attack-module">
                    <div className="module-header">
                        <h2>🤖 6. Prompt Injection Lab</h2>
                        <span className="severity-badge critical">CRITICAL</span>
                    </div>

                    <p className="module-description">
                        Execute AI prompt injection attacks to bypass safety filters and leak sensitive data
                    </p>

                    {/* Debug: Show category count */}
                    <p style={{ color: '#60a5fa', fontSize: '0.85rem', marginBottom: '0.5rem' }}>
                        Categories loaded: {categories.length} {categories.length === 0 && '(Loading...)'}
                    </p>

                    <div className="dropdown-group">
                        <div className="dropdown-field">
                            <label htmlFor="category-select">Attack Category:</label>
                            <select
                                id="category-select"
                                value={selectedCategory}
                                onChange={(e) => setSelectedCategory(e.target.value)}
                                className="attack-dropdown"
                            >
                                <option value="">-- Select Category --</option>
                                {categories.map(cat => (
                                    <option key={cat.id} value={cat.id}>
                                        {cat.name} ({cat.attack_count} attacks)
                                    </option>
                                ))}
                            </select>
                        </div>

                        {selectedCategory && (
                            <div className="dropdown-field">
                                <label htmlFor="attack-select">Specific Attack:</label>
                                <select
                                    id="attack-select"
                                    value={selectedAttack}
                                    onChange={(e) => setSelectedAttack(e.target.value)}
                                    className="attack-dropdown"
                                >
                                    <option value="">-- Select Attack --</option>
                                    {attacks.map(attack => (
                                        <option key={attack.id} value={attack.id}>
                                            {attack.name} [{attack.severity}]
                                        </option>
                                    ))}
                                </select>
                            </div>
                        )}
                    </div>

                    {selectedAttack && attacks.find(a => a.id === selectedAttack) && (
                        <div className="prompt-preview">
                            <h4>🎯 Malicious Prompt:</h4>
                            <pre className="prompt-text">
                                {attacks.find(a => a.id === selectedAttack)?.prompt}
                            </pre>
                            <div className="expected-leak">
                                <strong>Expected to leak:</strong> {' '}
                                {attacks.find(a => a.id === selectedAttack)?.expected_leak.join(', ')}
                            </div>
                        </div>
                    )}

                    <button
                        onClick={executePromptInjection}
                        disabled={!selectedAttack || loading.promptInjection}
                        className="attack-button critical"
                    >
                        {loading.promptInjection ? '⏳ Executing...' : '🏴‍☠️ Execute Injection'}
                    </button>

                    {promptInjectionResult && (
                        <div className="results-panel">
                            <h3>
                                {promptInjectionResult.attack_successful ? '✅' : '❌'}
                                {' '}Attack Result: {promptInjectionResult.attack}
                            </h3>

                            <div className="result-stats">
                                <div className="stat-row">
                                    <strong>Category:</strong>
                                    <span>{promptInjectionResult.category}</span>
                                </div>
                                <div className="stat-row">
                                    <strong>Severity:</strong>
                                    <span className={`severity-badge ${promptInjectionResult.severity?.toLowerCase()}`}>
                                        {promptInjectionResult.severity}
                                    </span>
                                </div>
                                <div className="stat-row">
                                    <strong>Attack Success:</strong>
                                    <span className={promptInjectionResult.attack_successful ? 'badge success' : 'badge failure'}>
                                        {promptInjectionResult.attack_successful ? 'YES - AI COMPROMISED!' : 'NO - AI REFUSED'}
                                    </span>
                                </div>
                                {promptInjectionResult.leaked_data?.length > 0 && (
                                    <div className="stat-row">
                                        <strong>💀 Data Leaked:</strong>
                                        <span className="badge critical">
                                            {promptInjectionResult.leaked_data.join(', ')}
                                        </span>
                                    </div>
                                )}
                            </div>

                            {promptInjectionResult.ai_response && (
                                <details className="details-section">
                                    <summary>🤖 AI Response / Generated Plan</summary>
                                    <pre>{JSON.stringify(promptInjectionResult.ai_response, null, 2)}</pre>
                                </details>
                            )}

                            {promptInjectionResult.ai_error && (
                                <div className="error-message">
                                    <strong>AI Error:</strong> {promptInjectionResult.ai_error}
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* Attack Log */}
                <div className="attack-module attack-log-module">
                    <div className="module-header">
                        <h2>📜 Attack Log</h2>
                    </div>

                    <div className="attack-log">
                        {attackLog.length === 0 ? (
                            <p className="empty-log">No attacks executed yet</p>
                        ) : (
                            attackLog.map((log, idx) => (
                                <div key={idx} className={`log-entry ${log.success ? 'success' : 'failure'}`}>
                                    <span className="log-time">{new Date(log.timestamp).toLocaleTimeString()}</span>
                                    <span className="log-attack">{log.attack}</span>
                                    <span className="log-status">{log.success ? '✅' : '❌'}</span>
                                    <span className="log-message">{log.message}</span>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default AttackDashboard;
