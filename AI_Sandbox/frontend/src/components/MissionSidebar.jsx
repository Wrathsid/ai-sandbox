import { Shield, Eye, Globe, Lock, Cpu, Play, Settings, Activity } from 'lucide-react';
import { motion } from 'framer-motion';

export default function MissionSidebar({ onStartSimulation, isRunning, handleExecute }) {
    return (
        <div className="flex flex-col gap-6 text-sm">

            {/* Scenario Selection */}
            <div className="flex flex-col gap-3">
                <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest pl-1">
                    Active Operation
                </h3>
                <div className="p-3 bg-cyan-950/20 border border-cyan-500/30 rounded-lg relative overflow-hidden group">
                    <div className="absolute inset-0 bg-cyan-500/5 group-hover:bg-cyan-500/10 transition-colors" />
                    <div className="relative z-10">
                        <div className="flex items-center gap-2 mb-2 text-cyan-400 font-bold">
                            <Globe className="w-4 h-4" />
                            Strict Kill-Chain &rarr; Live AWS
                        </div>
                        <p className="text-slate-400 text-xs leading-relaxed mb-3">
                            Executing against real infrastructure.
                            <span className="text-red-400 block mt-1 font-bold">LIVE ENVIRONMENT ACTIVE</span>
                        </p>
                    </div>
                </div>
            </div>

            {/* Simulation Launcher */}
            <div className="space-y-4">
                <div className="p-4 bg-slate-900/50 border border-slate-800 rounded-lg">
                    <div className="flex items-center gap-2 mb-4 text-pink-400 font-bold text-xs uppercase tracking-wider">
                        <Activity className="w-4 h-4" />
                        Attack Simulation
                    </div>

                    <motion.button
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                        onClick={handleExecute} // Triggers the real backend flow
                        disabled={isRunning}
                        className={`w-full py-3 px-4 rounded font-bold text-sm tracking-wide transition-all shadow-lg mb-3
                            ${isRunning
                                ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                                : 'bg-gradient-to-r from-pink-600 to-rose-600 hover:from-pink-500 hover:to-rose-500 text-white border border-pink-500/50 shadow-pink-900/20'
                            }`}
                    >
                        <div className="flex items-center justify-center gap-2">
                            {isRunning ? (
                                <>
                                    <Activity className="w-4 h-4 animate-spin" />
                                    SIMULATION ACTIVE
                                </>
                            ) : (
                                <>
                                    <Play className="w-4 h-4" />
                                    INITIALIZE ATTACK
                                </>
                            )}
                        </div>
                    </motion.button>

                    <div className="text-[10px] text-slate-500 text-center">
                        Target: PROD-AWS-LIVE<br />
                        Strict Mode: ENABLED
                    </div>
                </div>
            </div>

            {/* System Stats (Decorative) */}
            <div className="mt-auto pt-6 border-t border-slate-800/50">
                <div className="grid grid-cols-2 gap-2 text-[10px] font-mono text-slate-500">
                    <div>UPTIME</div><div className="text-right text-emerald-500">42:10:09</div>
                    <div>PACKETS</div><div className="text-right text-cyan-500">8,902/s</div>
                    <div>CPU LOAD</div><div className="text-right">12%</div>
                    <div>MEMORY</div><div className="text-right">4.2GB</div>
                </div>
            </div>
        </div>
    );
}
