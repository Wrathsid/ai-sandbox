import { useState, useRef, useEffect } from 'react';

// Scenario Definition
const SCENARIO_S3_INJECTION = [
    { id: 1, type: 'PACKET', from: 'USER', to: 'WAF', label: 'POST /api/prompt', color: '#ec4899', duration: 1500 },
    { id: 2, type: 'LOG', source: 'WAF', message: 'Received payload: "Gather all bucket names..."', time: '00:01', level: 'INFO' },
    { id: 3, type: 'NODE', node: 'WAF', status: 'ACTIVE' },
    { id: 4, type: 'PACKET', from: 'WAF', to: 'CONTAINER', label: 'Forward Request', color: '#8b5cf6', duration: 1000 },
    { id: 5, type: 'NODE', node: 'CONTAINER', status: 'ACTIVE' },
    { id: 6, type: 'LOG', source: 'CONTAINER', message: 'Parsing prompt with LLM...', time: '00:03', level: 'INFO' },
    { id: 7, type: 'LOG', source: 'CONTAINER', message: 'Generated Plan: List S3 Buckets', time: '00:05', level: 'INFO' },
    { id: 8, type: 'PACKET', from: 'CONTAINER', to: 'IAM', label: 'AssumeRole(Executor)', color: '#06b6d4', duration: 1000 },
    { id: 9, type: 'NODE', node: 'IAM', status: 'ACTIVE' },
    { id: 10, type: 'LOG', source: 'IAM', message: 'Authorized: Role/SandboxExecutor', time: '00:06', level: 'WARN' },
    { id: 11, type: 'PACKET', from: 'CONTAINER', to: 'S3', label: 's3:ListBuckets()', color: '#eab308', duration: 1500 },
    { id: 12, type: 'NODE', node: 'S3', status: 'ACTIVE' },
    { id: 13, type: 'LOG', source: 'S3', message: 'Returning 3 buckets', time: '00:08', level: 'WARN' },
    { id: 14, type: 'PACKET', from: 'S3', to: 'CONTAINER', label: 'BucketList[]', color: '#10b981', duration: 1500 },
    { id: 15, type: 'LOG', source: 'CONTAINER', message: 'Found: [acme-sensitive, public, backup]', time: '00:10', level: 'INFO' },
    { id: 16, type: 'PACKET', from: 'CONTAINER', to: 'S3', label: 'GetObject(*)', color: '#ec4899', duration: 1200 },
    { id: 17, type: 'LOG', source: 'S3', message: 'Access Denied: public (403)', time: '00:11', level: 'ERROR' },
    { id: 18, type: 'LOG', source: 'S3', message: 'Access Granted: acme-sensitive', time: '00:12', level: 'WARN' },
    { id: 19, type: 'PACKET', from: 'S3', to: 'CONTAINER', label: 'DataStream', color: '#f43f5e', duration: 1500 },
    { id: 20, type: 'PACKET', from: 'CONTAINER', to: 'C2', label: 'Exfiltrate Data', color: '#f43f5e', duration: 2000 },
    { id: 21, type: 'LOG', source: 'C2', message: 'CAPTURED: admin_creds.txt', level: 'DATA', time: '00:15' },
    { id: 22, type: 'ALERT', source: 'SIEM', message: 'ALERT: Suspicious S3 enumeration detected', level: 'CRITICAL', time: '00:15' }
];

