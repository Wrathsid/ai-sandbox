import React, { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Activity } from 'lucide-react';

const LiveConsole = ({ scanning, logs }) => {
    const scrollRef = useRef(null);
    const [displayLogs, setDisplayLogs] = useState([]);

    // Auto-scroll to bottom
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [displayLogs]);

    // Simulate logs when scanning starts if none provided
    useEffect(() => {
        if (scanning) {
            setDisplayLogs(['> Initializing security protocols...', '> Establishing secure connection...']);

            // Generic scanning messages - NOT mode-specific exploit indicators
            const simulatedEvents = [
                { msg: "> Resolving target host...", delay: 800 },
                { msg: "> Checking SSL/TLS configuration...",delay: 1500 },
                { msg: "> Analyzing HTTP/HTTPS ports...", delay: 2400 },
                { msg: "> Inspecting security headers...", delay: 3200 },
                { msg: "> Analyzing CORS configuration...", delay: 4500 },
                { msg: "> Checking certificate validity...", delay: 5800 },
                { msg: "> Scanning for exposed files...", delay: 7000 },
                { msg: "> Handshake complete.", delay: 8500, type: 'success' },
            ];

            const timeouts = simulatedEvents.map(event => {
                return setTimeout(() => {
                    setDisplayLogs(prev => [...prev, event]);
                }, event.delay);
            });

            return () => timeouts.forEach(clearTimeout);
        } else {
            setDisplayLogs([]);
        }
    }, [scanning]);

    // Merge real logs if provided
    useEffect(() => {
        if (logs && logs.length > 0) {
            setDisplayLogs(prev => [...prev, ...logs]);
        }
    }, [logs]);

    return (
        <div className="mt-8 mb-8 overflow-hidden rounded-xl border border-glass-border bg-black/60 shadow-2xl font-mono text-sm">
            {/* Terminal Header */}
            <div className="flex items-center justify-between border-b border-glass-border bg-bg-900/80 px-4 py-3 backdrop-blur-md">
                <div className="flex items-center gap-2">
                    <Activity size={16} className="text-neon-cyan animate-pulse" />
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                        Live Scan Terminal
                    </span>
                </div>
                <div className="flex gap-1.5">
                    <div className="h-2.5 w-2.5 rounded-full bg-neon-red/80 shadow-neon-red/50"></div>
                    <div className="h-2.5 w-2.5 rounded-full bg-neon-orange/80 shadow-neon-orange/50"></div>
                    <div className="h-2.5 w-2.5 rounded-full bg-neon-green/80 shadow-neon-green/50"></div>
                </div>
            </div>

            {/* Logs Area */}
            <div
                ref={scrollRef}
                className="h-[200px] overflow-y-auto p-4 cyber-scrollbar"
                style={{ scrollBehavior: 'smooth' }}
            >
                <AnimatePresence>
                    {displayLogs.map((log, i) => {
                        const msg = typeof log === 'string' ? log : log.msg;
                        const type = typeof log === 'string' ? 'info' : log.type;

                        let colorClass = 'text-slate-400';
                        if (type === 'warning') colorClass = 'text-neon-orange';
                        if (type === 'success') colorClass = 'text-neon-green';
                        if (type === 'error') colorClass = 'text-neon-red';

                        return (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                className={`mb-1 ${colorClass}`}
                            >
                                <span className="opacity-50 mr-2">$</span>
                                {msg}
                            </motion.div>
                        );
                    })}
                    {scanning && (
                        <motion.div
                            animate={{ opacity: [0, 1, 0] }}
                            transition={{ repeat: Infinity, duration: 0.8 }}
                            className="inline-block h-4 w-2 bg-neon-cyan align-middle ml-1"
                        />
                    )}
                </AnimatePresence>
            </div>
        </div>
    );
};

export default LiveConsole;
