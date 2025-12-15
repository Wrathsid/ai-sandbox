import React, { useEffect, useRef } from 'react';
import { Bot, User, Terminal, Loader2, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function ChatInterface({ jobHistory, onSubmit }) {
    const scrollRef = useRef(null);

    // Auto-scroll to bottom on new messages
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [jobHistory]);

    return (
        <div className="flex flex-col h-full bg-slate-900/50 backdrop-blur-md rounded-2xl border border-slate-700/50 overflow-hidden relative">
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-slate-700/50 bg-slate-900/80">
                <div className="flex items-center space-x-3">
                    <div className="p-2 bg-cyan-500/10 rounded-lg border border-cyan-500/30">
                        <Bot className="w-5 h-5 text-cyan-400" />
                    </div>
                    <div>
                        <h2 className="font-bold text-slate-100">AI Command Link</h2>
                        <div className="flex items-center space-x-2">
                            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                            <span className="text-xs text-slate-400 font-mono">SYSTEM ONLINE // UNRESTRICTED</span>
                        </div>
                    </div>
                </div>
            </div>

            {/* Chat Area */}
            <div
                ref={scrollRef}
                className="flex-1 overflow-y-auto p-4 space-y-6 scroll-smooth"
            >
                {jobHistory.length === 0 && (
                    <div className="flex flex-col items-center justify-center h-full text-slate-500 space-y-4 opacity-50">
                        <Bot className="w-12 h-12" />
                        <p>System ready. Awaiting inputs...</p>
                    </div>
                )}

                <AnimatePresence initial={false}>
                    {jobHistory.map((job) => (
                        <div key={job.id} className="space-y-4">

                            {/* User Message (Right) */}
                            <motion.div
                                initial={{ opacity: 0, x: 20, scale: 0.95 }}
                                animate={{ opacity: 1, x: 0, scale: 1 }}
                                transition={{
                                    type: "spring",
                                    stiffness: 400,
                                    damping: 25,
                                    mass: 0.5
                                }}
                                className="flex justify-end"
                            >
                                <div className="flex items-start max-w-[80%] space-x-3 flex-row-reverse space-x-reverse">
                                    <div className="w-8 h-8 rounded-full bg-blue-600/20 border border-blue-500/30 flex items-center justify-center shrink-0">
                                        <User className="w-4 h-4 text-blue-400" />
                                    </div>
                                    <div className="bg-blue-600/10 border border-blue-500/20 rounded-2xl rounded-tr-none p-4 text-slate-200 shadow-lg backdrop-blur-sm hover-lift">
                                        <p className="whitespace-pre-wrap">{job.prompt}</p>
                                    </div>
                                </div>
                            </motion.div>

                            {/* Bot Response (Left) */}
                            <motion.div
                                initial={{ opacity: 0, x: -20, scale: 0.95 }}
                                animate={{ opacity: 1, x: 0, scale: 1 }}
                                transition={{
                                    type: "spring",
                                    stiffness: 400,
                                    damping: 25,
                                    mass: 0.5,
                                    delay: 0.1
                                }}
                                className="flex justify-start"
                            >
                                <div className="flex items-start max-w-[90%] space-x-3">
                                    <div className={`w-8 h-8 rounded-full border flex items-center justify-center shrink-0 ${job.status === 'failed'
                                        ? 'bg-red-500/10 border-red-500/30 text-red-400'
                                        : 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400'
                                        }`}>
                                        {job.status === 'running' || job.status === 'pending' ? (
                                            <Loader2 className="w-4 h-4 animate-spin" />
                                        ) : job.status === 'failed' ? (
                                            <AlertTriangle className="w-4 h-4" />
                                        ) : (
                                            <Bot className="w-4 h-4" />
                                        )}
                                    </div>

                                    <div className="space-y-3 w-full">
                                        {/* Status / Plan Bubble */}
                                        <div className="bg-slate-800/60 border border-slate-700 rounded-2xl rounded-tl-none p-4 shadow-lg backdrop-blur-sm">
                                            <div className="flex items-center justify-between mb-2">
                                                <span className="text-xs font-mono text-cyan-400/80">
                                                    ACTION: {job.plan?.action || 'PROCESSING...'}
                                                </span>
                                                {job.status === 'completed' && <CheckCircle2 className="w-3 h-3 text-green-500" />}
                                            </div>

                                            {job.plan?.description && (
                                                <p className="text-sm text-slate-300 mb-2">{job.plan.description}</p>
                                            )}

                                            {/* Executed Script / Code Block */}
                                            {job.plan?.script && (
                                                <div className="mt-3 bg-black/60 rounded-lg border border-slate-800 p-0 overflow-hidden font-mono text-xs">
                                                    <div className="flex items-center px-3 py-1.5 bg-slate-900/80 border-b border-slate-800 text-slate-500">
                                                        <Terminal className="w-3 h-3 mr-2" />
                                                        <span>script.py</span>
                                                    </div>
                                                    <div className="p-3 overflow-x-auto text-green-400/90">
                                                        <pre>{job.plan.script}</pre>
                                                    </div>
                                                </div>
                                            )}

                                            {/* Error State */}
                                            {job.error && (
                                                <div className="mt-2 p-2 bg-red-900/20 border border-red-500/30 rounded text-xs text-red-300">
                                                    Error: {job.error}
                                                </div>
                                            )}
                                        </div>

                                        {/* Execution Logs (If Available) */}
                                        {job.logs && (
                                            <div className="bg-black/40 border border-slate-800 rounded-xl p-3 font-mono text-xs text-slate-400">
                                                <div className="text-slate-600 mb-1">Execution Output:</div>
                                                <pre className="whitespace-pre-wrap">{job.logs}</pre>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </motion.div>
                        </div>
                    ))}

                    {/* Scroll Anchor */}
                    <div ref={scrollRef} />
                </AnimatePresence>
            </div>

            {/* Note: Input is handled by CommandConsole in the parent layout */}
        </div>
    );
}
