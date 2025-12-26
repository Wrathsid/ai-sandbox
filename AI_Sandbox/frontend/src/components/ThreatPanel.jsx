import React from 'react';
import { AlertTriangle, ShieldAlert, Activity, CheckCircle2 } from 'lucide-react';

const ThreatPanel = ({ findings = [], onAction }) => {
    // Group findings by severity
    const highSeverity = findings.filter(f => f.Severity >= 7);
    const mediumSeverity = findings.filter(f => f.Severity >= 4 && f.Severity < 7);
    const lowSeverity = findings.filter(f => f.Severity < 4);

    return (
        <div className="bg-slate-900/80 border border-red-900/50 rounded-xl p-4 shadow-2xl backdrop-blur-md">
            <div className="flex items-center justify-between mb-4 pb-2 border-b border-red-900/30">
                <div className="flex items-center gap-2">
                    <ShieldAlert className="w-5 h-5 text-red-500 animate-pulse" />
                    <h2 className="text-lg font-bold text-red-100 tracking-wide">THREAT INTELLIGENCE</h2>
                </div>
                <div className="flex gap-2 text-xs font-mono">
                    <span className="px-2 py-1 bg-red-950 text-red-400 rounded border border-red-900/50">
                        CRITICAL: {highSeverity.length}
                    </span>
                    <span className="px-2 py-1 bg-orange-950 text-orange-400 rounded border border-orange-900/50">
                        MED: {mediumSeverity.length}
                    </span>
                </div>
            </div>

            <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
                {findings.length === 0 ? (
                    <div className="text-center py-8 text-slate-500 flex flex-col items-center">
                        <CheckCircle2 className="w-8 h-8 mb-2 opacity-50" />
                        <p>No active threats detected</p>
                        <p className="text-xs">System parameters nominal</p>
                    </div>
                ) : (
                    findings.map((finding) => (
                        <div
                            key={finding.Id}
                            className={`p-3 rounded-lg border text-sm transition-all hover:translate-x-1 ${finding.Severity >= 7
                                ? 'bg-red-950/20 border-red-500/50 hover:bg-red-900/30'
                                : finding.Severity >= 4
                                    ? 'bg-orange-950/20 border-orange-500/50 hover:bg-orange-900/30'
                                    : 'bg-blue-950/20 border-blue-500/50 hover:bg-blue-900/30'
                                }`}
                        >
                            <div className="flex justify-between items-start mb-1">
                                <span className={`font-mono text-[10px] px-1.5 py-0.5 rounded ${finding.Severity >= 7 ? 'bg-red-600 text-white' :
                                    finding.Severity >= 4 ? 'bg-orange-600 text-white' : 'bg-blue-600 text-white'
                                    }`}>
                                    SEV {finding.Severity}
                                </span>
                                <span className="text-[10px] text-slate-500 font-mono">{finding.Region}</span>
                            </div>

                            <h4 className="font-semibold text-slate-200 mb-1">{finding.Title}</h4>

                            <div className="text-xs text-slate-400 mb-2 font-mono">
                                ID: {finding.Id.substring(0, 8)}...
                            </div>

                            <div className="flex gap-2 mt-2">
                                <button
                                    onClick={() => onAction('investigate', finding)}
                                    className="flex-1 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded border border-slate-700 transition-colors flex items-center justify-center gap-1"
                                >
                                    <Activity className="w-3 h-3" /> Investigate
                                </button>
                                {finding.Severity >= 7 && (
                                    <button
                                        onClick={() => onAction('mitigate', finding)}
                                        className="flex-1 py-1.5 bg-red-900/50 hover:bg-red-800/50 text-red-200 text-xs rounded border border-red-800 transition-colors flex items-center justify-center gap-1"
                                    >
                                        <ShieldAlert className="w-3 h-3" /> Mitigate
                                    </button>
                                )}
                            </div>
                        </div>
                    ))
                )}
            </div>

            <div className="mt-4 pt-3 border-t border-slate-800 text-[10px] text-slate-500 font-mono flex justify-between">
                <span>SOURCE: AWS GUARDDUTY</span>
                <span>SYNC: LIVE</span>
            </div>
        </div>
    );
};

export default ThreatPanel;
