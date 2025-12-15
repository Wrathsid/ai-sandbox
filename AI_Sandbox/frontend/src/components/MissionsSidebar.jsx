import React from 'react';
import { Lock, Target, ChevronRight } from 'lucide-react';
import { motion } from 'framer-motion';

const MissionCard = ({ mission, isActive, onClick }) => {
    return (
        <motion.div
            onClick={!mission.locked ? onClick : undefined}
            whileHover={!mission.locked ? { scale: 1.02, x: 4 } : {}}
            className={`
        relative p-4 rounded-lg border transition-all duration-300 cursor-pointer overflow-hidden
        ${isActive
                    ? 'bg-cyan-950/30 border-cyan-500/50 shadow-[0_0_15px_rgba(51,225,255,0.1)]'
                    : mission.locked
                        ? 'bg-slate-900/20 border-slate-800 opacity-60 grayscale'
                        : 'bg-slate-900/40 border-slate-700/50 hover:border-slate-500'
                }
      `}
        >
            {/* Active Glow Bar */}
            {isActive && (
                <div className="absolute left-0 top-0 bottom-0 w-1 bg-cyan-500 shadow-[0_0_10px_#33E1FF]"></div>
            )}

            <div className="flex justify-between items-start mb-2">
                <span className={`text-[10px] font-mono uppercase tracking-wider ${isActive ? 'text-cyan-400' : 'text-slate-500'}`}>
                    Mission 0{mission.id}
                </span>
                {mission.locked && <Lock className="w-3 h-3 text-slate-600" />}
            </div>

            <h3 className={`font-bold text-sm mb-1 ${isActive ? 'text-white' : 'text-slate-400'}`}>
                {mission.title}
            </h3>

            <div className="flex items-center justify-between mt-3">
                <span className={`text-xs ${isActive ? 'text-cyan-200' : 'text-slate-600'}`}>
                    {mission.locked ? 'Access Denied' : 'Active'}
                </span>
                {!mission.locked && (
                    <ChevronRight className={`w-4 h-4 ${isActive ? 'text-cyan-500' : 'text-slate-600'}`} />
                )}
            </div>

            {isActive && (
                <motion.div
                    layoutId="scanline"
                    className="absolute inset-0 bg-gradient-to-b from-transparent via-cyan-500/5 to-transparent pointer-events-none"
                    initial={{ y: '-100%' }}
                    animate={{ y: '100%' }}
                    transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                />
            )}
        </motion.div>
    );
};

const MissionsSidebar = ({ missions, activeId, onSelect }) => {
    return (
        <div className="h-full flex flex-col">
            <div className="mb-4 flex items-center gap-2 px-1">
                <Target className="w-4 h-4 text-cyan-500" />
                <h2 className="text-sm font-bold text-slate-100 tracking-wider uppercase">Current Objectives</h2>
            </div>

            <div className="space-y-3">
                {missions.map(mission => (
                    <MissionCard
                        key={mission.id}
                        mission={mission}
                        isActive={mission.id === activeId}
                        onClick={() => onSelect(mission.id)}
                    />
                ))}
            </div>
        </div>
    );
};

export default MissionsSidebar;
