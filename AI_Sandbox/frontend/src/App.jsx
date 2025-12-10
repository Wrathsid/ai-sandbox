import React, { useState, useEffect, useCallback, useMemo } from 'react';
import axios from 'axios';
import './cyberpunk.css';
import PromptComposer from './components/PromptComposer';
import JobStatus from './components/JobStatus';
import NetworkDiagram from './components/NetworkDiagram';
import { MemoizedJobCard, OptimizedScrollContainer } from './components/PerformanceOptimizations';

// Configure axios
const API_URL = process.env.REACT_APP_API_URL || 'http://dev-ai-sandbox-alb-941291788.ap-southeast-1.elb.amazonaws.com';
axios.defaults.baseURL = API_URL;

// Add request interceptor for better error handling
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    if (error.code === 'ECONNREFUSED') {
      console.error('Backend server is not running. Please start the backend server.');
    }
    return Promise.reject(error);
  }
);

// --- SVG Icons ---
// Using inline SVGs for a single-file, dependency-free component.
const Icons = {
  bot: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 8V4H8" /><rect width="16" height="12" x="4" y="8" rx="2" />
      <path d="M2 14h2" /><path d="M20 14h2" /><path d="M15 13v2" /><path d="M9 13v2" />
    </svg>
  ),
  warning: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" /><path d="M12 9v4" /><path d="M12 17h.01" />
    </svg>
  ),
  send: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" />
    </svg>
  ),
  loader: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 12a9 9 0 1 1-6.219-8.56" />
    </svg>
  ),
  checkCircle: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
    </svg>
  ),
  trash: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 6h18" /><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" /><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
    </svg>
  ),
  refresh: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" /><path d="M3 21v-5h5" />
    </svg>
  ),
  xCircle: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" /><path d="m15 9-6 6" /><path d="m9 9 6 6" />
    </svg>
  ),
  clock: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
    </svg>
  ),
  refresh: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
      <path d="M21 3v5h-5" />
      <path d="M3 12a9 9 0 0 1 9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
      <path d="M3 21v-5h5" />
    </svg>
  ),
  file: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  )
};

// --- Main App Component ---
import RedTeamSidebar from './components/RedTeamSidebar';

