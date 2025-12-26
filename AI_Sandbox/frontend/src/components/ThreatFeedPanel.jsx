import React, { memo } from 'react';
import { ShieldAlert, Activity, ChevronDown } from 'lucide-react';

const SeverityDot = ({ severity }) => {
    let color = 'bg-blue-500';
    if (severity >= 7) color = 'bg-red-500 shadow-[0_0_8px_#FF3D57]';
    else if (severity >= 4) color = 'bg-orange-500 shadow-[0_0_8px_#FF9B42]';

    return (
        <div className={`w-2 h-2 rounded-full ${color} flex-shrink-0 animate-pulse-node`} />
    );
};

const ThreatCard = memo(({ threat, onInvestigate }) => {
    return (
        <div className="group p-3 rounded border border-slate-800 bg-slate-900/40 hover:bg-slate-800/60 hover:border-slate-600 transition-all duration-200">
            <div className="flex justify-between items-start mb-1">
                <div className="flex items-center gap-2">
                    <SeverityDot severity={threat.severity} />
                    <span className="text-xs font-mono text-slate-400 group-hover:text-slate-200 transition-colors">
                        {new Date(threat.timestamp).toLocaleTimeString()}
                    </span>
                </div>
                <span className="text-[10px] font-mono text-slate-600 border border-slate-800 px-1 rounded">
                    {threat.source}
                </span>
            </div>

            <h4 className="text-sm font-semibold text-slate-300 leading-tight mb-2 group-hover:text-cyan-100">
                {threat.title}
            </h4>

            <div className="max-h-0 overflow-hidden group-hover:max-h-20 transition-all duration-300 opacity-0 group-hover:opacity-100">
                <button
                    onClick={() => onInvestigate(threat)}
                    className="w-full mt-2 py-1 text-xs bg-slate-800 text-cyan-400 border border-slate-600 hover:border-cyan-500 rounded flex items-center justify-center gap-1"
                >
                    <Activity className="w-3 h-3" /> Investigate
                </button>
            </div>
        </div>
    );
});

const ThreatFeedPanel = ({ threats, onInvestigate }) => {
    return (
        <div className="h-full flex flex-col">
            <div className="mb-4 flex items-center justify-between px-1">
                <div className="flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-red-500" />
                    <h2 className="text-sm font-bold text-slate-100 tracking-wider uppercase">Live Threats</h2>
                </div>
                <div className="flex gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse"></span>
                    <span className="text-[10px] text-red-400 font-mono">LIVE</span>
                </div>
            </div>

            <div className="space-y-2 overflow-y-auto pr-1 cyber-scrollbar flex-1">
                {threats.map(threat => (
                    <ThreatCard
                        key={threat.id}
                        threat={threat}
                        onInvestigate={onInvestigate}
                    />
                ))}
            </div>
        </div>
    );
};

export default ThreatFeedPanel;
