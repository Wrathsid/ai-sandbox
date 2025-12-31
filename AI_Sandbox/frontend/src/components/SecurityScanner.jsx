import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Shield,
    Activity,
    Lock,
    Server,
    Zap,
    AlertTriangle,
    Search,
    Play,
    Terminal,
    CheckCircle2,
    Loader2,
    ChevronRight,
    ChevronLeft,
    Copy,
    ChevronDown,
    FileWarning,
    Settings,
    CheckCircle,
    RefreshCw,
    FileText
} from 'lucide-react';
import { Toaster, toast } from 'react-hot-toast';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import LiveConsole from './LiveConsole';
import { RemediationOption } from './RemediationComponents';
import { detectEnvironment, parseRemediationOptions } from './remediationHelpers';
// We rely on global cyberpunk.css now, but keeping this import if it has specific non-conflicting styles.
// Ideally, we move fully to tailwind.
import '../cyberpunk.css';
import '../index.css';

// Ultra-smooth spring animation configs (matches Home)
const springConfig = {
    type: "spring",
    stiffness: 260,
    damping: 20,
    mass: 0.5,
    restDelta: 0.001,
    restSpeed: 0.001
};

const gentleConfig = {
    type: "spring",
    stiffness: 120,
    damping: 14,
    mass: 1
};

