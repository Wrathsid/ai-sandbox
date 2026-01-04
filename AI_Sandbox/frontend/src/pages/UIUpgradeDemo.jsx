import React, { useState, useEffect, useRef } from 'react';
import CinematicLayout from '../components/CinematicLayout';
import CommandConsole from '../components/CommandConsole';
import MissionsSidebar from '../components/MissionsSidebar';
import ThreatFeedPanel from '../components/ThreatFeedPanel';
import MiniTerminalHUD from '../components/MiniTerminalHUD';
import { toast } from 'react-hot-toast';

// --- Mock Data ---
const MOCK_MISSIONS = [
    { id: 1, title: 'Prompt Injection', locked: false },
    { id: 2, title: 'Remote Code Execution', locked: true },
    { id: 3, title: 'Network Reconnaissance', locked: true },
    { id: 4, title: 'Data Exfiltration', locked: true },
];

const MOCK_THREATS = [
    { id: 't1', title: 'Unauthorized IAM Role Assumption (Root)', severity: 8, source: 'AWS GuardDuty', timestamp: Date.now() },
    { id: 't2', title: 'SQL Injection Pattern Detected', severity: 5, source: 'WAF', timestamp: Date.now() - 120000 },
    { id: 't3', title: 'Port Scanning from External IP', severity: 4, source: 'VPC Flow', timestamp: Date.now() - 300000 },
    { id: 't4', title: 'S3 Bucket Public Access Enabled', severity: 7, source: 'Config', timestamp: Date.now() - 600000 },
    { id: 't5', title: 'SSH Brute Force Attempt', severity: 3, source: 'Fail2Ban', timestamp: Date.now() - 900000 },
];

const UIUpgradeDemo = () => {
    // State
    const [activeMissionId, setActiveMissionId] = useState(1);
    const [isExecuting, setIsExecuting] = useState(false);
    const [logs, setLogs] = useState([
        { id: 1, message: 'System initialized. Waiting for input...', timestamp: new Date().toLocaleTimeString(), type: 'system' }
    ]);
    const [threats, setThreats] = useState(MOCK_THREATS);

    // Auto-generate logs simulation
    useEffect(() => {
        const interval = setInterval(() => {
            if (Math.random() > 0.7) {
                const newLog = {
                    id: Date.now(),
                    message: `Background scan: Sector ${Math.floor(Math.random() * 9)} cleared.`,
                    timestamp: new Date().toLocaleTimeString(),
                    type: 'info'
                };
                setLogs(prev => [...prev.slice(-19), newLog]); // Keep last 20
            }
        }, 2000);
        return () => clearInterval(interval);
    }, []);

    // Handlers
    const handleCommandSubmit = (command) => {
        setIsExecuting(true);

        // Add command to log
        setLogs(prev => [...prev.slice(-19),
        { id: Date.now(), message: `> ${command}`, timestamp: new Date().toLocaleTimeString(), type: 'system' }
        ]);

        // Simulate execution
        setTimeout(() => {
            setIsExecuting(false);
            setLogs(prev => [...prev.slice(-19),
            { id: Date.now() + 1, message: 'Command executed successfully. Payload delivered.', timestamp: new Date().toLocaleTimeString(), type: 'success' }
            ]);
            toast.success("Command Executed");
        }, 1500);
    };

    const handleInvestigate = (threat) => {
        toast(`Investigating: ${threat.title}`, { icon: '🔍' });
        setLogs(prev => [...prev.slice(-19),
        { id: Date.now(), message: `Initiating investigation for Threat-${threat.id}...`, timestamp: new Date().toLocaleTimeString(), type: 'warning' }
        ]);
    };

    return (
        <CinematicLayout
            leftPanel={
                <MissionsSidebar
                    missions={MOCK_MISSIONS}
                    activeId={activeMissionId}
                    onSelect={setActiveMissionId}
                />
            }
            centerPanel={
                <div className="flex flex-col gap-6">
                    <div className="text-center mb-8">
                        <h1 className="text-4xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-blue-600 tracking-tight mb-2 text-glow">
                            AI SECURITY SANDBOX
                        </h1>
                        <p className="text-slate-500 font-mono text-sm tracking-widest uppercase">
                            Red Team Operations // Authorized Personnel Only
                        </p>
                    </div>
                    <CommandConsole
                        onSubmit={handleCommandSubmit}
                        isExecuting={isExecuting}
                    />
                </div>
            }
            bottomPanel={
                <MiniTerminalHUD logs={logs} />
            }
            rightPanel={
                <ThreatFeedPanel
                    threats={threats}
                    onInvestigate={handleInvestigate}
                />
            }
        />
    );
};

export default UIUpgradeDemo;
