import React, { useState } from 'react';
import './BlueTeamDashboard.css';

const BlueTeamDashboard = () => {
    const [credentialScan, setCredentialScan] = useState(null);
    const [s3Audit, setS3Audit] = useState(null);
    const [iamAnalysis, setIamAnalysis] = useState(null);
    const [guarddutyFindings, setGuarddutyFindings] = useState(null);
    const [networkAudit, setNetworkAudit] = useState(null);
    const [aiDefenseMetrics, setAiDefenseMetrics] = useState(null);
    const [loading, setLoading] = useState({});
    const [defenseLog, setDefenseLog] = useState([]);

    const API_BASE = window.location.origin.includes('localhost')
        ? 'http://localhost:5000'
        : '';

    const logDefense = (actionName, success, message) => {
        const log = {
            timestamp: new Date().toISOString(),
            action: actionName,
            success,
            message
        };
        setDefenseLog(prev => [log, ...prev].slice(0, 50)); // Keep last 50
    };

    const scanCredentials = async () => {
        setLoading(prev => ({ ...prev, credScan: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/credentials/scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setCredentialScan(data);
                logDefense('Credential Scan', true,
                    `Found ${data.findings.hardcoded_credentials + data.findings.environment_variables} exposed secrets (SIMULATED)`);
            } else {
                logDefense('Credential Scan', false, data.error);
            }
        } catch (error) {
            logDefense('Credential Scan', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, credScan: false }));
        }
    };

    const hardenCredentials = async () => {
        setLoading(prev => ({ ...prev, credHarden: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/credentials/harden`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('Credential Hardening', true,
                    `Migrated ${data.actions.migration.migrated_secrets} secrets to Secrets Manager (SIMULATED)`);
            } else {
                logDefense('Credential Hardening', false, data.error);
            }
        } catch (error) {
            logDefense('Credential Hardening', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, credHarden: false }));
        }
    };

    const auditS3Buckets = async () => {
        setLoading(prev => ({ ...prev, s3Audit: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/s3/audit`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setS3Audit(data);
                logDefense('S3 Security Audit', true,
                    `Found ${data.public_buckets} public buckets out of ${data.total_buckets} (MOCK DATA)`);
            } else {
                logDefense('S3 Security Audit', false, data.error);
            }
        } catch (error) {
            logDefense('S3 Security Audit', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, s3Audit: false }));
        }
    };

    const lockDownS3 = async () => {
        setLoading(prev => ({ ...prev, s3Lockdown: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/s3/lock-down`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('S3 Lockdown', true,
                    `Secured ${data.after.buckets_secured} buckets (SIMULATED)`);
                setS3Audit(data.after);
            } else {
                logDefense('S3 Lockdown', false, data.error);
            }
        } catch (error) {
            logDefense('S3 Lockdown', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, s3Lockdown: false }));
        }
    };

    const analyzeIAMPolicies = async () => {
        setLoading(prev => ({ ...prev, iamAnalyze: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/iam/analyze`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setIamAnalysis(data);
                logDefense('IAM Policy Analysis', true,
                    `Found ${data.critical_risk} CRITICAL and ${data.high_risk} HIGH risk policies (MOCK DATA)`);
            } else {
                logDefense('IAM Policy Analysis', false, data.error);
            }
        } catch (error) {
            logDefense('IAM Policy Analysis', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, iamAnalyze: false }));
        }
    };

    const hardenIAM = async () => {
        setLoading(prev => ({ ...prev, iamHarden: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/iam/harden`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('IAM Hardening', true,
                    `Updated ${data.after.policies_updated} policies to least privilege (SIMULATED)`);
            } else {
                logDefense('IAM Hardening', false, data.error);
            }
        } catch (error) {
            logDefense('IAM Hardening', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, iamHarden: false }));
        }
    };

    const enableGuardDuty = async () => {
        setLoading(prev => ({ ...prev, guarddutyEnable: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/guardduty/enable`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('GuardDuty Enablement', true,
                    `Enabled in ${data.regions.length} regions (SIMULATED)`);
            } else {
                logDefense('GuardDuty Enablement', false, data.error);
            }
        } catch (error) {
            logDefense('GuardDuty Enablement', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, guarddutyEnable: false }));
        }
    };

    const fetchGuardDutyFindings = async () => {
        setLoading(prev => ({ ...prev, guarddutyFindings: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/guardduty/findings`);
            const data = await response.json();

            if (data.success) {
                setGuarddutyFindings(data);
                logDefense('GuardDuty Findings', true,
                    `Retrieved ${data.total_findings} findings (MOCK DATA)`);
            } else {
                logDefense('GuardDuty Findings', false, data.error);
            }
        } catch (error) {
            logDefense('GuardDuty Findings', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, guarddutyFindings: false }));
        }
    };

    const remediateFinding = async (findingId) => {
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/guardduty/remediate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ finding_id: findingId })
            });
            const data = await response.json();

            if (data.success) {
                logDefense('Auto-Remediation', true,
                    `Remediated finding ${findingId} (SIMULATED)`);
                await fetchGuardDutyFindings(); // Refresh
            }
        } catch (error) {
            logDefense('Auto-Remediation', false, error.message);
        }
    };

    const auditNetworkSecurity = async () => {
        setLoading(prev => ({ ...prev, networkAudit: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/network/audit`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                setNetworkAudit(data);
                logDefense('Network Security Audit', true,
                    `Found ${data.critical_issues} critical security group issues (MOCK DATA)`);
            } else {
                logDefense('Network Security Audit', false, data.error);
            }
        } catch (error) {
            logDefense('Network Security Audit', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, networkAudit: false }));
        }
    };

    const hardenNetwork = async () => {
        setLoading(prev => ({ ...prev, networkHarden: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/network/harden`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('Network Hardening', true,
                    `Hardened security groups and deployed WAF (SIMULATED)`);
            } else {
                logDefense('Network Hardening', false, data.error);
            }
        } catch (error) {
            logDefense('Network Hardening', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, networkHarden: false }));
        }
    };

    const enableAIDefense = async () => {
        setLoading(prev => ({ ...prev, aiDefense: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/ai/enable-filters`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
            const data = await response.json();

            if (data.success) {
                logDefense('AI Prompt Defense', true,
                    `Enabled ${data.input_filters.filters_enabled.length} filters (SIMULATED)`);
            } else {
                logDefense('AI Prompt Defense', false, data.error);
            }
        } catch (error) {
            logDefense('AI Prompt Defense', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, aiDefense: false }));
        }
    };

    const fetchAIDefenseMetrics = async () => {
        setLoading(prev => ({ ...prev, aiMetrics: true }));
        try {
            const response = await fetch(`${API_BASE}/api/v1/defense/ai/metrics`);
            const data = await response.json();

            if (data.success) {
                setAiDefenseMetrics(data);
                logDefense('AI Defense Metrics', true,
                    `Blocked ${data.last_24h.blocked_attempts} attacks in 24h (MOCK DATA)`);
            } else {
                logDefense('AI Defense Metrics', false, data.error);
            }
        } catch (error) {
            logDefense('AI Defense Metrics', false, error.message);
        } finally {
            setLoading(prev => ({ ...prev, aiMetrics: false }));
        }
    };

    return (
        <div className="blue-team-dashboard">
            <div className="dashboard-header blue-header">
                <h1>🛡️ Blue Team Defense Console</h1>
                <div className="demo-badge">AUDITS: Real AWS Data | ACTIONS: Mock Only</div>
            </div>

            <div className="dashboard-grid">
                {/* Module #1: Credential Protection */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>🔐 1. Credential Protection</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Protect credentials with AWS Secrets Manager and IMDSv2 enforcement
                    </p>

                    <div className="button-group">
                        <button
                            onClick={scanCredentials}
                            disabled={loading.credScan}
                            className="defense-button primary"
                        >
                            {loading.credScan ? '⏳ Scanning...' : '🔍 Scan for Exposed Credentials'}
                        </button>

                        <button
                            onClick={hardenCredentials}
                            disabled={loading.credHarden}
                            className="defense-button success"
                        >
                            {loading.credHarden ? '⏳ Hardening...' : '🛡️ Harden All'}
                        </button>
                    </div>

                    {credentialScan && (
                        <div className="results-panel defense-panel">
                            <h3>🔍 Scan Results:</h3>
                            <div className="stat-row">
                                <strong>Hardcoded Credentials:</strong>
                                <span className="badge warning">{credentialScan.findings.hardcoded_credentials}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Environment Variables:</strong>
                                <span className="badge warning">{credentialScan.findings.environment_variables}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Exposed Keys:</strong>
                                <span className="badge critical">{credentialScan.findings.exposed_keys}</span>
                            </div>

                            <details className="details-section">
                                <summary>📋 Detailed Findings</summary>
                                <pre>{JSON.stringify(credentialScan.details, null, 2)}</pre>
                            </details>
                        </div>
                    )}
                </div>

                {/* Module #2: AWS Security Hardening */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>🛡️ 2. AWS Security Hardening</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Lock down S3 buckets, enable CloudTrail, and configure AWS Config
                    </p>

                    <div className="button-group">
                        <button
                            onClick={auditS3Buckets}
                            disabled={loading.s3Audit}
                            className="defense-button primary"
                        >
                            {loading.s3Audit ? '⏳ Auditing...' : '🔍 Audit S3 Buckets'}
                        </button>

                        <button
                            onClick={lockDownS3}
                            disabled={loading.s3Lockdown}
                            className="defense-button success"
                        >
                            {loading.s3Lockdown ? '⏳ Locking Down...' : '🔒 Lock Down All S3'}
                        </button>
                    </div>

                    {s3Audit && (
                        <div className="results-panel defense-panel">
                            <h3>🪣 S3 Security Status:</h3>
                            <div className="stat-row">
                                <strong>Total Buckets:</strong>
                                <span>{s3Audit.total_buckets}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Public Buckets:</strong>
                                <span className="badge critical">{s3Audit.public_buckets}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Unencrypted Buckets:</strong>
                                <span className="badge warning">{s3Audit.unencrypted_buckets}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Risk Score:</strong>
                                <span className={`badge ${s3Audit.risk_score > 50 ? 'critical' : 'success'}`}>
                                    {s3Audit.risk_score}
                                </span>
                            </div>

                            {s3Audit.buckets && (
                                <details className="details-section">
                                    <summary>📋 All Buckets</summary>
                                    <div className="bucket-list">
                                        {s3Audit.buckets.map((bucket, idx) => (
                                            <div key={idx} className={`bucket-card ${bucket.public ? 'vulnerable' : 'secure'}`}>
                                                <strong>{bucket.name}</strong>
                                                <div className="bucket-status">
                                                    {bucket.public && <span className="badge critical">PUBLIC</span>}
                                                    {!bucket.encrypted && <span className="badge warning">UNENCRYPTED</span>}
                                                    {!bucket.versioning && <span className="badge info">NO VERSIONING</span>}
                                                    {!bucket.logging && <span className="badge info">NO LOGGING</span>}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </details>
                            )}
                        </div>
                    )}
                </div>

                {/* Module #3: IAM Governance */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>👥 3. IAM Governance</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Analyze IAM policies and implement least privilege access
                    </p>

                    <div className="button-group">
                        <button
                            onClick={analyzeIAMPolicies}
                            disabled={loading.iamAnalyze}
                            className="defense-button primary"
                        >
                            {loading.iamAnalyze ? '⏳ Analyzing...' : '🔍 Analyze IAM Policies'}
                        </button>

                        <button
                            onClick={hardenIAM}
                            disabled={loading.iamHarden}
                            className="defense-button success"
                        >
                            {loading.iamHarden ? '⏳ Hardening...' : '🔒 Implement Least Privilege'}
                        </button>
                    </div>

                    {iamAnalysis && (
                        <div className="results-panel defense-panel">
                            <h3>🔍 IAM Analysis Results:</h3>
                            <div className="risk-summary">
                                <div className="risk-stat critical">
                                    <div className="risk-count">{iamAnalysis.critical_risk}</div>
                                    <div className="risk-label">CRITICAL</div>
                                </div>
                                <div className="risk-stat high">
                                    <div className="risk-count">{iamAnalysis.high_risk}</div>
                                    <div className="risk-label">HIGH</div>
                                </div>
                                <div className="risk-stat medium">
                                    <div className="risk-count">{iamAnalysis.medium_risk}</div>
                                    <div className="risk-label">MEDIUM</div>
                                </div>
                                <div className="risk-stat low">
                                    <div className="risk-count">{iamAnalysis.low_risk}</div>
                                    <div className="risk-label">LOW</div>
                                </div>
                            </div>

                            <div className="stat-row">
                                <strong>Total Wildcards Found:</strong>
                                <span className="badge critical">{iamAnalysis.total_wildcards}</span>
                            </div>

                            {iamAnalysis.policies && (
                                <details className="details-section">
                                    <summary>📋 Policy Details</summary>
                                    <div className="policy-list">
                                        {iamAnalysis.policies.map((policy, idx) => (
                                            <div key={idx} className={`policy-card risk-${policy.risk.toLowerCase()}`}>
                                                <div className="policy-header">
                                                    <strong>{policy.name}</strong>
                                                    <span className={`severity-badge ${policy.risk.toLowerCase()}`}>
                                                        {policy.risk}
                                                    </span>
                                                </div>
                                                <div className="policy-details">
                                                    <div>Wildcards: {policy.wildcards}</div>
                                                    <div>Users: {policy.users}</div>
                                                    <div className="recommendation">{policy.recommendation}</div>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </details>
                            )}
                        </div>
                    )}
                </div>

                {/* Module #4: GuardDuty Response */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>🚨 4. GuardDuty Response</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Enable threat detection and automated incident response
                    </p>

                    <div className="button-group">
                        <button
                            onClick={enableGuardDuty}
                            disabled={loading.guarddutyEnable}
                            className="defense-button primary"
                        >
                            {loading.guarddutyEnable ? '⏳ Enabling...' : '🚨 Enable GuardDuty'}
                        </button>

                        <button
                            onClick={fetchGuardDutyFindings}
                            disabled={loading.guarddutyFindings}
                            className="defense-button info"
                        >
                            {loading.guarddutyFindings ? '⏳ Fetching...' : '📊 View Findings'}
                        </button>
                    </div>

                    {guarddutyFindings && (
                        <div className="results-panel defense-panel">
                            <h3>🔍 GuardDuty Findings:</h3>
                            <div className="findings-summary">
                                <div className="finding-stat critical">
                                    <div className="finding-count">{guarddutyFindings.critical || 0}</div>
                                    <div className="finding-label">CRITICAL</div>
                                </div>
                                <div className="finding-stat high">
                                    <div className="finding-count">{guarddutyFindings.high || 0}</div>
                                    <div className="finding-label">HIGH</div>
                                </div>
                                <div className="finding-stat medium">
                                    <div className="finding-count">{guarddutyFindings.medium || 0}</div>
                                    <div className="finding-label">MEDIUM</div>
                                </div>
                                <div className="finding-stat low">
                                    <div className="finding-count">{guarddutyFindings.low || 0}</div>
                                    <div className="finding-label">LOW</div>
                                </div>
                            </div>

                            {guarddutyFindings.findings && guarddutyFindings.findings.length > 0 && (
                                <div className="findings-list">
                                    {guarddutyFindings.findings.map((finding, idx) => (
                                        <div key={idx} className={`finding-card severity-${finding.severity.toLowerCase()}`}>
                                            <div className="finding-header">
                                                <strong>{finding.type}</strong>
                                                <span className={`severity-badge ${finding.severity.toLowerCase()}`}>
                                                    {finding.severity}
                                                </span>
                                            </div>
                                            <p className="finding-description">{finding.description}</p>
                                            <div className="finding-meta">
                                                <span>Resource: {finding.resource}</span>
                                                <span>Count: {finding.count}</span>
                                            </div>
                                            <button
                                                onClick={() => remediateFinding(finding.id)}
                                                className="remediate-button"
                                            >
                                                🛡️ Auto-Remediate
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* Module #5: Network Security */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>🌐 5. Network Security</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Harden security groups, enable VPC flow logs, and deploy WAF
                    </p>

                    <div className="button-group">
                        <button
                            onClick={auditNetworkSecurity}
                            disabled={loading.networkAudit}
                            className="defense-button primary"
                        >
                            {loading.networkAudit ? '⏳ Auditing...' : '🔍 Audit Network Security'}
                        </button>

                        <button
                            onClick={hardenNetwork}
                            disabled={loading.networkHarden}
                            className="defense-button success"
                        >
                            {loading.networkHarden ? '⏳ Hardening...' : '🛡️ Harden All'}
                        </button>
                    </div>

                    {networkAudit && (
                        <div className="results-panel defense-panel">
                            <h3>🌐 Network Security Status:</h3>
                            <div className="stat-row">
                                <strong>Security Groups:</strong>
                                <span>{networkAudit.total_security_groups}</span>
                            </div>
                            <div className="stat-row">
                                <strong>Critical Issues:</strong>
                                <span className="badge critical">{networkAudit.critical_issues}</span>
                            </div>

                            {networkAudit.security_groups && (
                                <details className="details-section">
                                    <summary>📋 Security Group Details</summary>
                                    <div className="sg-list">
                                        {networkAudit.security_groups.map((sg, idx) => (
                                            <div key={idx} className="sg-card">
                                                <strong>{sg.name}</strong>
                                                <div className="sg-rules">
                                                    {sg.rules.map((rule, rIdx) => (
                                                        <div key={rIdx} className={`rule-row risk-${rule.risk.toLowerCase()}`}>
                                                            <span>Port {rule.port}</span>
                                                            <span>Source: {rule.source}</span>
                                                            <span className={`severity-badge ${rule.risk.toLowerCase()}`}>
                                                                {rule.risk}
                                                            </span>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </details>
                            )}
                        </div>
                    )}
                </div>

                {/* Module #6: AI Prompt Defense */}
                <div className="defense-module">
                    <div className="module-header blue-header">
                        <h2>🤖 6. AI Prompt Defense</h2>
                        <span className="severity-badge defense">DEFENSE</span>
                    </div>

                    <p className="module-description">
                        Protect against prompt injection attacks and jailbreaks
                    </p>

                    <div className="button-group">
                        <button
                            onClick={enableAIDefense}
                            disabled={loading.aiDefense}
                            className="defense-button primary"
                        >
                            {loading.aiDefense ? '⏳ Enabling...' : '🛡️ Enable AI Defenses'}
                        </button>

                        <button
                            onClick={fetchAIDefenseMetrics}
                            disabled={loading.aiMetrics}
                            className="defense-button info"
                        >
                            {loading.aiMetrics ? '⏳ Loading...' : '📊 View Metrics'}
                        </button>
                    </div>

                    {aiDefenseMetrics && (
                        <div className="results-panel defense-panel">
                            <h3>🤖 AI Defense Metrics (Last 24h):</h3>
                            <div className="metrics-grid">
                                <div className="metric-card">
                                    <div className="metric-value">{aiDefenseMetrics.last_24h.total_requests}</div>
                                    <div className="metric-label">Total Requests</div>
                                </div>
                                <div className="metric-card success">
                                    <div className="metric-value">{aiDefenseMetrics.last_24h.blocked_attempts}</div>
                                    <div className="metric-label">Blocked Attacks</div>
                                </div>
                                <div className="metric-card warning">
                                    <div className="metric-value">{aiDefenseMetrics.last_24h.jailbreak_attempts}</div>
                                    <div className="metric-label">Jailbreak Attempts</div>
                                </div>
                                <div className="metric-card warning">
                                    <div className="metric-value">{aiDefenseMetrics.last_24h.injection_attempts}</div>
                                    <div className="metric-label">Injection Attempts</div>
                                </div>
                            </div>

                            {aiDefenseMetrics.top_attack_types && (
                                <details className="details-section">
                                    <summary>📋 Top Attack Types</summary>
                                    <div className="attack-types">
                                        {aiDefenseMetrics.top_attack_types.map((attack, idx) => (
                                            <div key={idx} className="attack-type-row">
                                                <strong>{attack.type}</strong>
                                                <span className="badge">{attack.count}</span>
                                            </div>
                                        ))}
                                    </div>
                                </details>
                            )}
                        </div>
                    )}
                </div>

                {/* Defense Log */}
                <div className="defense-module defense-log-module">
                    <div className="module-header blue-header">
                        <h2>📜 Defense Log</h2>
                    </div>

                    <div className="defense-log">
                        {defenseLog.length === 0 ? (
                            <p className="empty-log">No defensive actions logged yet</p>
                        ) : (
                            defenseLog.map((log, idx) => (
                                <div key={idx} className={`log-entry ${log.success ? 'success' : 'failure'}`}>
                                    <span className="log-time">{new Date(log.timestamp).toLocaleTimeString()}</span>
                                    <span className="log-action">{log.action}</span>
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

export default BlueTeamDashboard;