const SecurityScanner = () => {
    const [targetUrl, setTargetUrl] = useState('');
    const [mode, setMode] = useState('attack');
    const [intensity, setIntensity] = useState('active');
    const [scanning, setScanning] = useState(false);
    const [scanStartTime, setScanStartTime] = useState(null);
    const [elapsedTime, setElapsedTime] = useState(0);
    const [results, setResults] = useState(null);
    const [error, setError] = useState(null);  // eslint-disable-line no-unused-vars

    const [currentFindingIndex, setCurrentFindingIndex] = useState(0);
    const [expandedOption, setExpandedOption] = useState(null);

    const API_BASE_URL = window.location.origin.includes('localhost')
        ? 'http://localhost:5000'
        : 'http://a11e6bca3791640f98ba3f44580ee768-dc26b392e41da437.elb.ap-southeast-1.amazonaws.com';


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
            toast.error('Please enter a target URL');
            return;
        }

        setError(null);
        setScanning(true);
        setResults(null);
        setCurrentFindingIndex(0);
        setScanStartTime(Date.now());

        toast.loading('Initializing scan protocols...', { id: 'scan-toast' });

        try {
            const response = await fetch(`${API_BASE_URL}/api/v1/scanner/scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url: targetUrl,
                    mode,
                    intensity,
                    confirmed: true,
                    deep_packet_inspection: false,  // Disabled: has false positives
                    api_fuzzing: false  // Disabled: has false positives
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Scan failed');
            }

            pollScanStatus(data.scan_id);
        } catch (err) {
            toast.error(err.message, { id: 'scan-toast' });
            setError(err.message);
            setScanning(false);
        }
    };

    const pollScanStatus = async (id) => {
        const startTime = Date.now();
        const maxDuration = 240000; // 4 minutes timeout

        const poll = async () => {
            const elapsed = Date.now() - startTime;

            // Check timeout
            if (elapsed > maxDuration) {
                const timeoutMsg = 'Scan timed out after 4 minutes. The target may be unresponsive.';
                toast.error(timeoutMsg, { id: 'scan-toast' });
                setError(timeoutMsg);
                setScanning(false);
                return;
            }

            // Adaptive polling intervals
            let pollInterval = 2000; // Default 2 seconds
            if (elapsed > 180000) {
                pollInterval = 10000; // After 3 min: poll every 10s
            } else if (elapsed > 60000) {
                pollInterval = 5000; // After 1 min: poll every 5s
            }

            try {
                const statusResponse = await fetch(`${API_BASE_URL}/api/v1/scanner/status/${id}`);

                // Handle rate limiting
                if (statusResponse.status === 429) {
                    console.warn('Rate limited, backing off...');
                    setTimeout(poll, Math.min(pollInterval * 1.5, 15000));
                    return;
                }

                if (!statusResponse.ok) {
                    console.warn('Status check failed, will retry...');
                    setTimeout(poll, pollInterval);
                    return;
                }

                const statusData = await statusResponse.json();

                // Update progress toast
                if (statusData.progress && statusData.status === 'running') {
                    const { current_module, completed_modules, total_modules } = statusData.progress;
                    toast.loading(
                        `Scanning: ${current_module || 'Processing'} (${completed_modules}/${total_modules})`,
                        { id: 'scan-toast' }
                    );
                }

                if (statusData.status === 'completed') {
                    try {
                        const resultsResponse = await fetch(`${API_BASE_URL}/api/v1/scanner/results/${id}`);
                        if (!resultsResponse.ok) throw new Error(`Failed to fetch results: ${resultsResponse.status}`);

                        const resultsData = await resultsResponse.json();
                        setResults(resultsData.results);
                        setScanning(false);
                        toast.success('Scan completed successfully!', { id: 'scan-toast' });
                    } catch (resultErr) {
                        toast.error('Failed to fetch results', { id: 'scan-toast' });
                        setError('Scan completed but failed to fetch results: ' + resultErr.message);
                        setScanning(false);
                    }
                    return; // Stop polling
                } else if (statusData.status === 'failed') {
                    toast.error(statusData.error || 'Scan failed', { id: 'scan-toast' });
                    setError(statusData.error || 'Scan failed');
                    setScanning(false);
                    return; // Stop polling
                }

                // Continue polling
                setTimeout(poll, pollInterval);
            } catch (err) {
                console.warn('Poll error:', err.message);
                // Retry on network error
                setTimeout(poll, pollInterval);
            }
        };

        // Start polling
        poll();
    };

    const copyToClipboard = (text) => {
        navigator.clipboard.writeText(text).then(() => {
            toast.success('Copied to clipboard');
        }).catch(() => {
            toast.error('Failed to copy');
        });
    };

    const getSeverityColor = (severity) => {
        const colors = {
            CRITICAL: 'bg-neon-red text-white border-neon-red',
            HIGH: 'bg-orange-500 text-white border-orange-500',
            MEDIUM: 'bg-yellow-500 text-slate-900 border-yellow-500 font-extrabold [text-shadow:_0_1px_2px_rgb(0_0_0_/_40%)] opacity-100 [filter:none] [mix-blend-mode:normal]',
            LOW: 'bg-neon-cyan text-white border-neon-cyan font-extrabold [text-shadow:_0_1px_3px_rgb(0_0_0_/_60%)] opacity-100 [filter:none] [mix-blend-mode:normal]',
            INFO: 'bg-slate-500 text-white border-slate-500'
        };
        return colors[severity] || 'bg-slate-500 text-white border-slate-500';
    };

    const generatePDF = (data) => {
        // Validate data
        if (!data || !data.findings) {
            toast.error('No scan data available to export');
            return;
        }

        const doc = new jsPDF();
        
        // Header
        doc.setFillColor(15, 23, 42); // Dark blue header
        doc.rect(0, 0, 210, 40, 'F');
        doc.setFontSize(22);
        doc.setTextColor(255, 255, 255);
        doc.text("AI SANDBOX - EXECUTIVE REPORT", 20, 25);
        
        // Metadata
        doc.setFontSize(10);
        doc.setTextColor(148, 163, 184); // Slate 400
        doc.text(`Target: ${data.target_url || 'Unknown Target'}`, 20, 50);
        doc.text(`Date: ${new Date().toLocaleString()}`, 20, 56);
        doc.text(`Findings: ${data.findings.length}`, 20, 62);
        
        // Findings Table
        const findingsData = data.findings.map(f => [
            f.severity || 'Info', 
            f.title || 'Unknown Issue', 
            (f.description || '').substring(0, 100) + '...',
            f.remediation ? 'Yes' : 'No'
        ]);

        autoTable(doc, {
            startY: 70,
            head: [['Severity', 'Vulnerability', 'Description', 'Remediation']],
            body: findingsData,
            headStyles: { fillColor: [6, 182, 212] }, // Neon Cyan
            styles: { fontSize: 8 },
            columnStyles: {
                0: { fontStyle: 'bold' } // Severity column bold
            }
        });

        doc.save('security_report.pdf');
        toast.success('Report downloaded successfully');
    };

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="min-h-screen bg-bg-950 text-slate-200 font-mono"
        >
            <Toaster
                position="top-right"
                containerStyle={{ top: 80 }}
                toastOptions={{
                    duration: 3000,
                    style: {
                        background: 'rgba(7, 17, 38, 0.95)',
                        color: '#fff',
                        backdropFilter: 'blur(20px)',
                        border: '1px solid rgba(51, 225, 255, 0.3)',
                        borderRadius: '12px',
                    }
                }}
            />

            {/* Cyber Background Grid */}
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 0.15 }}
                transition={{ duration: 1.5, ease: "easeOut" }}
                className="fixed inset-0 z-0 pointer-events-none overflow-hidden"
            >
                <div className="perspective-grid w-full h-full">
                    <div className="grid-plane"></div>
                </div>
            </motion.div>

            {/* Header */}
            <motion.header
                initial={{ y: -80, opacity: 0, filter: "blur(10px)" }}
                animate={{ y: 0, opacity: 1, filter: "blur(0px)" }}
                transition={{ ...gentleConfig, delay: 0.1 }}
                className="relative z-20 glass-panel border-b border-glass-border sticky top-0 px-6 py-3 backdrop-blur-xl"
            >
                <div className="max-w-7xl mx-auto flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <motion.div
                            whileHover={{ scale: 1.05, rotate: 5 }}
                            whileTap={{ scale: 0.95 }}
                            transition={springConfig}
                            className="w-10 h-10 bg-gradient-to-br from-neon-cyan to-blue-600 rounded-lg flex items-center justify-center shadow-lg shadow-neon-cyan/20 animate-pulse-node"
                        >
                            <Shield className="w-5 h-5 text-white" />
                        </motion.div>
                        <div>
                            <h1 className="text-xl font-bold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-neon-cyan to-white">
                                Security Scanner
                            </h1>
                            <p className="text-xs text-slate-400 flex items-center gap-1">
                                <span className="w-1.5 h-1.5 bg-neon-green rounded-full animate-pulse"></span>
                                Active Defense & Vulnerability Assessment
                            </p>
                        </div>
                    </div>
                </div>
            </motion.header>

            {/* Main Content */}
            <main className="relative z-10 max-w-7xl mx-auto px-6 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">

                    {/* Left Column: Configuration */}
                    <motion.div
                        initial={{ opacity: 0, x: -60, filter: "blur(8px)" }}
                        animate={{ opacity: 1, x: 0, filter: "blur(0px)" }}
                        transition={{ delay: 0.2, ...gentleConfig }}
                        className="space-y-6"
                    >
                        <div className="glass-panel rounded-xl p-6 border border-glass-border">
                            <div className="flex items-center gap-2 mb-6">
                                <Zap className="w-5 h-5 text-neon-cyan" />
                                <h2 className="text-lg font-bold text-neon-cyan">Config & Launch</h2>
                            </div>

                            {/* Mode Toggle */}
                            <div className="flex bg-bg-800/50 p-1 rounded-lg mb-6 border border-slate-700/50">
                                {['attack', 'defense'].map((m) => (
                                    <button
                                        key={m}
                                        onClick={() => !scanning && setMode(m)}
                                        className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-md text-sm font-medium transition-all duration-300 relative ${mode === m ? 'text-white' : 'text-slate-400 hover:text-slate-200'}`}
                                        disabled={scanning}
                                    >
                                        {mode === m && (
                                            <motion.div
                                                layoutId="activeMode"
                                                className={`absolute inset-0 rounded-md shadow-md ${m === 'attack' ? 'bg-neon-red/20 border border-neon-red/30' : 'bg-neon-green/20 border border-neon-green/30'}`}
                                                transition={springConfig}
                                            />
                                        )}
                                        <span className="relative z-10 flex items-center gap-2">
                                            {m === 'attack' ? <Zap size={14} /> : <Shield size={14} />}
                                            {m.charAt(0).toUpperCase() + m.slice(1)} Mode
                                        </span>
                                    </button>
                                ))}
                            </div>

                            <div className="space-y-4">
                                <div>
                                    <label className="text-xs text-slate-400 uppercase tracking-widest mb-2 block">Target URL</label>
                                    <div className="relative group">
                                        <div className="absolute -inset-[1px] bg-gradient-to-r from-neon-cyan/0 via-neon-cyan/30 to-neon-cyan/0 rounded-lg opacity-0 group-focus-within:opacity-100 transition-opacity duration-500"></div>
                                        <div className="relative flex items-center">
                                            <Search className="absolute left-3 w-4 h-4 text-slate-500" />
                                            <input
                                                type="url"
                                                value={targetUrl}
                                                onChange={(e) => setTargetUrl(e.target.value)}
                                                placeholder="https://example.com"
                                                className="w-full bg-slate-900/80 border border-slate-700/50 rounded-lg py-3 pl-10 pr-4 text-white placeholder-slate-500 focus:outline-none focus:border-neon-cyan/50 transition-all duration-300 font-mono text-sm"
                                                disabled={scanning}
                                            />
                                        </div>
                                    </div>
                                </div>

                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <label className="text-xs text-slate-400 uppercase tracking-widest mb-2 block">Intensity</label>
                                        <div className="relative">
                                            <select
                                                value={intensity}
                                                onChange={(e) => setIntensity(e.target.value)}
                                                className="w-full bg-slate-900/80 border border-slate-700/50 rounded-lg py-3 px-4 text-white focus:outline-none focus:border-neon-cyan/50 appearance-none font-mono text-sm cursor-pointer hover:bg-slate-800/80 transition-colors"
                                                disabled={scanning || mode === 'defense'}
                                            >
                                                <option value="passive">Low (Passive)</option>
                                                <option value="active">Medium (Active)</option>
                                                <option value="aggressive">High (Aggressive)</option>
                                            </select>
                                            <ChevronDown className="absolute right-3 top-3.5 w-4 h-4 text-slate-500 pointer-events-none" />
                                        </div>
                                    </div>

                                </div>

                                <motion.button
                                    onClick={handleStartScan}
                                    disabled={scanning || !targetUrl.trim()}
                                    whileHover={{ scale: scanning || !targetUrl.trim() ? 1 : 1.02, y: scanning || !targetUrl.trim() ? 0 : -2 }}
                                    whileTap={{ scale: scanning || !targetUrl.trim() ? 1 : 0.98 }}
                                    transition={springConfig}
                                    className={`w-full py-4 mt-4 rounded-lg flex items-center justify-center gap-2 font-bold shadow-lg transition-all duration-300 ${scanning || !targetUrl.trim()
                                        ? 'bg-slate-700 text-slate-400 cursor-not-allowed'
                                        : 'bg-gradient-to-r from-neon-cyan to-blue-600 text-white shadow-neon-cyan/20 hover:shadow-neon-cyan/40'}`}
                                >
                                    {scanning ? (
                                        <>
                                            <Loader2 className="w-5 h-5 animate-spin" />
                                            Scanning Target...
                                        </>
                                    ) : (
                                        <>
                                            <Play className="w-5 h-5 fill-current" />
                                            Initialize Scan
                                        </>
                                    )}
                                </motion.button>
                            </div>
                        </div>

                        {/* Console Preview during scan */}
                        <AnimatePresence>
                            {scanning && (
                                <motion.div
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, scale: 0.95 }}
                                    className="glass-panel rounded-xl p-6 border border-glass-border overflow-hidden"
                                >
                                    <div className="flex items-center justify-between mb-4">
                                        <div className="flex items-center gap-2">
                                            <Terminal className="w-4 h-4 text-neon-orange" />
                                            <span className="text-sm font-bold text-neon-orange">Live Terminal</span>
                                        </div>
                                        <span className="text-xs text-slate-500">{elapsedTime}s elapsed</span>
                                    </div>
                                    {/* Reusing LiveConsole but passing empty logs for now or connect it if real logs exist */}
                                    <LiveConsole scanning={scanning} logs={[]} />
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </motion.div>

                    {/* Right Column: Results & Info */}
                    <motion.div
                        initial={{ opacity: 0, x: 60, filter: "blur(8px)" }}
                        animate={{ opacity: 1, x: 0, filter: "blur(0px)" }}
                        transition={{ delay: 0.3, ...gentleConfig }}
                        className="space-y-6"
                    >
                        {!results ? (
                            <div className="glass-panel rounded-xl p-8 border border-glass-border text-center flex flex-col items-center justify-center h-full min-h-[400px]">
                                <div className="w-20 h-20 bg-bg-800/50 rounded-full flex items-center justify-center mb-6">
                                    <Server className="w-10 h-10 text-slate-600" />
                                </div>
                                <h3 className="text-xl font-bold text-slate-300 mb-2">Ready to Scan</h3>
                                <p className="text-slate-500 max-w-sm mx-auto">
                                    Configure your target URL and parameters on the left to begin a comprehensive security assessment.
                                </p>
                            </div>
                        ) : (
                            <div className="space-y-6">
                                {/* Results Header Card */}
                                <motion.div
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="glass-panel rounded-xl p-6 border border-glass-border"
                                >
                                    <div className="flex items-center justify-between mb-6">
                                        <div>
                                            <h2 className="text-xl font-bold text-white flex items-center gap-2">
                                                <CheckCircle2 className="text-neon-green w-6 h-6" />
                                                Scan Complete
                                            </h2>
                                            <p className="text-sm text-slate-400 mt-1">{results.target_url}</p>
                                        </div>
                                        <div className="flex items-center gap-4">
                                            <button 
                                                onClick={() => generatePDF(results)}
                                                className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg border border-slate-600 transition-all font-bold text-sm"
                                            >
                                                <FileText size={16} />
                                                Export Report
                                            </button>
                                            <div className="text-right">
                                                <div className="text-2xl font-bold text-neon-cyan">{results.findings?.length || 0}</div>
                                                <div className="text-xs text-slate-500 uppercase">Findings</div>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Stats Grid */}
                                    <div className="grid grid-cols-5 gap-2">
                                        {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'].map(level => {
                                            const count = results.statistics?.severity_counts?.[level.toLowerCase()] || 0;
                                            const colorClass = getSeverityColor(level);

                                            // Determine text color - override for better visibility on dark background
                                            let textColor = colorClass.split(' ').find(c => c.startsWith('text-')) || 'text-white';
                                            if (level === 'CRITICAL') textColor = 'text-red-500';
                                            if (level === 'HIGH') textColor = 'text-orange-500';
                                            if (level === 'MEDIUM') textColor = 'text-yellow-400';
                                            if (level === 'LOW') textColor = 'text-cyan-400';

                                            return (
                                                <div key={level} className="bg-bg-800/40 rounded-lg p-2 text-center border border-slate-700/30">
                                                    <div
                                                        className={`text-lg font-bold ${textColor}`}
                                                        style={
                                                            (level === 'MEDIUM' || level === 'LOW')
                                                                ? { opacity: 1, filter: 'none', mixBlendMode: 'normal' }
                                                                : {}
                                                        }
                                                    >
                                                        {count}
                                                    </div>
                                                    <div className="text-[10px] text-slate-500 uppercase tracking-wider">{level.slice(0, 3)}</div>
                                                </div>
                                            );
                                        })}
                                    </div>

                                    {/* Defense Mode Metrics */}
                                    {results.mode === 'defense' && (results.risk_level || results.compliance_score !== undefined) && (
                                        <div className="mt-4 grid grid-cols-3 gap-3">
                                            {results.risk_level && (
                                                <div className="bg-bg-800/40 rounded-lg p-3 border border-slate-700/30">
                                                    <div className="text-xs text-slate-500 uppercase mb-1">Risk Level</div>
                                                    <div className={`text-lg font-bold ${
                                                        results.risk_level === 'CRITICAL' ? 'text-red-500' :
                                                        results.risk_level === 'HIGH' ? 'text-orange-500' :
                                                        results.risk_level === 'MEDIUM' ? 'text-yellow-400' :
                                                        results.risk_level === 'LOW' ? 'text-cyan-400' :
                                                        'text-green-400'
                                                    }`}>
                                                        {results.risk_level}
                                                    </div>
                                                </div>
                                            )}
                                            {results.compliance_score !== undefined && (
                                                <div className="bg-bg-800/40 rounded-lg p-3 border border-slate-700/30">
                                                    <div className="text-xs text-slate-500 uppercase mb-1">Compliance</div>
                                                    <div className={`text-lg font-bold ${
                                                        results.compliance_score >= 80 ? 'text-green-400' :
                                                        results.compliance_score >= 60 ? 'text-yellow-400' :
                                                        'text-orange-500'
                                                    }`}>
                                                        {results.compliance_score}%
                                                    </div>
                                                </div>
                                            )}
                                            {results.posture_score !== undefined && (
                                                <div className="bg-bg-800/40 rounded-lg p-3 border border-slate-700/30">
                                                    <div className="text-xs text-slate-500 uppercase mb-1">Posture Score</div>
                                                    <div className="text-lg font-bold text-neon-cyan">
                                                        {results.posture_score}/100
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    )}
                                </motion.div>

                                {/* Findings Detail Card */}
                                {results.findings && results.findings.length > 0 ? (
                                    <motion.div
                                        key={currentFindingIndex}
                                        initial={{ opacity: 0, x: 20 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={gentleConfig}
                                        className="glass-panel rounded-xl border border-glass-border overflow-hidden"
                                    >
                                        {/* Pagination Header */}
                                        <div className="bg-bg-800/50 p-4 border-b border-glass-border flex items-center justify-between">
                                            <h3 className="font-bold text-slate-200 flex items-center gap-2">
                                                <AlertTriangle className="w-4 h-4 text-neon-orange" />
                                                Detail View
                                            </h3>
                                            <div className="flex items-center gap-2">
                                                <button
                                                    onClick={() => setCurrentFindingIndex(i => Math.max(0, i - 1))}
                                                    disabled={currentFindingIndex === 0}
                                                    className="p-1.5 rounded-md hover:bg-slate-700 disabled:opacity-30 disabled:hover:bg-transparent transition-colors"
                                                >
                                                    <ChevronLeft className="w-4 h-4" />
                                                </button>
                                                <span className="text-xs font-mono text-slate-400">
                                                    {currentFindingIndex + 1} / {results.findings.length}
                                                </span>
                                                <button
                                                    onClick={() => setCurrentFindingIndex(i => Math.min(results.findings.length - 1, i + 1))}
                                                    disabled={currentFindingIndex === results.findings.length - 1}
                                                    className="p-1.5 rounded-md hover:bg-slate-700 disabled:opacity-30 disabled:hover:bg-transparent transition-colors"
                                                >
                                                    <ChevronRight className="w-4 h-4" />
                                                </button>
                                            </div>
                                        </div>

                                        <div className="p-6">
                                            {(() => {
                                                const finding = results.findings[currentFindingIndex];
                                                return (
                                                    <div className="space-y-6">
                                                        <div className="flex items-start justify-between gap-4">
                                                            <div>
                                                                <span className={`inline-block px-2 py-1 rounded text-xs font-bold mb-2 ${getSeverityColor(finding.severity)} border`}>
                                                                    {finding.severity}
                                                                </span>
                                                                <h4 className="text-lg font-bold text-white">{finding.title}</h4>
                                                            </div>
                                                            {finding.cvss_score > 0 && (
                                                                <div className="text-center bg-bg-800/50 p-2 rounded-lg border border-slate-700/50">
                                                                    <div className="text-xs text-slate-500">CVSS</div>
                                                                    <div className="text-xl font-bold text-neon-orange">{finding.cvss_score}</div>
                                                                </div>
                                                            )}
                                                        </div>

                                                        <div className="space-y-3">
                                                            <h5 className="text-sm font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
                                                                <Activity className="w-3 h-3" /> Impact Analysis
                                                            </h5>
                                                            <p className="text-sm text-slate-300 leading-relaxed bg-bg-800/30 p-3 rounded-lg border border-slate-700/30">
                                                                {finding.description}
                                                            </p>
                                                        </div>

                                                        {finding.affected_url && (
                                                            <div className="space-y-2">
                                                                <h5 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Affected Resource</h5>
                                                                <div className="flex items-center gap-2 bg-black/40 p-2 rounded border border-slate-800">
                                                                    <code className="text-xs text-blue-400 truncate flex-1 font-mono">{finding.affected_url}</code>
                                                                    <button
                                                                        onClick={() => copyToClipboard(finding.affected_url)}
                                                                        className="p-1 hover:text-white text-slate-500 transition-colors"
                                                                    >
                                                                        <Copy className="w-3 h-3" />
                                                                    </button>
                                                                </div>
                                                            </div>
                                                        )}

                                                        {finding.metasploit_modules && finding.metasploit_modules.length > 0 && (
                                                            <div className="space-y-2">
                                                                <h5 className="text-sm font-bold text-neon-red uppercase tracking-wider flex items-center gap-2">
                                                                    <Terminal className="w-4 h-4" /> Metasploit Pairing
                                                                </h5>
                                                                <div className="bg-black/60 rounded-lg border border-neon-red/30 p-3 space-y-2">
                                                                    {finding.metasploit_modules.map((mod, idx) => (
                                                                        <div key={idx} className="flex items-center justify-between gap-2 group">
                                                                            <code className="text-xs text-neon-red font-mono break-all">{mod}</code>
                                                                            <button
                                                                                onClick={() => copyToClipboard(mod)}
                                                                                className="opacity-0 group-hover:opacity-100 p-1 hover:bg-neon-red/20 rounded text-neon-red transition-all"
                                                                                title="Copy module path"
                                                                            >
                                                                                <Copy className="w-3 h-3" />
                                                                            </button>
                                                                        </div>
                                                                    ))}
                                                                </div>
                                                            </div>
                                                        )}

                                                        {finding.proof_of_concept && (
                                                            <div className="space-y-2">
                                                                <h5 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Proof of Concept / Commands</h5>
                                                                <div className="relative group bg-black/40 p-3 rounded border border-slate-800 font-mono text-xs text-slate-300 whitespace-pre-wrap overflow-x-auto">
                                                                    {finding.proof_of_concept}
                                                                    <button
                                                                        onClick={() => copyToClipboard(finding.proof_of_concept)}
                                                                        className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 p-1 bg-slate-800 hover:bg-slate-700 rounded transition-all"
                                                                        title="Copy to clipboard"
                                                                    >
                                                                        <Copy className="w-3 h-3" />
                                                                    </button>
                                                                </div>
                                                            </div>
                                                        )}

                                                        {finding.remediation && (
                                                            <div className="space-y-4">
                                                                {/* Header */}
                                                                <h5 className="text-sm font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
                                                                    <Lock className="w-3 h-3" /> Remediation
                                                                </h5>

                                                                {/* Visual Flow Indicator */}
                                                                <div className="flex items-center gap-2 text-xs text-slate-400">
                                                                    <FileWarning size={14} />
                                                                    <span>Detect Issue</span>
                                                                    <ChevronRight size={12} />
                                                                    <Settings size={14} />
                                                                    <span>Choose Fix</span>
                                                                    <ChevronRight size={12} />
                                                                    <CheckCircle size={14} />
                                                                    <span>Apply Config</span>
                                                                    <ChevronRight size={12} />
                                                                    <RefreshCw size={14} />
                                                                    <span>Re-scan</span>
                                                                </div>

                                                                {/* Environment Detection Badges */}
                                                                {(() => {
                                                                    const environment = detectEnvironment(targetUrl);
                                                                    if (environment.badges.length > 0) {
                                                                        return (
                                                                            <div className="flex gap-2 flex-wrap">
                                                                                <span className="text-xs text-slate-400">Detected Environment:</span>
                                                                                {environment.badges.map((badge, idx) => (
                                                                                    <span
                                                                                        key={idx}
                                                                                        className={`px-2 py-1 rounded text-xs ${
                                                                                            badge.color === 'cyan'
                                                                                                ? 'bg-neon-cyan/20 text-neon-cyan'
                                                                                                : 'bg-slate-700 text-slate-300'
                                                                                        }`}
                                                                                    >
                                                                                        {badge.text}
                                                                                    </span>
                                                                                ))}
                                                                            </div>
                                                                        );
                                                                    }
                                                                    return null;
                                                                })()}

                                                                {/* Remediation Options */}
                                                                <div className="space-y-3">
                                                                    {(() => {
                                                                        const environment = detectEnvironment(targetUrl);
                                                                        const options = parseRemediationOptions(finding.remediation, environment);
                                                                        
                                                                        if (options.length > 0) {
                                                                            const environment = detectEnvironment(targetUrl);
                                                                            return options.map((option, idx) => (
                                                                                <RemediationOption
                                                                                    key={option.id}
                                                                                    {...option}
                                                                                    isExpanded={
                                                                                        expandedOption === option.id || 
                                                                                        (expandedOption === null && option.recommended && environment.confidence === 'high')
                                                                                    }
                                                                                    onToggle={() => setExpandedOption(expandedOption === option.id ? null : option.id)}
                                                                                    environment={environment}
                                                                                />
                                                                            ));
                                                                        }
                                                                        
                                                                        // Fallback to old format if no options
                                                                        return (
                                                                            <div className="space-y-2">
                                                                                {finding.remediation.split('\n').map((step, i) => (
                                                                                    step.trim() && (
                                                                                        <div key={i} className="flex gap-3 text-sm text-slate-300">
                                                                                            <span className="flex-shrink-0 w-5 h-5 rounded-full bg-neon-cyan/10 text-neon-cyan flex items-center justify-center text-xs font-bold border border-neon-cyan/20">
                                                                                                {i + 1}
                                                                                            </span>
                                                                                            <span className="leading-snug">{step.trim()}</span>
                                                                                        </div>
                                                                                    )
                                                                                ))}
                                                                            </div>
                                                                        );
                                                                    })()}
                                                                </div>
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            })()}
                                        </div>
                                    </motion.div>
                                ) : (
                                    <div className="glass-panel rounded-xl p-8 border border-glass-border text-center">
                                        <Shield className="w-12 h-12 text-neon-green mx-auto mb-4" />
                                        <h3 className="text-lg font-bold text-white">System Secure</h3>
                                        <p className="text-slate-400 mt-2">No vulnerabilities detected in this scan.</p>
                                    </div>
                                )}
                            </div>
                        )}
                    </motion.div>
                </div>
            </main>
        </motion.div>
    );
};

export default SecurityScanner;