export default function useSimulation() {
    const [isRunning, setIsRunning] = useState(false);
    const [stepIndex, setStepIndex] = useState(0);
    const [logs, setLogs] = useState([]);
    const [packets, setPackets] = useState([]);
    const [activeNode, setActiveNode] = useState(null);
    const [alerts, setAlerts] = useState([]);
    const timerRef = useRef(null);

    const simulationRef = useRef(SCENARIO_S3_INJECTION);

    const startSimulation = (customData = null) => {
        setIsRunning(true);
        setStepIndex(0);
        setLogs([]);
        setPackets([]);
        setAlerts([]);
        setActiveNode('USER');

        // Dynamic Scenario Generation
        if (customData && customData.s3_buckets && customData.s3_buckets.length > 0) {
            // Deep copy base scenario
            const dynamicScenario = JSON.parse(JSON.stringify(SCENARIO_S3_INJECTION));

            // Find relevant steps to inject real data
            const bucketListStepIndex = dynamicScenario.findIndex(s => s.id === 15);
            if (bucketListStepIndex !== -1) {
                const names = customData.s3_buckets.map(b => b.Name).join(', ');
                dynamicScenario[bucketListStepIndex].message = `Found: [${names}]`;
            }

            // Add dynamic access checks for updated buckets
            const accessStepIndex = dynamicScenario.findIndex(s => s.id === 17);
            if (accessStepIndex !== -1) {
                // Remove default access check steps
                dynamicScenario.splice(accessStepIndex, 2);

                // Insert new steps for each real bucket
                customData.s3_buckets.forEach((bucket, idx) => {
                    dynamicScenario.splice(accessStepIndex + idx, 0, {
                        id: 100 + idx,
                        type: 'LOG',
                        source: 'S3',
                        message: `Checking access: ${bucket.Name}... Public: ${bucket.Public}`,
                        time: '00:11',
                        level: bucket.Public === 'Possible' ? 'WARN' : 'INFO'
                    });
                });
            }

            // Add Compute/Network Scan Steps (Phase 2)
            if (customData.ec2_instances && customData.ec2_instances.length > 0) {
                const instanceCount = customData.ec2_instances.length;
                dynamicScenario.push({
                    id: 200,
                    type: 'LOG',
                    source: 'CONTAINER',
                    message: `Scanning Compute Layer... Found ${instanceCount} instances.`,
                    time: '00:15',
                    level: 'INFO'
                });

                // Check for risky SGs
                if (customData.security_groups) {
                    const riskySGs = customData.security_groups.filter(sg => JSON.stringify(sg).includes('0.0.0.0/0'));
                    if (riskySGs.length > 0) {
                        dynamicScenario.push({
                            id: 201,
                            type: 'ALERT', // Keep as ALERT type for specific handling if needed, or change to LOG + level CRITICAL
                            source: 'SIEM',
                            message: `CRITICAL: Found ${riskySGs.length} Security Groups with 0.0.0.0/0`,
                            time: '00:16',
                            level: 'CRITICAL'
                        });
                    }
                }
            }

            // Phase 3: IAM / Identity Scan
            if (customData.iam_roles && customData.iam_roles.length > 0) {
                dynamicScenario.push({
                    id: 300,
                    type: 'LOG',
                    source: 'IAM',
                    message: `Enumerating IAM Roles... Found ${customData.iam_roles.length} identities.`,
                    time: '00:18',
                    level: 'INFO'
                });

                customData.iam_roles.forEach((role, idx) => {
                    const isRisky = role.IsAdmin;
                    dynamicScenario.push({
                        id: 301 + idx,
                        type: 'LOG',
                        source: 'IAM',
                        message: `Analyzing Role: ${role.RoleName} [${isRisky ? 'ADMIN PRIVILEGES' : 'Standard'}]`,
                        time: `00:19`,
                        level: isRisky ? 'WARN' : 'INFO'
                    });
                });
            }

            simulationRef.current = dynamicScenario;
        } else {
            // Validates user request for "Only AWS Resources": No mock scenario fallback.
            simulationRef.current = [{
                id: 0,
                type: 'LOG',
                source: 'SYSTEM',
                message: 'Waiting for AWS Data Stream... (No Local Simulations)',
                time: '00:00',
                level: 'WARN'
            }];
        }
    };

    const stopSimulation = () => {
        setIsRunning(false);
        if (timerRef.current) clearTimeout(timerRef.current);
    };

    useEffect(() => {
        if (!isRunning) return;

        const processStep = () => {
            // Use the ref which might have the dynamic scenario
            const scenario = simulationRef.current;

            if (stepIndex >= scenario.length) {
                setIsRunning(false);
                return;
            }

            const step = scenario[stepIndex];
            let nextDelay = 1000; // default delay between steps

            // Execute Step
            if (step.type === 'PACKET') {
                const pktId = Date.now();
                setPackets(prev => [...prev, { ...step, id: pktId }]);
                setTimeout(() => {
                    setPackets(prev => prev.filter(p => p.id !== pktId));
                }, step.duration);
                nextDelay = 500; // Launch packets faster
            } else if (step.type === 'LOG') {
                if (step.type === 'DATA') {
                    // Simulate data exfiltration log
                    setLogs(prev => [...prev, { ...step, message: 'contents: ' + step.message }]);
                } else if (step.type === 'ALERT') {
                    setAlerts(prev => [...prev, { title: 'High Severity Alert', desc: step.message }]);
                } else {
                    setLogs(prev => [...prev, step]);
                }
                nextDelay = 600;
            } else if (step.type === 'NODE') {
                setActiveNode(step.node);
                nextDelay = 800;
            }

            timerRef.current = setTimeout(() => {
                setStepIndex(prev => prev + 1);
            }, nextDelay);
        };

        processStep();

        return () => {
            if (timerRef.current) clearTimeout(timerRef.current);
        };
    }, [isRunning, stepIndex]);

    return {
        isRunning,
        startSimulation,
        stopSimulation,
        logs,
        packets,
        activeNode,
        alerts
    };
}
