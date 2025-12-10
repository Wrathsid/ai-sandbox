import React, { useState, useEffect, useCallback, memo } from 'react';
import axios from 'axios';

// --- SVG Icons ---
const Icons = {
  checkCircle: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" />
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
  loader: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 12a9 9 0 1 1-6.219-8.56" />
    </svg>
  ),
  file: (props) => (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  )
};

const JobStatus = memo(function JobStatus({ job, onRefresh, onGenerateDefense }) {
  const [logs, setLogs] = useState('');
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  const fetchLogs = useCallback(async () => {
    if (!job?.job_id) return;
    setLoadingLogs(true);
    try {
      const response = await axios.get(`/api/v1/logs/${job.job_id}`);
      setLogs(response.data.logs || 'No logs available');
    } catch (err) {
      setLogs('Failed to fetch logs');
    } finally {
      setLoadingLogs(false);
    }
  }, [job?.job_id]);

  useEffect(() => {
    let interval;
    if (job && autoRefresh && (job.status === 'running' || job.status === 'pending')) {
      interval = setInterval(() => {
        onRefresh();
        fetchLogs();
      }, 2000); // Reduced from 3s to 2s for faster updates
    }
    return () => clearInterval(interval);
  }, [job, autoRefresh, onRefresh, fetchLogs]);

  useEffect(() => {
    if (job) {
      fetchLogs();
    }
  }, [job, fetchLogs]);

  if (!job) return null;

  const getStatusInfo = (status) => {
    switch (status) {
      case 'completed': return { color: 'bg-green-500', icon: <Icons.checkCircle className="w-6 h-6 text-green-400" />, textColor: 'text-green-300' };
      case 'failed': return { color: 'bg-red-500', icon: <Icons.xCircle className="w-6 h-6 text-red-400" />, textColor: 'text-red-300' };
      case 'running': return { color: 'bg-blue-500', icon: <Icons.loader className="w-6 h-6 text-blue-400 animate-spin" />, textColor: 'text-blue-300' };
      default: return { color: 'bg-yellow-500', icon: <Icons.clock className="w-6 h-6 text-yellow-400" />, textColor: 'text-yellow-300' };
    }
  };
  const statusInfo = getStatusInfo(job.status);

  return (
    <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-2xl shadow-2xl p-6 card-hover">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold">Job Status</h2>
        <div className="flex items-center space-x-3">
          <label className="flex items-center space-x-2 text-sm text-slate-300 cursor-pointer">
            <input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} className="rounded bg-slate-600 border-slate-500 text-blue-500 focus:ring-blue-500" />
            <span>Auto-refresh</span>
          </label>
          {job.status === 'completed' && job.metadata?.intent !== 'defense' && (
            <button onClick={() => onGenerateDefense(job)} className="p-2 bg-blue-600/20 hover:bg-blue-600/40 border border-blue-500/50 rounded-lg transition-colors flex items-center space-x-2 text-sm px-3 text-blue-300">
              <span>🛡️ Generate Defense</span>
            </button>
          )}
          <button onClick={() => { onRefresh(); fetchLogs(); }} className="p-2 bg-slate-700/50 hover:bg-slate-700 rounded-lg transition-colors flex items-center space-x-2 text-sm px-3">
            <Icons.refresh className="w-4 h-4" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      <div className="bg-slate-900/70 rounded-lg p-4 mb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            {statusInfo.icon}
            <p className="font-mono text-base">{job.job_id}</p>
          </div>
          <span className={`inline-flex items-center px-3 py-1 rounded-md text-xs font-semibold ${statusInfo.color} text-white`}>
            {job.status.toUpperCase()}
          </span>
        </div>
      </div>

      <div className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-slate-900/70 rounded-lg p-4">
            <p className="text-xs text-slate-400 mb-1">Action</p>
            <p className="font-semibold">{job.plan?.action || 'N/A'}</p>
          </div>
          <div className="bg-slate-900/70 rounded-lg p-4">
            <p className="text-xs text-slate-400 mb-1">Estimated Runtime</p>
            <p className="font-semibold">{job.plan?.estimated_runtime_seconds || 0}s</p>
          </div>
        </div>

        {job.plan?.description && (
          <div className="bg-slate-900/70 rounded-lg p-4">
            <p className="text-xs text-slate-400 mb-1">Description</p>
            <p className="text-sm">{job.plan.description}</p>
          </div>
        )}

        {job.plan?.script && (
          <div>
            <p className="text-sm text-slate-400 mb-2">Generated Script:</p>
            <pre className="bg-black/50 rounded-lg p-3 text-xs overflow-x-auto border border-slate-700">
              <code className="text-green-400 font-mono whitespace-pre-wrap">{job.plan.script}</code>
            </pre>
          </div>
        )}

        {job.artifacts && job.artifacts.length > 0 && (
          <div>
            <p className="text-sm text-slate-400 mb-2">Artifacts:</p>
            <div className="flex flex-wrap gap-2">
              {job.artifacts.map((artifact, index) => (
                <a key={index} href={`/api/v1/artifacts/${job.job_id}/${artifact}`} target="_blank" rel="noopener noreferrer" className="flex items-center space-x-2 px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-md text-sm transition-colors">
                  <Icons.file className="w-4 h-4" /><span>{artifact}</span>
                </a>
              ))}
            </div>
          </div>
        )}

        {job.error && (
          <div className="bg-red-900/50 border border-red-700 rounded-lg p-3">
            <p className="text-sm font-semibold text-red-300 mb-1">Error:</p>
            <p className="text-sm text-red-300/80 font-mono">{job.error}</p>
          </div>
        )}

        <div>
          <p className="text-sm text-slate-400 mb-2">Execution Logs:</p>
          <div className="bg-black/50 rounded-lg p-3 border border-slate-700 max-h-60 smooth-scroll">
            <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono text-optimized">
              {logs || 'No logs available yet...'}
            </pre>
          </div>
        </div>

        {job.created_at && (
          <div className="mt-4 pt-4 border-t border-slate-700 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-400">
            <div>
              <span className="block mb-1">Created:</span>
              <span className="text-slate-300">{new Date(job.created_at).toLocaleString()}</span>
            </div>
            {job.started_at && (
              <div>
                <span className="block mb-1">Started:</span>
                <span className="text-slate-300">{new Date(job.started_at).toLocaleString()}</span>
              </div>
            )}
            {job.completed_at && (
              <div>
                <span className="block mb-1">Completed:</span>
                <span className="text-slate-300">{new Date(job.completed_at).toLocaleString()}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
});

export default JobStatus;

