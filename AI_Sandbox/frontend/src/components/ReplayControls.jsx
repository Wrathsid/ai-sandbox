import React from 'react';

const ReplayControls = ({ totalEvents, currentIndex, onSeek, isPlaying, onTogglePlay, playbackSpeed, onSpeedChange }) => {
    const progress = totalEvents > 1 ? (currentIndex / (totalEvents - 1)) * 100 : 0;

    return (
        <div className="hud-panel p-3 rounded-lg flex items-center gap-4 mt-4">
            <button
                onClick={onTogglePlay}
                className="w-8 h-8 flex items-center justify-center rounded-full bg-cyan-950 border border-cyan-500/50 text-cyan-400 hover:bg-cyan-900 hover:border-cyan-400 transition-colors"
            >
                {isPlaying ? '⏸' : '▶'}
            </button>

            <div className="flex-1 relative h-2 bg-slate-900 rounded-full overflow-hidden group">
                <div
                    className="absolute top-0 left-0 h-full bg-cyan-600 shadow-[0_0_10px_rgba(6,182,212,0.5)] transition-all duration-300 ease-linear"
                    style={{ width: `${progress}%` }}
                />
                <input
                    type="range"
                    min="0"
                    max={totalEvents - 1}
                    value={currentIndex}
                    onChange={(e) => onSeek(parseInt(e.target.value))}
                    className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                    disabled={totalEvents <= 1}
                />
            </div>

            <div className="flex items-center gap-2">
                {['1x', '2x', '4x'].map(speed => (
                    <button
                        key={speed}
                        onClick={() => onSpeedChange(parseInt(speed))}
                        className={`text-[10px] font-mono px-2 py-1 rounded border ${playbackSpeed === parseInt(speed)
                                ? 'bg-cyan-900/50 border-cyan-500 text-cyan-200'
                                : 'bg-transparent border-slate-700 text-slate-500 hover:text-slate-300'
                            }`}
                    >
                        {speed}
                    </button>
                ))}
            </div>

            <div className="font-mono text-xs text-cyan-400 w-16 text-right">
                {currentIndex + 1} / {totalEvents || 0}
            </div>
        </div>
    );
};

export default ReplayControls;
