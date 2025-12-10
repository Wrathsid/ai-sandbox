import React from 'react';

const ThreatPanel = ({ onAction, status }) => {
    return (
        <div className="hud-panel p-4 rounded-lg flex flex-col gap-4">
            <div className="flex justify-between items-center border-b border-cyan-900/50 pb-2">
                <h3 className="text-cyan-400 font-bold uppercase tracking-wider text-sm">Command Override</h3>
                <span className="text-[10px] text-slate-400">AUTH: ADMIN_LVL_5</span>
            </div>

            <div className="grid grid-cols-2 gap-2">
                <button
                    onClick={() => onAction('quarantine')}
                    className="bg-red-950/30 border border-red-900/50 text-red-400 hover:bg-red-900/20 hover:border-red-500 hover:text-red-200 p-2 rounded text-xs font-mono uppercase transition-all duration-300 flex flex-col items-center gap-1 group"
                >
                    <span className="text-xl group-hover:scale-110 transition-transform">☣</span>
                    <span>Quarantine</span>
                </button>
                <button
                    onClick={() => onAction('trace')}
                    className="bg-blue-950/30 border border-blue-900/50 text-blue-400 hover:bg-blue-900/20 hover:border-blue-500 hover:text-blue-200 p-2 rounded text-xs font-mono uppercase transition-all duration-300 flex flex-col items-center gap-1 group"
                >
                    <span className="text-xl group-hover:scale-110 transition-transform">⌖</span>
                    <span>Trace IP</span>
                </button>
                <button
                    onClick={() => onAction('annotate')}
                    className="bg-purple-950/30 border border-purple-900/50 text-purple-400 hover:bg-purple-900/20 hover:border-purple-500 hover:text-purple-200 p-2 rounded text-xs font-mono uppercase transition-all duration-300 flex flex-col items-center gap-1 group"
                >
                    <span className="text-xl group-hover:scale-110 transition-transform">✎</span>
                    <span>Annotate</span>
                </button>
                <button
                    onClick={() => onAction('report')}
                    className="bg-slate-800/30 border border-slate-700 text-slate-400 hover:bg-slate-700/50 hover:border-slate-500 hover:text-slate-200 p-2 rounded text-xs font-mono uppercase transition-all duration-300 flex flex-col items-center gap-1 group"
                >
                    <span className="text-xl group-hover:scale-110 transition-transform">⎙</span>
                    <span>Report</span>
                </button>
            </div>

            <div className="mt-2 text-[10px] text-slate-500 font-mono">
                <div>STATUS: {status?.toUpperCase() || 'IDLE'}</div>
                <div>ENCRYPTION: AES-256</div>
            </div>
        </div>
    );
};

export default ThreatPanel;
