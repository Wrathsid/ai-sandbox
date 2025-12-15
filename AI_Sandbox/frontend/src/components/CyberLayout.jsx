import { useState } from 'react';
import { Shield, Activity, Terminal, Layers, Settings, Wifi } from 'lucide-react';

export default function CyberLayout({ children, sidebar, telemetry, status }) {
    return (
        <div className="min-h-screen bg-[#020610] text-slate-300 font-mono selection:bg-cyan-500/30 overflow-hidden flex flex-col">
            {/* Top Bar / HUD */}
            <header className="h-14 border-b border-slate-800/60 bg-[#050914]/90 backdrop-blur flex items-center justify-between px-4 z-50">
                <div className="flex items-center gap-3">
                    <div className="relative">
                        <div className="absolute inset-0 bg-cyan-500/20 blur-lg rounded-full animate-pulse" />
                        <Shield className="w-6 h-6 text-cyan-400 relative z-10" />
                    </div>
                    <div className="flex flex-col">
                        <h1 className="font-bold text-slate-100 tracking-widest text-sm uppercase">
                            Antigravity <span className="text-cyan-400">CyberRange</span>
                        </h1>
                        <span className="text-[10px] text-slate-500 tracking-[0.2em] uppercase">
                            Vulnerable Code Playground
                        </span>
                    </div>
                </div>

                {/* Global Status Indicators */}
                <div className="flex items-center gap-6 text-xs font-medium">
                    <div className="flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)] animate-pulse" />
                        <span className="text-emerald-400">SYSTEM ONLINE</span>
                    </div>
                    <div className="flex items-center gap-2 px-3 py-1 rounded border border-slate-800 bg-slate-900/50">
                        <Wifi className="w-3 h-3 text-slate-400" />
                        <span className="text-slate-400">LATENCY: 12ms</span>
                    </div>
                    <div className="flex items-center gap-2 px-3 py-1 rounded border border-red-900/30 bg-red-900/10 text-red-400">
                        <Activity className="w-3 h-3" />
                        <span>THREAT LEVEL: CRITICAL</span>
                    </div>
                </div>
            </header>

            {/* Main Grid Layout */}
            <div className="flex-1 grid grid-cols-[280px_1fr_320px] overflow-hidden relative">
                {/* Background Grid FX */}
                <div className="absolute inset-0 pointer-events-none opacity-5 scan-line z-0" />
                <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(circle_at_center,rgba(6,182,212,0.05)_0%,transparent_70%)] z-0" />

                {/* Left Sidebar: Mission Control */}
                <aside className="border-r border-slate-800/60 bg-[#050914]/80 backdrop-blur flex flex-col z-10">
                    <div className="p-3 border-b border-slate-800/50 flex items-center gap-2 text-cyan-400 text-xs font-bold tracking-wider uppercase">
                        <Layers className="w-4 h-4" />
                        Mission Control
                    </div>
                    <div className="flex-1 overflow-y-auto custom-scrollbar p-3">
                        {sidebar}
                    </div>
                    <div className="p-4 border-t border-slate-800/50 text-[10px] text-slate-600 font-mono text-center">
                        SECURE TERMINAL ACCESS v2.4.0
                    </div>
                </aside>

                {/* Center Panels: Visuals + Console */}
                <main className="flex flex-col relative z-10 bg-slate-950/20">
                    {children}
                </main>

                {/* Right Sidebar: Telemetry & Logs */}
                <aside className="border-l border-slate-800/60 bg-[#050914]/80 backdrop-blur flex flex-col z-10">
                    <div className="p-3 border-b border-slate-800/50 flex items-center gap-2 text-pink-500 text-xs font-bold tracking-wider uppercase">
                        <Terminal className="w-4 h-4" />
                        Telemetry Stream
                    </div>
                    <div className="flex-1 overflow-hidden relative">
                        {telemetry}
                    </div>
                </aside>
            </div>
        </div>
    );
}
