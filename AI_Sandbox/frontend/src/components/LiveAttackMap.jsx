import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Shield, Server, Database, Globe, Lock, AlertTriangle, Activity, Zap, Router } from 'lucide-react';
import '../cyberpunk.css';

const LiveAttackMap = () => {
    const [packets, setPackets] = useState([]);
    const [stats, setStats] = useState({ blocked: 0, allowed: 0, threats: 0 });

    // Generate traffic
    useEffect(() => {
        const interval = setInterval(() => {
            const id = Date.now();
            const isMalicious = Math.random() > 0.6;
            const type = isMalicious ? 
                (Math.random() > 0.5 ? 'SQLi' : 'XSS') : 'Normal';
            
            setPackets(prev => [...prev, {
                id,
                type,
                isMalicious,
                status: 'traveling',
                path: 0
            }]);

            // Auto cleanup old packets
            setTimeout(() => {
                setPackets(prev => prev.filter(p => p.id !== id));
            }, 4000);

        }, 1500);

        return () => clearInterval(interval);
    }, []);

    const handlePacketComplete = (packet) => {
        if (packet.isMalicious) {
            setStats(prev => ({ ...prev, blocked: prev.blocked + 1, threats: prev.threats + 1 }));
        } else {
            setStats(prev => ({ ...prev, allowed: prev.allowed + 1 }));
        }
    };

    return (
        <div className="min-h-screen bg-bg-950 text-slate-200 font-mono p-8">
            <header className="mb-8">
                <h1 className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-neon-red to-neon-orange tracking-tight flex items-center gap-3">
                    <Activity className="w-8 h-8 text-neon-red" />
                    LIVE THREAT MAP
                </h1>
                <p className="text-slate-400 mt-2 flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-neon-green animate-pulse"></span>
                    Real-time network traffic analysis and WAF filtering visualization
                </p>
            </header>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                {/* Stats Panel */}
                <div className="space-y-4">
                    <div className="glass-panel p-6 border-l-4 border-neon-red">
                        <div className="text-xs text-slate-500 uppercase tracking-wider mb-1">Threats Blocked</div>
                        <div className="text-4xl font-bold text-neon-red">{stats.blocked}</div>
                    </div>
                    <div className="glass-panel p-6 border-l-4 border-neon-green">
                        <div className="text-xs text-slate-500 uppercase tracking-wider mb-1">Traffic Allowed</div>
                        <div className="text-4xl font-bold text-neon-green">{stats.allowed}</div>
                    </div>
                    <div className="glass-panel p-6 border-l-4 border-neon-orange">
                        <div className="text-xs text-slate-500 uppercase tracking-wider mb-1">Active Threats</div>
                        <div className="text-4xl font-bold text-neon-orange animate-pulse">{stats.threats}</div>
                    </div>
                    
                    <div className="glass-panel p-4 mt-8">
                        <h3 className="text-sm font-bold text-slate-300 mb-3 border-b border-slate-700 pb-2">Legend</h3>
                        <div className="space-y-2 text-xs">
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full bg-neon-red shadow-[0_0_10px_rgba(255,61,87,0.5)]"></div>
                                <span className="text-slate-400">Malicious Packet (SQLi/XSS)</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full bg-neon-cyan shadow-[0_0_10px_rgba(51,225,255,0.5)]"></div>
                                <span className="text-slate-400">Normal Traffic</span>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Map Visualization */}
                <div className="lg:col-span-3 glass-panel p-8 relative min-h-[600px] flex items-center justify-between bg-bg-900/50 overflow-hidden">
                    {/* Background Grid */}
                    <div className="absolute inset-0 grid-bg opacity-20 pointer-events-none"></div>

                    {/* Nodes */}
                    <div className="relative z-10 w-full flex justify-between items-center px-12">
                        
                        {/* 1. ATTACKER */}
                        <div className="flex flex-col items-center gap-3">
                            <div className="w-16 h-16 rounded-xl bg-bg-800 border-2 border-neon-red flex items-center justify-center shadow-[0_0_30px_rgba(255,61,87,0.2)]">
                                <Globe className="w-8 h-8 text-neon-red" />
                            </div>
                            <span className="text-sm text-neon-red font-bold">INTERNET</span>
                        </div>

                        {/* Connection Line 1 */}
                        <div className="flex-1 h-1 bg-slate-800 relative overflow-hidden mx-4">
                            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-slate-600 to-transparent w-full animate-shimmer"></div>
                        </div>

                        {/* 2. WAF / FIREWALL */}
                        <div className="flex flex-col items-center gap-3">
                            <div className="w-20 h-20 rounded-full bg-bg-800 border-2 border-neon-orange flex items-center justify-center shadow-[0_0_30px_rgba(255,159,66,0.3)] z-20 bg-opacity-90 backdrop-blur">
                                <Shield className="w-10 h-10 text-neon-orange" />
                            </div>
                            <span className="text-sm text-neon-orange font-bold">AWS WAF</span>
                        </div>

                        {/* Connection Line 2 */}
                        <div className="flex-1 h-1 bg-slate-800 relative overflow-hidden mx-4"></div>

                        {/* 3. LOAD BALANCER */}
                        <div className="flex flex-col items-center gap-3">
                            <div className="w-16 h-16 rounded-xl bg-bg-800 border-2 border-neon-cyan flex items-center justify-center shadow-[0_0_30px_rgba(51,225,255,0.2)]">
                                <Router className="w-8 h-8 text-neon-cyan" />
                            </div>
                            <span className="text-sm text-neon-cyan font-bold">ALB</span>
                        </div>
                        
                        {/* Connection Line 3 */}
                        <div className="flex-1 h-1 bg-slate-800 relative overflow-hidden mx-4"></div>

                        {/* 4. EC2 INSTANCE */}
                        <div className="flex flex-col items-center gap-3">
                            <div className="w-16 h-16 rounded-xl bg-bg-800 border-2 border-neon-purple flex items-center justify-center shadow-[0_0_30px_rgba(168,85,247,0.2)]">
                                <Server className="w-8 h-8 text-neon-purple" />
                            </div>
                            <span className="text-sm text-neon-purple font-bold">EC2 L2</span>
                        </div>

                        {/* Connection Line 4 */}
                        <div className="flex-1 h-1 bg-slate-800 relative overflow-hidden mx-4"></div>

                        {/* 5. DATABASE */}
                        <div className="flex flex-col items-center gap-3">
                            <div className="w-16 h-16 rounded-xl bg-bg-800 border-2 border-neon-green flex items-center justify-center shadow-[0_0_30px_rgba(16,185,129,0.2)]">
                                <Database className="w-8 h-8 text-neon-green" />
                            </div>
                            <span className="text-sm text-neon-green font-bold">RDS DB</span>
                        </div>
                    </div>

                    {/* Animated Packets */}
                    <AnimatePresence>
                        {packets.map(packet => (
                            <motion.div
                                key={packet.id}
                                initial={{ left: '5%', opacity: 0 }}
                                animate={{ 
                                    left: packet.isMalicious ? '30%' : '95%',
                                    opacity: [0, 1, 1, 0]
                                }}
                                transition={{ 
                                    duration: packet.isMalicious ? 1.5 : 4, 
                                    ease: "linear",
                                    onComplete: () => handlePacketComplete(packet)
                                }}
                                className={`absolute top-1/2 -mt-3 w-6 h-6 rounded-full flex items-center justify-center z-30 shadow-lg ${packet.isMalicious ? 'bg-neon-red shadow-neon-red/50' : 'bg-neon-cyan shadow-neon-cyan/50'}`}
                            >
                                {packet.isMalicious ? (
                                    <AlertTriangle className="w-3 h-3 text-white" />
                                ) : (
                                    <div className="w-2 h-2 bg-white rounded-full"></div>
                                )}
                            </motion.div>
                        ))}
                    </AnimatePresence>

                    {/* Block Animation at WAF */}
                    <AnimatePresence>
                        {packets.filter(p => p.isMalicious).map(p => (
                            <motion.div
                                key={`block-${p.id}`}
                                initial={{ opacity: 0, scale: 0, left: '28%', top: '45%' }}
                                animate={{ opacity: [0, 1, 0], scale: [0.5, 1.5], y: -50 }}
                                transition={{ delay: 1.4, duration: 1 }}
                                className="absolute text-neon-red font-bold text-sm pointer-events-none"
                            >
                                BLOCKED
                            </motion.div>
                        ))}
                    </AnimatePresence>

                </div>
            </div>
        </div>
    );
};

export default LiveAttackMap;
