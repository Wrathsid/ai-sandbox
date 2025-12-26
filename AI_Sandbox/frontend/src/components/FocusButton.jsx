import React from 'react';
import { Maximize2, Minimize2 } from 'lucide-react';
import { motion } from 'framer-motion';

const FocusButton = ({ isFocused, onToggle }) => {
    return (
        <motion.button
            onClick={onToggle}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className={`
        fixed bottom-6 right-6 z-50 
        p-3 rounded-full 
        flex items-center justify-center 
        transition-all duration-300
        border border-cyan-500/30
        group
        ${isFocused
                    ? 'bg-cyan-500/10 text-cyan-400 shadow-[0_0_15px_rgba(51,225,255,0.2)]'
                    : 'bg-slate-800/80 text-slate-400 hover:bg-slate-700'
                }
      `}
            title="Toggle Focus Mode (Press 'F')"
        >
            {isFocused ? <Minimize2 className="w-5 h-5" /> : <Maximize2 className="w-5 h-5" />}

            <span className="absolute right-full mr-3 px-2 py-1 bg-black/80 text-xs rounded text-cyan-400 opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none border border-cyan-900/50">
                Focus Mode <span className="text-slate-500 text-[10px] ml-1">[F]</span>
            </span>
        </motion.button>
    );
};

export default FocusButton;
