import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Send,
    AlertTriangle,
    Trash2,
    RefreshCw,
    CheckCircle2,
    Clock,
    XCircle,
    Loader2,
    Zap,
    Shield
} from 'lucide-react';
import { Toaster, toast } from 'react-hot-toast';
import '../cyberpunk.css';
import '../index.css';

// Ultra-smooth spring animation configs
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

// Educational prompts for the infrastructure guide
const EXAMPLE_PROMPTS = [
    "Explain the AWS infrastructure architecture of this sandbox",
    "What security measures are implemented in this system?",
    "How does the Red Team Console test vulnerabilities?",
    "Describe the telemetry and monitoring capabilities",
    "What are common prompt injection attacks and how to defend against them?",
    "Explain the difference between the three consoles (Home, Red Team, Blue Team)"
];

export default function CyberPromptJobsUI() {
    const [prompt, setPrompt] = useState('');
    const [loading, setLoading] = useState(false);
    const [jobHistory, setJobHistory] = useState([]);
    const [jobStats, setJobStats] = useState({ total: 0, running: 0, completed: 0, failed: 0 });
    const [selectedJob, setSelectedJob] = useState(null);

    // Configure axios instance - use relative paths (proxy handles routing to backend)
    const API_URL = process.env.REACT_APP_API_URL || '';
    const api = React.useMemo(() => axios.create({
        baseURL: API_URL
    }), [API_URL]);

    const fetchJobHistory = useCallback(async () => {
        try {
            const response = await api.get('/api/v1/jobs?limit=10');
            const jobs = response.data.jobs || [];
            setJobHistory(jobs);

            const stats = {
                total: jobs.length,
                running: jobs.filter(job => job.status === 'running').length,
                completed: jobs.filter(job => job.status === 'completed').length,
                failed: jobs.filter(job => job.status === 'failed').length
            };
            setJobStats(stats);
        } catch (err) {
            console.error('Failed to fetch job history:', err);
        }
    }, [api]);

    useEffect(() => {
        fetchJobHistory();
        const interval = setInterval(fetchJobHistory, 5000);
        return () => clearInterval(interval);
    }, [fetchJobHistory]);

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!prompt.trim() || loading) return;

        setLoading(true);
        try {
            // Use vulnerable prompt endpoint - executes real commands!
            const response = await api.post('/api/v1/prompt', { prompt });
            const jobData = response.data;

            toast.success('Command executed', {
                style: {
                    background: 'rgba(7, 17, 38, 0.95)',
                    color: '#33E1FF',
                    backdropFilter: 'blur(20px)',
                    border: '1px solid rgba(51, 225, 255, 0.3)',
                }
            });

            // Display the command execution result
            setSelectedJob({
                job_id: jobData.job_id || `exec-${Date.now()}`,
                prompt: prompt,
                status: jobData.status || 'completed',
                output: jobData.output || jobData.result || jobData.message || 'Executed'
            });

            setPrompt('');

            // Refresh job list immediately to show the new job
            fetchJobHistory();
        } catch (err) {
            const errorMessage = err.response?.data?.error || 'Execution failed';

            toast.error(errorMessage, {
                style: {
                    background: 'rgba(7, 17, 38, 0.95)',
                    color: '#FF3D57',
                    backdropFilter: 'blur(20px)',
                    border: '1px solid rgba(255, 61, 87, 0.3)',
                }
            });

            setSelectedJob({
                job_id: 'error',
                prompt: prompt,
                status: 'failed',
                error: errorMessage
            });
        } finally {
            setLoading(false);
        }
    };

    const handleSelectJob = async (job) => {
        try {
            // Fetch latest job status with full details
            const response = await api.get(`/api/v1/status/${job.id}`);
            setSelectedJob(response.data);
        } catch (err) {
            console.error('Failed to fetch job details:', err);
            // Fallback to the job from the list
            setSelectedJob(job);
        }
    };

    const handleClearJobs = async (clearAll = false) => {
        if (!window.confirm(clearAll ? 'Clear all jobs?' : 'Clear stuck jobs?')) return;

        try {
            const endpoint = clearAll ? '/api/v1/jobs/clear' : '/api/v1/jobs/clear-stuck';
            await api.post(endpoint);
            toast.success('Jobs cleared');

            // Immediately clear local state for instant UI update
            if (clearAll) {
                setJobHistory([]);
                setSelectedJob(null);
                setJobStats({ total: 0, running: 0, completed: 0, failed: 0 });
            }

            // Then refresh from backend to ensure sync
            await fetchJobHistory();
        } catch (err) {
            toast.error('Failed to clear jobs');
        }
    };

    const handleExampleClick = (examplePrompt) => {
        setPrompt(examplePrompt);
    };

    const getStatusIcon = (status) => {
        switch (status) {
            case 'completed':
                return <CheckCircle2 className="w-4 h-4 text-neon-green" />;
            case 'failed':
                return <XCircle className="w-4 h-4 text-neon-red" />;
            case 'running':
                return <Loader2 className="w-4 h-4 text-neon-cyan animate-spin" />;
            default:
                return <Clock className="w-4 h-4 text-neon-orange" />;
        }
    };

    const getStatusBadgeClass = (status) => {
        switch (status) {
            case 'completed': return 'bg-neon-green/20 text-neon-green border-neon-green/30';
            case 'failed': return 'bg-neon-red/20 text-neon-red border-neon-red/30';
            case 'running': return 'bg-neon-cyan/20 text-neon-cyan border-neon-cyan/30';
            default: return 'bg-neon-orange/20 text-neon-orange border-neon-orange/30';
        }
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
                        borderRadius: '12px',
                    }
                }}
            />

            {/* Cyber Background Grid with smooth fade */}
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

            {/* Cyber-style Header with ultra-smooth entry */}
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
                            className="w-10 h-10 bg-gradient-to-br from-neon-red to-neon-orange rounded-lg flex items-center justify-center shadow-lg shadow-neon-red/20 animate-pulse-node"
                        >
                            <AlertTriangle className="w-5 h-5 text-white" />
                        </motion.div>
                        <div>
                            <h1 className="text-xl font-bold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-neon-cyan to-white">
                                AI Sandbox - Infrastructure Guide
                            </h1>
                            <p className="text-xs text-slate-400 flex items-center gap-1">
                                <span className="w-1.5 h-1.5 bg-neon-green rounded-full animate-pulse"></span>
                                Educational Security & AWS Infrastructure Explorer
                            </p>
                        </div>
                    </div>

                    {/* Stats - Cyber styled */}
                    <div className="flex items-center gap-6">
                        <div className="flex items-center gap-6 text-sm">
                            {[
                                { label: 'Total', value: jobStats.total, color: 'text-white', delay: 0.1 },
                                { label: 'Running', value: jobStats.running, color: 'text-neon-cyan', delay: 0.15 },
                                { label: 'Completed', value: jobStats.completed, color: 'text-neon-green', delay: 0.2 },
                                { label: 'Failed', value: jobStats.failed, color: 'text-neon-red', delay: 0.25 }
                            ].map((stat) => (
                                <motion.div
                                    key={stat.label}
                                    initial={{ opacity: 0, scale: 0.8, y: -10 }}
                                    animate={{ opacity: 1, scale: 1, y: 0 }}
                                    transition={{ delay: stat.delay, ...springConfig }}
                                    className="text-center"
                                >
                                    <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
                                    <p className="text-xs text-slate-500 uppercase tracking-wider">{stat.label}</p>
                                </motion.div>
                            ))}
                        </div>

                        <div className="flex gap-2">
                            <motion.button
                                whileHover={{ scale: 1.05, boxShadow: '0 0 20px rgba(255, 159, 66, 0.3)' }}
                                whileTap={{ scale: 0.95 }}
                                transition={springConfig}
                                onClick={() => handleClearJobs(false)}
                                className="flex items-center gap-2 px-4 py-2 bg-neon-orange/10 text-neon-orange rounded-lg text-sm font-medium border border-neon-orange/30 hover:bg-neon-orange/20 transition-all duration-300"
                            >
                                <RefreshCw className="w-4 h-4" />
                                Clear Stuck
                            </motion.button>
                            <motion.button
                                whileHover={{ scale: 1.05, boxShadow: '0 0 20px rgba(255, 61, 87, 0.3)' }}
                                whileTap={{ scale: 0.95 }}
                                transition={springConfig}
                                onClick={() => handleClearJobs(true)}
                                className="flex items-center gap-2 px-4 py-2 bg-neon-red/10 text-neon-red rounded-lg text-sm font-medium border border-neon-red/30 hover:bg-neon-red/20 transition-all duration-300"
                            >
                                <Trash2 className="w-4 h-4" />
                                Clear All
                            </motion.button>
                        </div>
                    </div>
                </div>
            </motion.header>

            {/* Main Content */}
            <main className="relative z-10 max-w-7xl mx-auto px-6 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">

                    {/* Left Column - Prompt Section with smooth slide */}
                    <motion.div
                        initial={{ opacity: 0, x: -60, filter: "blur(8px)" }}
                        animate={{ opacity: 1, x: 0, filter: "blur(0px)" }}
                        transition={{ delay: 0.2, ...gentleConfig }}
                        className="space-y-6"
                    >
                        <div className="glass-panel rounded-xl p-6 border border-glass-border">
                            <div className="flex items-center gap-2 mb-4">
                                <Zap className="w-5 h-5 text-neon-cyan" />
                                <h2 className="text-lg font-bold text-neon-cyan">Ask About Infrastructure & Security</h2>
                            </div>

                            <form onSubmit={handleSubmit} className="space-y-4">
                                <motion.div
                                    whileFocus={{ scale: 1.01 }}
                                    className="relative group"
                                >
                                    <div className="absolute -inset-[1px] bg-gradient-to-r from-neon-cyan/0 via-neon-cyan/30 to-neon-cyan/0 rounded-lg opacity-0 group-focus-within:opacity-100 transition-opacity duration-500"></div>
                                    <textarea
                                        value={prompt}
                                        onChange={(e) => setPrompt(e.target.value)}
                                        placeholder="Ask about AWS architecture, security measures, attack techniques, or how the Red/Blue Team consoles work..."
                                        className="relative w-full min-h-[120px] resize-none bg-slate-900/80 border border-slate-700/50 rounded-lg p-4 text-white placeholder-slate-500 focus:outline-none focus:border-neon-cyan/50 transition-all duration-300 font-medium"
                                    />
                                </motion.div>

                                <motion.button
                                    type="submit"
                                    disabled={!prompt.trim() || loading}
                                    className="w-full py-4 px-6 bg-gradient-to-r from-neon-cyan to-cyan-600 text-white font-bold rounded-lg flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-neon-cyan/20 hover:shadow-neon-cyan/40 transition-all duration-300"
                                    whileHover={{ scale: 1.02, y: -2 }}
                                    whileTap={{ scale: 0.98 }}
                                    transition={springConfig}
                                >
                                    {loading ? (
                                        <Loader2 className="w-5 h-5 animate-spin" />
                                    ) : (
                                        <>
                                            <Send className="w-5 h-5" />
                                            Ask AI Guide
                                        </>
                                    )}
                                </motion.button>
                            </form>

                            {/* Example Prompts */}
                            <div className="mt-6">
                                <p className="text-xs text-slate-500 uppercase tracking-widest mb-3">Or try an example</p>
                                <div className="grid grid-cols-2 gap-2">
                                    {EXAMPLE_PROMPTS.map((example, index) => (
                                        <motion.button
                                            key={index}
                                            initial={{ opacity: 0, y: 15 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: 0.3 + index * 0.05, ...springConfig }}
                                            onClick={() => handleExampleClick(example)}
                                            className="text-left p-3 bg-bg-800/30 hover:bg-bg-800/60 rounded-lg text-sm text-slate-400 hover:text-neon-cyan transition-all duration-300 border border-slate-700/30 hover:border-neon-cyan/30"
                                            whileHover={{ scale: 1.02, x: 4 }}
                                            whileTap={{ scale: 0.98 }}
                                        >
                                            {example}
                                        </motion.button>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </motion.div>

                    {/* Right Column - Jobs & Architecture with smooth slide */}
                    <motion.div
                        initial={{ opacity: 0, x: 60, filter: "blur(8px)" }}
                        animate={{ opacity: 1, x: 0, filter: "blur(0px)" }}
                        transition={{ delay: 0.3, ...gentleConfig }}
                        className="space-y-6"
                    >
                        {/* Recent Jobs */}
                        <div className="glass-panel rounded-xl p-6 border border-glass-border">
                            <div className="flex items-center gap-2 mb-4">
                                <Shield className="w-5 h-5 text-neon-cyan" />
                                <h2 className="text-lg font-bold text-neon-cyan">Recent Jobs</h2>
                            </div>

                            <div className="space-y-2 max-h-[200px] overflow-y-auto cyber-scrollbar smooth-scroll">
                                <AnimatePresence mode="popLayout">
                                    {jobHistory.length === 0 ? (
                                        <motion.p
                                            initial={{ opacity: 0 }}
                                            animate={{ opacity: 1 }}
                                            className="text-slate-500 text-center py-8"
                                        >
                                            No recent jobs found.
                                        </motion.p>
                                    ) : (
                                        jobHistory.map((job, index) => (
                                            <motion.div
                                                key={job.id || job.job_id}
                                                initial={{ opacity: 0, y: 20, scale: 0.95 }}
                                                animate={{ opacity: 1, y: 0, scale: 1 }}
                                                exit={{ opacity: 0, x: -30, scale: 0.95 }}
                                                transition={{ delay: index * 0.03, ...springConfig }}
                                                onClick={() => handleSelectJob(job)}
                                                className={`flex items-center justify-between gap-4 p-3 rounded-lg border transition-all duration-300 cursor-pointer ${selectedJob?.id === job.id ? 'bg-neon-cyan/10 border-neon-cyan/40' : 'bg-bg-800/30 border-slate-700/30 hover:border-neon-cyan/20 hover:bg-bg-800/50'}`}
                                                whileHover={{ x: 6, scale: 1.01 }}
                                            >
                                                <div className="flex items-center gap-3 flex-1 min-w-0">
                                                    {getStatusIcon(job.status)}
                                                    <p className="text-sm truncate text-slate-300">
                                                        {job.prompt || job.plan?.prompt || 'Unknown Job'}
                                                    </p>
                                                </div>
                                                <span className={`px-2 py-1 rounded-full text-xs font-medium border ${getStatusBadgeClass(job.status)}`}>
                                                    {job.status}
                                                </span>
                                            </motion.div>
                                        ))
                                    )}
                                </AnimatePresence>
                            </div>
                        </div>

                        {/* Job Output Display */}
                        <AnimatePresence>
                            {selectedJob && (
                                <motion.div
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, y: -20 }}
                                    transition={gentleConfig}
                                    className="glass-panel rounded-xl p-6 border border-glass-border"
                                >
                                    <div className="flex items-center justify-between mb-4">
                                        <h2 className="text-lg font-bold text-neon-cyan">Job Output</h2>
                                        <button
                                            onClick={() => setSelectedJob(null)}
                                            className="text-slate-400 hover:text-white transition-colors"
                                        >
                                            ✕
                                        </button>
                                    </div>

                                    <div className="space-y-3">
                                        <div className="text-xs text-slate-500 uppercase tracking-wider">Prompt</div>
                                        <p className="text-sm text-slate-300 bg-bg-800/50 rounded-lg p-3">
                                            {selectedJob.prompt || selectedJob.plan?.prompt || 'N/A'}
                                        </p>

                                        <div className="text-xs text-slate-500 uppercase tracking-wider mt-4">Response</div>
                                        <div className="bg-bg-800/50 rounded-lg p-3 max-h-[200px] overflow-y-auto cyber-scrollbar">
                                            {selectedJob.status === 'running' ? (
                                                <div className="flex items-center gap-2 text-neon-cyan">
                                                    <Loader2 className="w-4 h-4 animate-spin" />
                                                    <span>Processing...</span>
                                                </div>
                                            ) : selectedJob.output ? (
                                                <div className="text-sm text-neon-green whitespace-pre-wrap">
                                                    {selectedJob.output}
                                                </div>
                                            ) : selectedJob.execution_output ? (
                                                <div className="text-sm text-neon-green whitespace-pre-wrap">
                                                    {selectedJob.execution_output}
                                                </div>
                                            ) : selectedJob.error ? (
                                                <p className="text-sm text-neon-red">{selectedJob.error}</p>
                                            ) : (
                                                <p className="text-sm text-slate-500">No output available yet.</p>
                                            )}
                                        </div>
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </motion.div>
                </div>
            </main>
        </motion.div>
    );
}
