import React, { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Terminal, Shield, AlertTriangle, CheckCircle, Activity } from 'lucide-react';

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

            const simulatedEvents = [
                { msg: "> Resolving target host...", delay: 800 },
                { msg: "> Checking SSL/TLS configuration...", delay: 1500 },
                { msg: "> Analyzing port 80 (HTTP)...", delay: 2400 },
                { msg: "> Analyzing port 443 (HTTPS)...", delay: 3200 },
                { msg: "> Injecting SQL payloads...", delay: 4500, type: 'warning' },
                { msg: "> Testing XSS vectors...", delay: 5800, type: 'warning' },
                { msg: "> Inspecting HTTP headers...", delay: 7000 },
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
        <div className="live-console-container" style={{
            background: '#0d1117',
            borderRadius: '12px',
            border: '1px solid #30363d',
            fontFamily: 'Monaco, "Courier New", monospace',
            overflow: 'hidden',
            boxShadow: '0 10px 30px -10px rgba(0,0,0,0.5)',
            marginTop: '2rem',
            marginBottom: '2rem'
        }}>
            {/* Terminal Header */}
            <div style={{
                background: '#161b22',
                padding: '0.75rem 1rem',
                borderBottom: '1px solid #30363d',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between'
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <Activity size={16} color="#58a6ff" />
                    <span style={{ color: '#c9d1d9', fontSize: '0.85rem', fontWeight: '600' }}>
                        Live Scan Terminal
                    </span>
                </div>
                <div style={{ display: 'flex', gap: '6px' }}>
                    <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: '#ff5f56' }}></div>
                    <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: '#ffbd2e' }}></div>
                    <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: '#27c93f' }}></div>
                </div>
            </div>

            {/* Logs Area */}
            <div
                ref={scrollRef}
                style={{
                    height: '200px',
                    overflowY: 'auto',
                    padding: '1rem',
                    color: '#3fb950',
                    fontSize: '0.85rem',
                    lineHeight: '1.6'
                }}
            >
                <AnimatePresence>
                    {displayLogs.map((log, i) => (
                        <motion.div
                            key={i}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            style={{
                                marginBottom: '4px',
                                color: log.type === 'warning' ? '#d29922' :
                                    log.type === 'success' ? '#3fb950' :
                                        log.type === 'error' ? '#f85149' : '#8b949e'
                            }}
                        >
                            {typeof log === 'string' ? log : log.msg}
                        </motion.div>
                    ))}
                    {scanning && (
                        <motion.div
                            animate={{ opacity: [0, 1, 0] }}
                            transition={{ repeat: Infinity, duration: 0.8 }}
                            style={{ display: 'inline-block', width: '8px', height: '14px', background: '#3fb950', verticalAlign: 'middle', marginLeft: '5px' }}
                        />
                    )}
                </AnimatePresence>
            </div>
        </div>
    );
};

export default LiveConsole;
