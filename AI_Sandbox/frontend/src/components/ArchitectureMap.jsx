import { motion } from 'framer-motion';
import { User, Server, Database, Shield, Lock, Globe, AlertTriangle } from 'lucide-react';

const NODES = {
    USER: { x: 100, y: 150, label: 'Attacker', icon: User, color: '#ec4899' }, // Pink for attacker
    WAF: { x: 300, y: 150, label: 'WAF / API', icon: Shield, color: '#8b5cf6' },
    CONTAINER: { x: 500, y: 150, label: 'Exec Container', icon: Server, color: '#06b6d4' },
    IAM: { x: 500, y: 300, label: 'IAM Role', icon: Lock, color: '#eab308' },
    S3: { x: 700, y: 150, label: 'S3 Buckets', icon: Database, color: '#10b981' },
    C2: { x: 300, y: 350, label: 'Exfil / Logs', icon: Globe, color: '#f43f5e' },
};

export default function ArchitectureMap({ activeNode, packets, customData }) {

    // Internal Helper Component for Nodes
    const ResourceNode = ({ x, y, label, type, active }) => {
        const config = NODES[type] || NODES.S3;
        const Icon = config.icon;

        return (
            <g transform={`translate(${x}, ${y})`}>
                <circle
                    r="20"
                    fill={active ? config.color : '#0f172a'}
                    stroke={config.color}
                    strokeWidth={active ? 2 : 1}
                    opacity={active ? 1 : 0.5}
                />
                {active && (
                    <circle r="28" stroke={config.color} strokeWidth="1" opacity="0.3" className="animate-pulse" />
                )}
                <foreignObject x="-10" y="-10" width="20" height="20">
                    <Icon size={20} color={active ? '#ffffff' : config.color} />
                </foreignObject>
                <text
                    y="35"
                    textAnchor="middle"
                    fill={active ? config.color : '#64748b'}
                    fontSize="10"
                    fontWeight={active ? "bold" : "normal"}
                >
                    {label}
                </text>
            </g>
        );
    };

    // Compute Nodes (Dynamic based on real data or fallback)
    // If customData.ec2_instances exists (even if empty), use it. Only fallback if data is missing.
    const ec2Instances = customData?.ec2_instances ? customData.ec2_instances : [];

    const securityGroups = customData?.security_groups || [];

    return (
        <div className="flex-1 relative bg-[#020610] overflow-hidden flex items-center justify-center p-8">
            {/* Circuit Board Background Pattern */}
            <div className="absolute inset-0 opacity-10"
                style={{ backgroundImage: 'radial-gradient(circle at 2px 2px, rgba(6,182,212,0.5) 1px, transparent 0)', backgroundSize: '40px 40px' }} />

            <div className="relative w-full max-w-5xl aspect-video border border-slate-800/50 rounded-xl bg-[#050914]/50 backdrop-blur-sm shadow-2xl shadow-black relative overflow-visible">

                {/* Main Diagram */}
                <svg viewBox="0 0 1000 600" className="w-full h-full drop-shadow-[0_0_15px_rgba(6,182,212,0.1)]">

                    <defs>
                        <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="28" refY="3.5" orient="auto">
                            <polygon points="0 0, 10 3.5, 0 7" fill="#06b6d4" />
                        </marker>
                        <filter id="glow-red">
                            <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
                            <feMerge>
                                <feMergeNode in="coloredBlur" />
                                <feMergeNode in="SourceGraphic" />
                            </feMerge>
                        </filter>
                    </defs>

                    {/* ZONES */}
                    {/* User Zone */}
                    <rect x="50" y="200" width="120" height="200" rx="10" fill="rgba(30, 41, 59, 0.3)" stroke="#334155" strokeDasharray="4 4" />
                    <text x="110" y="190" fill="#64748b" fontSize="12" textAnchor="middle">Attacker Zone</text>

                    {/* Edge Zone (WAF) */}
                    <rect x="220" y="150" width="120" height="300" rx="10" fill="rgba(30, 41, 59, 0.3)" stroke="#334155" strokeDasharray="4 4" />
                    <text x="280" y="140" fill="#64748b" fontSize="12" textAnchor="middle">Edge Protection</text>

                    {/* App Zone (Container + IAM) */}
                    <rect x="400" y="100" width="200" height="400" rx="10" fill="rgba(30, 41, 59, 0.3)" stroke="#334155" strokeDasharray="4 4" />
                    <text x="500" y="90" fill="#64748b" fontSize="12" textAnchor="middle">Application Layer</text>

                    {/* Data Zone (S3) */}
                    <rect x="650" y="50" width="150" height="250" rx="10" fill="rgba(30, 41, 59, 0.3)" stroke="#334155" strokeDasharray="4 4" />
                    <text x="725" y="40" fill="#64748b" fontSize="12" textAnchor="middle">Data Layer (S3)</text>

                    {/* NEW: Compute Zone (EC2) */}
                    <rect x="650" y="320" width="300" height="230" rx="10"
                        fill="rgba(30, 41, 59, 0.3)" stroke={securityGroups.some(sg => JSON.stringify(sg).includes('0.0.0.0/0')) ? "#ef4444" : "#334155"}
                        strokeWidth={securityGroups.some(sg => JSON.stringify(sg).includes('0.0.0.0/0')) ? "2" : "1"}
                        strokeDasharray="4 4" />
                    <text x="800" y="310" fill={securityGroups.some(sg => JSON.stringify(sg).includes('0.0.0.0/0')) ? "#f87171" : "#64748b"} fontSize="12" textAnchor="middle">
                        Compute Layer {securityGroups.some(sg => JSON.stringify(sg).includes('0.0.0.0/0')) ? "(VULNERABLE SG)" : ""}
                    </text>

                    {/* NEW: Identity Zone (IAM) - Bottom Left */}
                    <rect x="220" y="470" width="350" height="100" rx="10" fill="rgba(234, 179, 8, 0.05)" stroke="#eab308" strokeDasharray="4 4" strokeOpacity="0.3" />
                    <text x="395" y="460" fill="#eab308" fontSize="12" textAnchor="middle">Identity Layer (IAM)</text>

                    {/* IAM Nodes */}
                    <g transform="translate(230, 490)">
                        {customData?.iam_roles?.slice(0, 3).map((role, idx) => (
                            <ResourceNode
                                key={role.RoleId}
                                x={50 + (idx * 100)}
                                y={35}
                                label={role.RoleName.length > 10 ? role.RoleName.substring(0, 8) + '...' : role.RoleName}
                                type="IAM"
                                active={role.IsAdmin}
                            />
                        ))}
                        {(!customData?.iam_roles || customData.iam_roles.length === 0) && (
                            <text x="175" y="40" fill="#64748b" fontSize="10" textAnchor="middle">Reading IAM...</text>
                        )}
                    </g>

                    {/* Connections */}
                    <g stroke="#1e293b" strokeWidth="2">
                        {/* User -> WAF */}
                        <line x1="100" y1="150" x2="300" y2="150" />
                        {/* WAF -> Container */}
                        <line x1="300" y1="150" x2="500" y2="150" />
                        {/* Container -> IAM */}
                        <line x1="500" y1="150" x2="500" y2="300" />
                        {/* Container -> S3 */}
                        <line x1="500" y1="150" x2="700" y2="150" />
                        {/* Container -> C2 (Exfil) */}
                        <line x1="500" y1="150" x2="300" y2="350" strokeDasharray="5,5" stroke="#f43f5e" opacity="0.5" />
                    </g>

                    {/* Active Packet Animations */}
                    {packets.map(pkt => {
                        const start = NODES[pkt.from];
                        const end = NODES[pkt.to];
                        if (!start || !end) return null;

                        return (
                            <motion.circle
                                key={pkt.id}
                                r="6"
                                fill={pkt.color || '#22d3ee'}
                                initial={{ cx: start.x, cy: start.y }}
                                animate={{ cx: end.x, cy: end.y }}
                                transition={{ duration: 1.5, ease: "linear" }}
                            >
                                <title>{pkt.label}</title>
                            </motion.circle>
                        );
                    })}

                    {/* S3 Nodes */}
                    <g transform="translate(680, 80)">
                        {/* We can dynamically render these too if we wanted, but static bucket icon is fine for now */}
                        <ResourceNode x={45} y={50} label="Sensitive Bucket" type="S3" active={activeNode === 'S3'} />
                        <ResourceNode x={45} y={150} label="Public Logs" type="S3" active={false} />
                    </g>


                    {/* EC2 Nodes (Dynamic) */}
                    <g transform="translate(670, 350)">
                        {ec2Instances.slice(0, 4).map((instance, idx) => (
                            <g key={instance.InstanceId} transform={`translate(${(idx % 2) * 140}, ${Math.floor(idx / 2) * 90})`}>
                                <rect x="0" y="0" width="120" height="70" rx="4"
                                    fill="#0f172a"
                                    stroke={instance.State === 'running' ? '#10b981' : '#64748b'}
                                    strokeWidth="1" />

                                {/* Instance Icon */}
                                <rect x="10" y="15" width="20" height="20" rx="2" fill={instance.State === 'running' ? '#10b981' : '#64748b'} opacity="0.2" />
                                <text x="20" y="30" fill={instance.State === 'running' ? '#10b981' : '#64748b'} fontSize="14" textAnchor="middle" fontWeight="bold">C</text>

                                {/* Instance Details */}
                                <text x="40" y="25" fill="#e2e8f0" fontSize="10" fontWeight="bold">
                                    {instance.InstanceId.substring(0, 10)}...
                                </text>
                                <text x="40" y="40" fill="#94a3b8" fontSize="8">
                                    {instance.InstanceType} • {instance.State}
                                </text>
                                <text x="40" y="52" fill="#64748b" fontSize="8">
                                    {instance.PublicIp || 'No Public IP'}
                                </text>
                            </g>
                        ))}
                        {ec2Instances.length === 0 && (
                            <text x="150" y="100" fill="#475569" fontSize="14" textAnchor="middle">No Instances Found</text>
                        )}
                    </g>

                    {/* Nodes */}
                    {Object.entries(NODES).map(([key, node]) => {
                        const isActive = activeNode === key;
                        const Icon = node.icon;

                        return (
                            <g key={key}>
                                {/* Glow Ring */}
                                {isActive && (
                                    <motion.circle
                                        cx={node.x}
                                        cy={node.y}
                                        r="35"
                                        fill="none"
                                        stroke={node.color}
                                        strokeWidth="2"
                                        initial={{ opacity: 0, scale: 0.8 }}
                                        animate={{ opacity: 1, scale: 1.2 }}
                                        transition={{ repeat: Infinity, duration: 1.5 }}
                                    />
                                )}

                                {/* Node Body */}
                                <circle
                                    cx={node.x}
                                    cy={node.y}
                                    r="25"
                                    fill="#0f172a"
                                    stroke={isActive ? node.color : '#334155'}
                                    strokeWidth={isActive ? 3 : 2}
                                    className="transition-colors duration-300"
                                />

                                {/* Icon (ForeignObject for React Component) */}
                                <foreignObject x={node.x - 12} y={node.y - 12} width="24" height="24">
                                    <div className="flex items-center justify-center w-full h-full">
                                        <Icon
                                            size={20}
                                            color={isActive ? node.color : '#64748b'}
                                        />
                                    </div>
                                </foreignObject>

                                {/* Label */}
                                <text
                                    x={node.x}
                                    y={node.y + 45}
                                    textAnchor="middle"
                                    fill={isActive ? node.color : '#64748b'}
                                    fontSize="12"
                                    fontFamily="monospace"
                                    fontWeight="bold"
                                >
                                    {node.label}
                                </text>
                            </g>
                        );
                    })}
                </svg>

                {/* Legend / Overlay info could go here */}
            </div>
        </div>
    );
}
