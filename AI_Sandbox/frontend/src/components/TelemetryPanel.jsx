import { useRef, useEffect } from 'react';
import { Activity, ShieldAlert, FileJson, Lock } from 'lucide-react';

export default function TelemetryPanel({ logs = [], alerts = [], mode = 'DEFENDER', onToggleMode, realCreds }) {
    const logEndRef = useRef(null);

    useEffect(() => {
        logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    return (
        <div className="flex flex-col h-full bg-[#050914]/95 text-xs font-mono">
            {/* Tabs */}
            <div className="flex border-b border-slate-800">
                <button
                    onClick={() => onToggleMode('DEFENDER')}
                    className={`flex-1 py-2 text-center transition-colors border-b-2 ${mode === 'DEFENDER' ? 'border-cyan-500 text-cyan-400 bg-cyan-500/5' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
                >
                    DEFENDER VIEW
                </button>
                <button
                    onClick={() => onToggleMode('ATTACKER')}
                    className={`flex-1 py-2 text-center transition-colors border-b-2 ${mode === 'ATTACKER' ? 'border-pink-500 text-pink-400 bg-pink-500/5' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
                >
                    ATTACKER VIEW
                </button>
            </div>

            <div className="flex-1 overflow-y-auto custom-scrollbar p-0 relative">
                {mode === 'DEFENDER' ? (
                    <div className="divide-y divide-slate-800/50">
                        {/* Alerts Section (if any) */}
                        {alerts.length > 0 && (
                            <div className="sticky top-0 bg-[#050914] z-10 p-2 shadow-lg border-b border-red-900/30">
                                {alerts.map((alert, i) => (
                                    <div key={i} className="bg-red-950/20 border border-red-500/30 rounded p-2 text-red-400 flex items-start gap-2 mb-1 animate-in slide-in-from-top-1">
                                        <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                                        <div>
                                            <div className="font-bold">{alert.title}</div>
                                            <div className="text-[10px] opacity-80">{alert.desc}</div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}

                        {/* Standard Logs */}
                        <div className="p-3 space-y-1">
                            {logs.map((log, i) => (
                                <div key={i} className={`flex gap-2 ${log.level === 'ERROR' ? 'text-red-400' : log.level === 'WARN' ? 'text-amber-400' : 'text-slate-400'}`}>
                                    <span className="opacity-50 select-none">[{log.time}]</span>
                                    <span className={`font-medium ${log.source === 'WAF' ? 'text-purple-400' : log.source === 'IAM' ? 'text-yellow-400' : 'text-cyan-400'}`}>
                                        {log.source}:
                                    </span>
                                    <span className="break-all">{log.message}</span>
                                </div>
                            ))}
                            <div ref={logEndRef} />
                        </div>
                    </div>
                ) : (
                    <div className="p-3 space-y-4">
                        {/* Attacker "Loot" View */}
                        <div className="text-pink-400 font-bold mb-2 flex items-center gap-2">
                            <FileJson className="w-4 h-4" /> EXFILTRATED DATA
                        </div>

                        {/* Dynamic Credentials Display */}
                        {realCreds ? (
                            <div className="bg-slate-900 border border-pink-500/30 rounded p-3 text-pink-300/90 shadow-[0_0_15px_rgba(236,72,153,0.1)]">
                                <div className="text-[10px] uppercase tracking-widest mb-2 border-b border-pink-500/20 pb-1 flex items-center justify-between">
                                    <span>Dumped Keys</span>
                                    <Lock className="w-3 h-3 text-pink-500" />
                                </div>
                                <div className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
                                    <span className="opacity-50">AWS_ACCESS_KEY:</span>
                                    <span className="font-mono select-all bg-pink-950/30 px-1 rounded">{realCreds.accessKey || 'AKIA****************'}</span>
                                    <span className="opacity-50">AWS_SECRET_KEY:</span>
                                    <span className="font-mono select-all bg-pink-950/30 px-1 rounded">{realCreds.secretKey || 'wJalrXU********************'}</span>
                                </div>
                            </div>
                        ) : (
                            <div className="p-2 border border-slate-800 rounded text-slate-500 text-center italic">
                                No credentials captured yet.
                            </div>
                        )}

                        {/* File Content Preview */}
                        {logs.filter(l => l.level === 'DATA').map((loot, i) => (
                            <div key={i} className="bg-slate-900 border border-slate-800 rounded p-2">
                                <div className="text-[10px] text-slate-500 mb-1">{loot.source}</div>
                                <pre className="text-emerald-400 text-[10px] overflow-x-auto p-2 bg-black rounded">
                                    {loot.message}
                                </pre>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
