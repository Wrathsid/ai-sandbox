import React, { useEffect, useRef } from 'react';

const MiniTerminalHUD = ({ logs }) => {
    const bottomRef = useRef(null);

    useEffect(() => {
        if (bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [logs]);

    return (
        <div className="hud-panel rounded-lg p-4 font-mono text-xs h-48 flex flex-col relative">
            <div className="scanline" />
            <div className="flex justify-between items-center mb-2 border-b border-cyan-900/50 pb-1">
                <span className="text-cyan-400 font-bold uppercase tracking-wider">System Logs // LIVE</span>
                <span className="text-cyan-600 animate-pulse">● REC</span>
            </div>
            <div className="flex-1 overflow-y-auto space-y-1 scrollbar-hide">
                {logs.length === 0 && <div className="text-slate-600 italic">Waiting for telemetry...</div>}
                {logs.map((log, i) => (
                    <div key={i} className="flex gap-2 hover:bg-white/5 p-0.5 rounded transition-colors">
                        <span className="text-slate-500 whitespace-nowrap">
                            [{new Date(log.timestamp).toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })}]
                        </span>
                        <span
                            className={`
                            ${log.type?.includes('ERROR') || log.type?.includes('FAIL') ? 'text-red-400' : ''}
                            ${log.type?.includes('WARN') ? 'text-orange-400' : ''}
                            ${log.type?.includes('SUCCESS') || log.type?.includes('COMPLETED') ? 'text-green-400' : ''}
                            ${!log.type?.match(/ERROR|WARN|SUCCESS|COMPLETED/) ? 'text-blue-300' : ''}
                        `}
                        >
                            {log.type}
                        </span>
                        <span className="text-slate-300 flex-1 truncate">{log.summary}</span>
                    </div>
                ))}
                <div ref={bottomRef} />
            </div>
        </div>
    );
};

export default MiniTerminalHUD;
