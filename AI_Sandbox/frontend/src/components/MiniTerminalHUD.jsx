import React, { useEffect, useRef } from 'react';
import { Terminal, Cpu } from 'lucide-react';

const LogLine = ({ log }) => {
    let colorClass = "text-slate-400";
    if (log.type === 'error') colorClass = "text-red-400";
    if (log.type === 'success') colorClass = "text-green-400";
    if (log.type === 'warning') colorClass = "text-orange-400";
    if (log.type === 'system') colorClass = "text-cyan-400";

    return (
        <div className="font-mono text-xs py-0.5 border-l-2 border-transparent hover:border-slate-700 hover:bg-slate-800/50 px-1 transition-colors">
            <span className="opacity-50 mr-2">[{log.timestamp}]</span>
            <span className={colorClass}>{log.message}</span>
        </div>
    );
};

const MiniTerminalHUD = ({ logs }) => {
    const bottomRef = useRef(null);

    useEffect(() => {
        if (bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [logs]);

    return (
        <div className="h-full flex flex-col relative overflow-hidden scanlines">
            <div className="absolute top-2 right-2 flex items-center gap-2 opacity-50">
                <Cpu className="w-3 h-3 text-cyan-500" />
                <span className="text-[10px] font-mono text-cyan-500">SYSTEM.LOG</span>
            </div>

            <div className="flex-1 overflow-y-auto cyber-scrollbar p-1">
                {logs.map(log => (
                    <LogLine key={log.id} log={log} />
                ))}
                <div ref={bottomRef} />
            </div>

            {/* CRT decorative glowing line */}
            <div className="h-[1px] w-full bg-cyan-500/20 shadow-[0_0_10px_rgba(51,225,255,0.2)] mt-1"></div>
        </div>
    );
};

export default MiniTerminalHUD;