// --- Main App Component ---
export default function App() {
  const [systemInfo, setSystemInfo] = useState(null);
  const [currentJob, setCurrentJob] = useState(null);
  const [jobHistory, setJobHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [jobStats, setJobStats] = useState({ total: 0, running: 0, completed: 0, failed: 0 });
  const [sidebarOpen, setSidebarOpen] = useState(true);

  // ... (keep existing state logic)

  const fetchSystemInfo = useCallback(async () => {
    try {
      const response = await axios.get('/info');
      setSystemInfo(response.data);
    } catch (err) {
      // Silent fail or log
      console.error('Failed to fetch system info:', err);
    }
  }, []);

  const fetchJobHistory = useCallback(async () => {
    try {
      const response = await axios.get('/api/v1/jobs?limit=10');
      const jobs = response.data.jobs || [];
      setJobHistory(jobs);

      // Calculate job statistics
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
  }, []);

  useEffect(() => {
    fetchSystemInfo();
    fetchJobHistory();

    // Set up auto-refresh for job history every 5 seconds
    const interval = setInterval(() => {
      fetchJobHistory();
    }, 5000);

    return () => clearInterval(interval);
  }, [fetchSystemInfo, fetchJobHistory]);


  const handleSubmitPrompt = async (prompt) => {
    setLoading(true);
    setError(null);
    setCurrentJob(null);
    try {
      const response = await axios.post('/api/v1/prompt', { prompt });
      setCurrentJob(response.data);
      fetchJobHistory();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to submit prompt');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateDefense = async (originalJob) => {
    const defensePrompt = `Generate a defensive script (e.g., Python input validation, Suricata rule, or IPTables) to specifically block or mitigate this attack pattern: "${originalJob.plan?.prompt || 'Unknown Attack'}"`;

    // Submit as a new prompt
    await handleSubmitPrompt(defensePrompt);
  };


  const handleSelectJob = async (job) => {
    try {
      // Fetch the latest job status from backend
      const response = await axios.get(`/api/v1/status/${job.job_id}`);
      setCurrentJob(response.data);
    } catch (err) {
      console.error('Failed to fetch job status:', err);
      // Fallback to the passed job object if API call fails
      setCurrentJob(job);
    }
  };

  const handleClearJobs = async (clearAll = false) => {
    const confirmMessage = clearAll
      ? 'Are you sure you want to clear ALL jobs? This action cannot be undone.'
      : 'Are you sure you want to clear all stuck jobs (running status)?';

    if (!window.confirm(confirmMessage)) {
      return;
    }

    try {
      const endpoint = clearAll ? '/api/v1/jobs/clear' : '/api/v1/jobs/clear-stuck';
      const response = await axios.post(endpoint);

      // Show success message
      alert(`✅ ${response.data.message}`);

      // Refresh job history
      fetchJobHistory();

      // Clear current job if it was cleared
      if (currentJob && (clearAll || currentJob.status === 'running')) {
        setCurrentJob(null);
      }

    } catch (err) {
      console.error('Failed to clear jobs:', err);
      alert(`❌ Failed to clear jobs: ${err.response?.data?.error || err.message}`);
    }
  };

  const getStatusColor = useCallback((status) => {
    switch (status) {
      case 'completed': return 'border-green-500';
      case 'failed': return 'border-red-500';
      case 'running': return 'border-blue-500';
      default: return 'border-yellow-500';
    }
  }, []);

  // Memoize job history rendering
  const memoizedJobHistory = useMemo(() => {
    if (jobHistory.length === 0) {
      return <p className="text-slate-400 text-sm py-4 text-center">No recent jobs found.</p>;
    }

    return jobHistory.map((job) => (
      <MemoizedJobCard
        key={job.id}
        job={job}
        onSelect={handleSelectJob}
        getStatusColor={getStatusColor}
      />
    ));
  }, [jobHistory, handleSelectJob, getStatusColor]);


  const [glitchMode, setGlitchMode] = useState(false);

  return (
    <div className={`min-h-screen bg-slate-950 text-slate-200 font-sans text-optimized selection:bg-red-500/30 selection:text-red-200 ${glitchMode ? 'glitch-mode' : ''}`}>
      <RedTeamSidebar
        recentJob={currentJob}
        onGlitchToggle={setGlitchMode}
      />

      <div className="pl-80 transition-all duration-300 relative min-h-screen flex flex-col">
        <div className="absolute top-0 left-0 w-full h-full bg-grid-slate-700/[0.05] bg-[bottom_1px_center] z-0 pointer-events-none"></div>

        <header className="sticky-optimized bg-slate-900/70 backdrop-blur-md border-b border-slate-800">
          <div className="container mx-auto px-4 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 bg-gradient-to-br from-red-500 to-orange-600 rounded-lg flex items-center justify-center text-white">
                  <Icons.warning className="w-6 h-6" />
                </div>
                <div>
                  <h1 className="text-2xl font-bold tracking-tight">AI_Sandbox</h1>
                  <p className="text-slate-400 text-xs">Vulnerable Code Playground</p>
                </div>
              </div>
              <div className="flex items-center space-x-4">
                {systemInfo && (
                  <div className="hidden md:flex items-center space-x-6 text-sm">
                    <div className="text-right">
                      <p className="text-xs text-slate-400">AI Model</p>
                      <p className="font-semibold">{systemInfo.ai_model}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-400">K8s</p>
                      <p className={`font-semibold ${systemInfo.k8s_enabled ? 'text-green-400' : 'text-red-400'}`}>
                        {systemInfo.k8s_enabled ? 'Enabled' : 'Disabled'}
                      </p>
                    </div>
                  </div>
                )}

                {/* Job Statistics */}
                <div className="hidden lg:flex items-center space-x-4 text-sm">
                  <div className="text-center">
                    <p className="text-xs text-slate-400">Total</p>
                    <p className="font-semibold text-slate-200">{jobStats.total}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-slate-400">Running</p>
                    <p className="font-semibold text-blue-400">{jobStats.running}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-slate-400">Completed</p>
                    <p className="font-semibold text-green-400">{jobStats.completed}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-slate-400">Failed</p>
                    <p className="font-semibold text-red-400">{jobStats.failed}</p>
                  </div>
                </div>

                {/* Cleanup Buttons */}
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => handleClearJobs(false)}
                    className="flex items-center space-x-2 px-3 py-2 bg-orange-600 hover:bg-orange-700 text-white text-sm rounded-lg transition-colors duration-200"
                    title="Clear stuck jobs (running status)"
                  >
                    <Icons.refresh className="w-4 h-4" />
                    <span className="hidden sm:inline">Clear Stuck</span>
                  </button>

                  <button
                    onClick={() => handleClearJobs(true)}
                    className="flex items-center space-x-2 px-3 py-2 bg-red-600 hover:bg-red-700 text-white text-sm rounded-lg transition-colors duration-200"
                    title="Clear all jobs"
                  >
                    <Icons.trash className="w-4 h-4" />
                    <span className="hidden sm:inline">Clear All</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </header>

        <main className="container mx-auto px-4 py-8 relative z-10">
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">

            <div className="lg:col-span-3 space-y-8">
              <PromptComposer onSubmit={handleSubmitPrompt} loading={loading} error={error} />
              {currentJob && <JobStatus job={currentJob} onRefresh={() => handleSelectJob(currentJob)} onGenerateDefense={handleGenerateDefense} />}
            </div>

            <div className="lg:col-span-2 space-y-8">
              <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-2xl shadow-2xl p-6 card-hover">
                <h2 className="text-xl font-bold mb-4">Recent Jobs</h2>
                <OptimizedScrollContainer maxHeight="28rem">
                  {memoizedJobHistory}
                </OptimizedScrollContainer>
              </div>
              <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-2xl shadow-2xl p-6">
                <h2 className="text-xl font-bold mb-4">Architecture</h2>
                <NetworkDiagram />
              </div>
            </div>
          </div>
        </main>

        <footer className="bg-transparent mt-12">
          <div className="container mx-auto px-4 py-6">
            <div className="text-center text-slate-500 text-xs">
              <p>AI_Sandbox v{systemInfo?.version || '1.1.0'} - For Educational & Research Purposes Only</p>
              <p className="mt-1 text-red-500/80 font-semibold">This system contains intentional vulnerabilities. Do not deploy in production.</p>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}

