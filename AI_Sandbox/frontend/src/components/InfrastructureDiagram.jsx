import React from 'react';
import { motion } from 'framer-motion';
import { Server, Database, Cloud, Shield, Lock, Globe, Box, Cpu, Network } from 'lucide-react';
import '../cyberpunk.css';

const InfrastructureDiagram = () => {
    
    const ResourceCard = ({ title, type, status, details, icon: Icon, color }) => (
        <motion.div 
            whileHover={{ scale: 1.05, y: -5 }}
            className={`group relative bg-bg-900/80 backdrop-blur-md border border-${color}/30 p-5 rounded-xl transition-all duration-300 hover:border-${color} hover:shadow-[0_0_20px_rgba(var(--color-${color}),0.2)]`}
        >
            <div className={`absolute -top-3 -right-3 w-8 h-8 rounded-full bg-${color}/20 border border-${color} flex items-center justify-center group-hover:bg-${color} group-hover:text-black transition-colors`}>
                <Icon size={16} className={`text-${color} group-hover:text-black`} />
            </div>
            
            <h3 className={`text-lg font-bold text-${color} mb-1 flex items-center gap-2 pr-4`}>
                {title}
            </h3>
            <div className="text-xs text-slate-500 uppercase tracking-widest mb-3">{type}</div>
            
            <div className="space-y-2">
                <div className="flex items-center justify-between text-sm bg-black/20 p-2 rounded">
                    <span className="text-slate-400">Status</span>
                    <span className="text-emerald-400 font-bold flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                        {status}
                    </span>
                </div>
                {details.map((detail, idx) => (
                    <div key={idx} className="flex items-center justify-between text-xs border-b border-white/5 py-1">
                        <span className="text-slate-400">{detail.label}</span>
                        <span className="text-slate-200 font-mono">{detail.value}</span>
                    </div>
                ))}
            </div>

            {/* Hover Tooltip Overlay */}
            <div className="absolute inset-0 bg-black/90 rounded-xl p-4 opacity-0 group-hover:opacity-100 transition-opacity duration-300 flex flex-col justify-center items-center text-center pointer-events-none z-20">
                <Shield className={`w-8 h-8 text-${color} mb-2`} />
                <h4 className="font-bold text-white mb-1">Security Posture</h4>
                <p className="text-xs text-slate-300">
                    Configuration hardened. <br/>
                    Monitoring enabled via CloudTrail & GuardDuty.
                </p>
            </div>
        </motion.div>
    );

    return (
        <div className="min-h-screen bg-bg-950 text-slate-200 font-mono p-8">
             <header className="mb-10 text-center">
                <h1 className="text-3xl font-bold text-white tracking-tight flex items-center justify-center gap-3">
                    <Cloud className="w-8 h-8 text-neon-cyan" />
                    AWS INFRASTRUCTURE ARCHITECTURE
                </h1>
                <p className="text-slate-400 mt-2">
                    Interactive visualization of the deployed sandbox environment and security layers
                </p>
            </header>

            <div className="max-w-6xl mx-auto relative min-h-[600px] p-8 glass-panel border-glass-border bg-[url('https://www.transparenttextures.com/patterns/cubes.png')]">
                
                {/* AWS Region Box */}
                <div className="absolute inset-0 border-2 border-dashed border-slate-700 rounded-3xl pointer-events-none"></div>
                <div className="absolute top-4 left-4 flex items-center gap-2 text-slate-500 bg-bg-900/80 px-3 py-1 rounded border border-slate-700">
                    <Globe size={14} />
                    <span className="text-xs font-bold">ap-southeast-1 (Singapore)</span>
                </div>

                {/* VPC Box */}
                <div className="absolute inset-8 top-16 border-2 border-neon-purple/30 rounded-2xl bg-neon-purple/5 pointer-events-none"></div>
                <div className="absolute top-20 left-12 flex items-center gap-2 text-neon-purple bg-bg-900/90 px-3 py-1 rounded border border-neon-purple/30 shadow-[0_0_15px_rgba(168,85,247,0.2)]">
                    <Network size={14} />
                    <span className="text-xs font-bold">VPC (AI_Sandbox_Network)</span>
                </div>

                {/* Layout Grid */}
                <div className="relative z-10 grid grid-cols-1 md:grid-cols-3 gap-8 mt-20 px-8">
                    
                    {/* Column 1: Public Subnet */}
                    <div className="space-y-8 flex flex-col justify-center">
                        <div className="text-center text-xs text-neon-cyan uppercase tracking-widest mb-2 font-bold bg-bg-900/80 py-1 rounded">Public Subnet</div>
                        
                        <ResourceCard 
                            title="Application Load Balancer" 
                            type="Network Layer" 
                            status="Active" 
                            icon={Network} 
                            color="neon-cyan"
                            details={[
                                { label: "Scheme", value: "Internet-facing" },
                                { label: "Listeners", value: "HTTP:80" },
                                { label: "WAF", value: "Enabled" }
                            ]} 
                        />

                         <ResourceCard 
                            title="NAT Gateway" 
                            type="Network Layer" 
                            status="Online" 
                            icon={Router} 
                            color="blue-400"
                            details={[
                                { label: "Type", value: "Public" },
                                { label: "Elastic IP", value: "Allocated" }
                            ]} 
                        />
                    </div>

                    {/* Column 2: Private Subnet (App) */}
                    <div className="space-y-8 flex flex-col justify-center">
                        <div className="text-center text-xs text-neon-orange uppercase tracking-widest mb-2 font-bold bg-bg-900/80 py-1 rounded">Private Subnet (App)</div>

                        <ResourceCard 
                            title="EKS Cluster (Node Group)" 
                            type="Compute" 
                            status="Scaled" 
                            icon={Server} 
                            color="neon-orange"
                            details={[
                                { label: "Instance", value: "t3.medium" },
                                { label: "Scaling", value: "Auto (1-2)" },
                                { label: "Runtime", value: "Containerd" }
                            ]} 
                        />

                         <ResourceCard 
                            title="Security Scanner Service" 
                            type="Microservice" 
                            status="Running" 
                            icon={Cpu} 
                            color="purple-400"
                            details={[
                                { label: "Replica", value: "1/1" },
                                { label: "Port", value: "5000" }
                            ]} 
                        />
                    </div>

                    {/* Column 3: Private Subnet (Data) */}
                    <div className="space-y-8 flex flex-col justify-center">
                        <div className="text-center text-xs text-neon-green uppercase tracking-widest mb-2 font-bold bg-bg-900/80 py-1 rounded">Private Subnet (Data)</div>

                        <ResourceCard 
                            title="RDS PostgreSQL" 
                            type="Database" 
                            status="Encrypted" 
                            icon={Database} 
                            color="neon-green"
                            details={[
                                { label: "Engine", value: "Postgres 16" },
                                { label: "Storage", value: "gp3 SSD" },
                                { label: "Encryption", value: "KMS" }
                            ]} 
                        />

                        <ResourceCard 
                            title="S3 Bucket (Logs)" 
                            type="Storage" 
                            status="Private" 
                            icon={Box} 
                            color="yellow-400"
                            details={[
                                { label: "Versioning", value: "Enabled" },
                                { label: "Access", value: "Blocked Public" }
                            ]} 
                        />
                    </div>

                </div>

                {/* Connecting Lines (Visual Only) */}
                <svg className="absolute inset-0 w-full h-full z-0 pointer-events-none opacity-30 stroke-slate-500" style={{strokeWidth: 2, fill: 'none'}}>
                    {/* Draw connecting lines here if precise coordinates known, or rely on grid layout visual implication */}
                    <path d="M 300 250 L 500 250" strokeDasharray="5,5" className="animate-pulse" />
                </svg>

            </div>
        </div>
    );
};

export default InfrastructureDiagram;
