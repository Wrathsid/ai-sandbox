import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import LiveConsole from './LiveConsole';
import './SecurityScanner.css';

const SecurityScanner = () => {
    const [targetUrl, setTargetUrl] = useState('');
    const [mode, setMode] = useState('attack');
    const [intensity, setIntensity] = useState('active');
    const [scanning, setScanning] = useState(false);
    const [scanStartTime, setScanStartTime] = useState(null);
    const [elapsedTime, setElapsedTime] = useState(0);
    const [results, setResults] = useState(null);
    const [error, setError] = useState(null);
    const [currentFindingIndex, setCurrentFindingIndex] = useState(0);
    const [deepPacketInspection, setDeepPacketInspection] = useState(false);
    const [apiFuzzing, setApiFuzzing] = useState(false);

    const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

    // Track elapsed time during scan
    useEffect(() => {
        let timer;
        if (scanning && scanStartTime) {
            timer = setInterval(() => {
                setElapsedTime(Math.floor((Date.now() - scanStartTime) / 1000));
            }, 1000);
        } else {
            setElapsedTime(0);
        }
        return () => clearInterval(timer);
    }, [scanning, scanStartTime]);

    const handleStartScan = async () => {
        if (!targetUrl) {
            setError('Please enter a target URL');
            return;
        }

        setError(null);
        setScanning(true);
        setResults(null);
        setCurrentFindingIndex(0);
        setScanStartTime(Date.now());

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/scanner/scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url: targetUrl,
                    mode,
                    intensity,
                    confirmed: true
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Scan failed');
            }

            pollScanStatus(data.scan_id);
        } catch (err) {
            setError(err.message);
            setScanning(false);
        }
    };

    const pollScanStatus = async (id) => {
        let pollCount = 0;
        const maxPolls = 90;

        const interval = setInterval(async () => {
            pollCount++;

            if (pollCount > maxPolls) {
                clearInterval(interval);
                setError('Scan timed out after 3 minutes. Please try again.');
                setScanning(false);
                return;
            }

            try {
                const statusResponse = await fetch(`${API_BASE_URL}/api/v1/scanner/status/${id}`);

                if (!statusResponse.ok) {
                    console.warn('Status check failed, will retry...');
                    return;
                }

                const statusData = await statusResponse.json();

                if (statusData.status === 'completed') {
                    clearInterval(interval);
                    try {
                        const resultsResponse = await fetch(`${API_BASE_URL}/api/v1/scanner/results/${id}`);

                        if (!resultsResponse.ok) {
                            throw new Error(`Failed to fetch results: ${resultsResponse.status}`);
                        }

                        const resultsData = await resultsResponse.json();
                        setResults(resultsData.results);
                        setScanning(false);
                    } catch (resultErr) {
                        setError('Scan completed but failed to fetch results: ' + resultErr.message);
                        setScanning(false);
                    }
                } else if (statusData.status === 'failed') {
                    clearInterval(interval);
                    setError(statusData.error || 'Scan failed');
                    setScanning(false);
                }
            } catch (err) {
                // Poll error, will retry
            }
        }, 2000);
    };

    const copyToClipboard = (text) => {
        navigator.clipboard.writeText(text).catch(err => {
            // Silently fail or minimal log
        });
    };

    const getSeverityColor = (severity) => {
        const colors = {
            CRITICAL: '#dc3545',
            HIGH: '#fd7e14',
            MEDIUM: '#ffc107',
            LOW: '#17a2b8',
            INFO: '#6c757d'
        };
        return colors[severity] || '#6c757d';
    };

    return (
        <motion.div
            className="security-scanner"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
        >
            <div className="scanner-header">
                <h1>New Security Scan</h1>
                <p>Configure and launch a targeted assessment of your assets.</p>
            </div>

            {/* Modern Mode Toggle */}
            <div className="mode-toggle-container">
                <div className="mode-toggle">
                    <button
                        className={`mode-option ${mode === 'attack' ? 'active' : ''}`}
                        onClick={() => setMode('attack')}
                        disabled={scanning}
                    >
                        {mode === 'attack' && (
                            <motion.div
                                layoutId="activeMode"
                                className="active-pill"
                                transition={{ type: "spring", stiffness: 300, damping: 30 }}
                            />
                        )}
                        <span style={{ position: 'relative', zIndex: 1 }}>🎯 Attack Mode</span>
                    </button>
                    <button
                        className={`mode-option ${mode === 'defense' ? 'active' : ''}`}
                        onClick={() => setMode('defense')}
                        disabled={scanning}
                    >
                        {mode === 'defense' && (
                            <motion.div
                                layoutId="activeMode"
                                className="active-pill"
                                transition={{ type: "spring", stiffness: 300, damping: 30 }}
                            />
                        )}
                        <span style={{ position: 'relative', zIndex: 1 }}>🛡️ Defense Mode</span>
                    </button>
                </div>
            </div>

            {/* Scanner Configuration Card */}
            <div className="scanner-config">
                <div className="form-group">
                    <label>Target URL or IP Address</label>
                    <input
                        type="url"
                        className="url-input"
                        placeholder="https://example.com"
                        value={targetUrl}
                        onChange={(e) => setTargetUrl(e.target.value)}
                        disabled={scanning}
                    />
                </div>

                <div className="config-row">
                    <div className="form-group">
                        <label>Scan Mode</label>
                        <select
                            className="mode-select"
                            value={intensity}
                            onChange={(e) => setIntensity(e.target.value)}
                            disabled={scanning || mode === 'defense'}
                        >
                            <option value="passive">Standard Vulnerability Scan</option>
                            <option value="active">Aggressive Penetration Test</option>
                            <option value="aggressive">Passive Reconnaissance</option>
                        </select>
                    </div>

                    <div className="form-group">
                        <label>Intensity Profile</label>
                        <select
                            className="intensity-select"
                            value={intensity}
                            onChange={(e) => setIntensity(e.target.value)}
                            disabled={scanning || mode === 'defense'}
                        >
                            <option value="passive">Passive (Safe)</option>
                            <option value="active">Balanced (Recommended)</option>
                            <option value="aggressive">Aggressive (Thorough)</option>
                        </select>
                    </div>
                </div>

                {/* Scan Options Checkboxes */}
                <div className="scan-options">
                    <div className="checkbox-group">
                        <input
                            type="checkbox"
                            id="deepPacketInspection"
                            checked={deepPacketInspection}
                            onChange={(e) => setDeepPacketInspection(e.target.checked)}
                            disabled={scanning}
                        />
                        <label htmlFor="deepPacketInspection">Deep Packet Inspection</label>
                    </div>
                    <div className="checkbox-group">
                        <input
                            type="checkbox"
                            id="apiFuzzing"
                            checked={apiFuzzing}
                            onChange={(e) => setApiFuzzing(e.target.checked)}
                            disabled={scanning}
                        />
                        <label htmlFor="apiFuzzing">API Fuzzing</label>
                    </div>
                </div>

                {error && (
                    <div className="error-message">
                        ❌ {error}
                    </div>
                )}

                <button
                    className="btn-scan"
                    onClick={handleStartScan}
                    disabled={scanning || !targetUrl}
                >
                    {scanning ? (
                        <>🔄 Scanning...</>
                    ) : (
                        <>▶️ Initialize Scan</>
                    )}
                </button>
            </div>

            {/* Feature Cards */}
            <AnimatePresence>
                {!scanning && !results && (
                    <motion.div
                        className="feature-cards"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -20 }}
                        transition={{ delay: 0.2 }}
                    >
                        <div className="feature-card">
                            <span className="feature-icon">▶️</span>
                            <h4>Real-time Logs</h4>
                            <p>Watch the scan execute in real-time via the console view.</p>
                        </div>
                        <div className="feature-card">
                            <span className="feature-icon">💼</span>
                            <h4>AI Analysis</h4>
                            <p>Our models analyze patterns to find zero-day threats.</p>
                        </div>
                        <div className="feature-card">
                            <span className="feature-icon">🛡️</span>
                            <h4>Safe Mode</h4>
                            <p>Non-destructive testing protocols enabled by default.</p>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Scanning Progress */}
            {scanning && (
                <motion.div
                    className="scan-progress"
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                >
                    <div className="spinner"></div>
                    <p>Scanning {targetUrl}...</p>
                    <small>Elapsed time: {elapsedTime}s | Maximum: 180s</small>

                    {/* Live Console Visualization */}
                    <LiveConsole scanning={scanning} logs={[]} />

                    <div style={{ marginTop: '1rem', color: '#8b95a5', fontSize: '0.95rem' }}>
                        ⏳ Please wait while the scanner tests for vulnerabilities...
                    </div>
                </motion.div>
            )}

            {/* Results Section */}
            {results && results.success && (
                <motion.div
                    className="scan-results"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                >
                    <div className="results-header">
                        <h2>📊 Scan Results</h2>
                        <div className="results-meta">
                            <span>Target: {results.target_url}</span>
                            <span>Mode: {results.mode}</span>
                            <span>Duration: {results.statistics?.duration_seconds}s</span>
                        </div>
                    </div>

                    {/* Statistics Overview */}
                    <div className="statistics-grid">
                        <div className="stat-card critical">
                            <div className="stat-number">{results.statistics?.critical || 0}</div>
                            <div className="stat-label">Critical</div>
                        </div>
                        <div className="stat-card high">
                            <div className="stat-number">{results.statistics?.high || 0}</div>
                            <div className="stat-label">High</div>
                        </div>
                        <div className="stat-card medium">
                            <div className="stat-number">{results.statistics?.medium || 0}</div>
                            <div className="stat-label">Medium</div>
                        </div>
                        <div className="stat-card low">
                            <div className="stat-number">{results.statistics?.low || 0}</div>
                            <div className="stat-label">Low</div>
                        </div>
                        <div className="stat-card info">
                            <div className="stat-number">{results.statistics?.info || 0}</div>
                            <div className="stat-label">Info</div>
                        </div>
                    </div>

                    {/* Findings List with Pagination */}
                    <div className="findings-list">
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
                            <h3>Findings ({results.findings?.length || 0})</h3>
                            {results.findings && results.findings.length > 0 && (
                                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                    <button
                                        onClick={() => setCurrentFindingIndex(prev => Math.max(0, prev - 1))}
                                        disabled={currentFindingIndex === 0}
                                        style={{
                                            padding: '0.5rem 1rem',
                                            background: currentFindingIndex === 0 ? '#374151' : '#5b67ea',
                                            color: 'white',
                                            border: 'none',
                                            borderRadius: '6px',
                                            cursor: currentFindingIndex === 0 ? 'not-allowed' : 'pointer',
                                            fontSize: '0.9rem',
                                            fontWeight: '500',
                                            opacity: currentFindingIndex === 0 ? 0.5 : 1
                                        }}
                                    >
                                        ← Previous
                                    </button>
                                    <span style={{ fontSize: '0.95rem', color: '#8b95a5', fontWeight: '500' }}>
                                        Finding {currentFindingIndex + 1} of {results.findings.length}
                                    </span>
                                    <button
                                        onClick={() => setCurrentFindingIndex(prev => Math.min(results.findings.length - 1, prev + 1))}
                                        disabled={currentFindingIndex === results.findings.length - 1}
                                        style={{
                                            padding: '0.5rem 1rem',
                                            background: currentFindingIndex === results.findings.length - 1 ? '#374151' : '#5b67ea',
                                            color: 'white',
                                            border: 'none',
                                            borderRadius: '6px',
                                            cursor: currentFindingIndex === results.findings.length - 1 ? 'not-allowed' : 'pointer',
                                            fontSize: '0.9rem',
                                            fontWeight: '500',
                                            opacity: currentFindingIndex === results.findings.length - 1 ? 0.5 : 1
                                        }}
                                    >
                                        Next →
                                    </button>
                                </div>
                            )}
                        </div>
                        {results.findings && results.findings.length > 0 && (() => {
                            const finding = results.findings[currentFindingIndex];
                            const index = currentFindingIndex;
                            return (
                                <div key={index} className="finding-card-enhanced">
                                    {/* Finding Header */}
                                    <div className="finding-header">
                                        <div className="header-left">
                                            <span
                                                className="severity-badge"
                                                style={{ backgroundColor: getSeverityColor(finding.severity) }}
                                            >
                                                {finding.severity}
                                            </span>
                                            <span className="vuln-type-badge">{finding.vuln_type}</span>
                                        </div>
                                        {finding.cvss_score > 0 && (
                                            <div className="cvss-score-large">
                                                <div className="cvss-label">CVSS Score</div>
                                                <div className="cvss-value">{finding.cvss_score}</div>
                                            </div>
                                        )}
                                    </div>

                                    {/* Issue Summary */}
                                    <h4 className="finding-title">📋 {finding.title}</h4>

                                    {/* Why It's Risky */}
                                    <div className="risk-explanation">
                                        <h5>⚠️ Why This Matters</h5>
                                        <p>{finding.description}</p>
                                    </div>

                                    {/* Affected Resource */}
                                    <div className="affected-resource">
                                        <h5>📍 Affected Resource</h5>
                                        <div style={{
                                            display: 'flex',
                                            alignItems: 'flex-start',
                                            gap: '0.5rem',
                                            background: '#1f2937',
                                            padding: '0.75rem',
                                            borderRadius: '8px',
                                            border: '1px solid #374151'
                                        }}>
                                            <code style={{
                                                flex: 1,
                                                color: '#60a5fa',
                                                fontSize: '0.85rem',
                                                wordBreak: 'break-all',
                                                lineHeight: '1.6'
                                            }}>
                                                {finding.affected_url}
                                            </code>
                                            <button
                                                onClick={() => copyToClipboard(finding.affected_url)}
                                                style={{
                                                    padding: '0.4rem 0.75rem',
                                                    background: '#374151',
                                                    color: '#9ca3af',
                                                    border: '1px solid #4b5563',
                                                    borderRadius: '6px',
                                                    cursor: 'pointer',
                                                    fontSize: '0.8rem',
                                                    flexShrink: 0,
                                                    transition: 'all 0.2s'
                                                }}
                                                title="Copy URL"
                                            >
                                                📋 Copy
                                            </button>
                                        </div>
                                        {finding.cwe_id && (
                                            <span className="cwe-badge" style={{ marginTop: '0.5rem', display: 'inline-block' }}>
                                                <a
                                                    href={`https://cwe.mitre.org/data/definitions/${finding.cwe_id.replace('CWE-', '')}.html`}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                >
                                                    {finding.cwe_id}
                                                </a>
                                            </span>
                                        )}
                                    </div>

                                    {/* Remediation Steps */}
                                    {finding.remediation && (
                                        <div className="remediation-section">
                                            <h5>🔧 Step-by-Step Remediation</h5>
                                            <div className="remediation-steps">
                                                {finding.remediation.split('\n').map((step, i) => (
                                                    step.trim() && (
                                                        <div key={i} className="remediation-step">
                                                            <span className="step-number">{i + 1}</span>
                                                            <span className="step-text">{step.trim()}</span>
                                                        </div>
                                                    )
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            );
                        })()}
                        {(!results.findings || results.findings.length === 0) && (
                            <div className="no-findings">
                                ✅ No vulnerabilities found! The site appears secure.
                            </div>
                        )}
                    </div>
                </motion.div>
            )}
        </motion.div>
    );
};

export default SecurityScanner;
