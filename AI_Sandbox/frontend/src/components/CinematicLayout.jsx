import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import FocusButton from './FocusButton';
import '../cyberpunk_theme.css';

const CinematicLayout = ({ leftPanel, centerPanel, rightPanel, bottomPanel, children }) => {
    const [focusMode, setFocusMode] = useState(false);

    useEffect(() => {
        const handleKeyDown = (e) => {
            // Toggle focus on 'F' if not typing in an input
            if (e.key.toLowerCase() === 'f' &&
                !['input', 'textarea'].includes(document.activeElement.tagName.toLowerCase())) {
                setFocusMode(prev => !prev);
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, []);

    return (
        <div className={`
      min-h-screen w-full bg-[#020617] text-slate-200 
      selection:bg-cyan-500/20 selection:text-cyan-200
      overflow-hidden flex flex-col relative
      ${focusMode ? 'focus-mode-active' : ''}
    `}>
            {/* Background Grid */}
            <div className="absolute inset-0 z-0 opacity-20 pointer-events-none overflow-hidden">
                <div className="perspective-grid w-full h-full">
                    <div className="grid-plane"></div>
                </div>
            </div>

            {/* Main Content Grid */}
            <div className="flex-1 relative z-10 p-4 h-full flex flex-col md:flex-row gap-4 max-h-screen overflow-hidden">

                {/* Left Panel (Missions) */}
                <AnimatePresence>
                    {!focusMode && (
                        <motion.aside
                            initial={{ x: -300, opacity: 0 }}
                            animate={{ x: 0, opacity: 1 }}
                            exit={{ x: -300, opacity: 0 }}
                            transition={{
                                type: "spring",
                                stiffness: 300,
                                damping: 30,
                                mass: 0.8,
                                opacity: { duration: 0.3 }
                            }}
                            className="w-full md:w-72 flex-shrink-0 flex flex-col gap-4 overflow-hidden"
                        >
                            <div className="h-full glass-panel rounded-xl p-4 overflow-y-auto cyber-scrollbar smooth-scroll">
                                {leftPanel}
                            </div>
                        </motion.aside>
                    )}
                </AnimatePresence>

                {/* Center Panel (Command Console) */}
                <motion.main
                    layout
                    className="flex-1 flex flex-col gap-4 relative min-w-0"
                >
                    <div className="flex-1 flex flex-col justify-center max-w-4xl mx-auto w-full">
                        {centerPanel || children}
                    </div>

                    {/* Bottom HUD - Always visible but adaptable */}
                    <div className="h-32 glass-panel rounded-xl p-3 overflow-hidden mt-auto">
                        {bottomPanel}
                    </div>
                </motion.main>

                {/* Right Panel (Threat Feed) */}
                <AnimatePresence>
                    {!focusMode && (
                        <motion.aside
                            initial={{ x: 300, opacity: 0 }}
                            animate={{ x: 0, opacity: 1 }}
                            exit={{ x: 300, opacity: 0 }}
                            transition={{
                                type: "spring",
                                stiffness: 300,
                                damping: 30,
                                mass: 0.8,
                                opacity: { duration: 0.3 }
                            }}
                            className="w-full md:w-80 flex-shrink-0 flex flex-col gap-4 overflow-hidden"
                        >
                            <div className="h-full glass-panel rounded-xl p-4 overflow-y-auto cyber-scrollbar smooth-scroll">
                                {rightPanel}
                            </div>
                        </motion.aside>
                    )}
                </AnimatePresence>

            </div>

            {/* Focus Overlay - Darkens background in Focus Mode */}
            <div
                id="focus-overlay"
                className="absolute inset-0 bg-black/40 z-0 opacity-0 pointer-events-none transition-opacity duration-500"
            />

            <FocusButton isFocused={focusMode} onToggle={() => setFocusMode(!focusMode)} />
        </div>
    );
};

export default CinematicLayout;
