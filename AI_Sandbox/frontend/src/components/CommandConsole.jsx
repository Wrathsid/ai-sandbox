import { Terminal, Send, Play } from 'lucide-react';
import { useState } from 'react';

export default function CommandConsole({ onExecute, isProcessing }) {
    const [input, setInput] = useState('');

    const handleSubmit = (e) => {
        e.preventDefault();
        if (input.trim() && !isProcessing) {
            onExecute(input);
            setInput('');
        }
    };

    return (
        <div className="h-64 border-t border-slate-800 bg-[#080c16] flex flex-col font-mono text-sm relative z-20">
            {/* Console Header */}
            <div className="h-8 border-b border-slate-800 flex items-center justify-between px-3 bg-[#0B1120]">
                <div className="flex items-center gap-2 text-slate-400 text-xs">
                    <Terminal className="w-3 h-3" />
                    <span>ATTACKER CONSOLE // bash --restricted</span>
                </div>
                <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-slate-600" />
                    <span className="w-2 h-2 rounded-full bg-slate-600" />
                </div>
            </div>

            {/* Output Area (History would go here, simplifying for prompt first) */}
            <div className="flex-1 p-3 text-slate-400 overflow-y-auto custom-scrollbar">
                <div className="text-slate-500 italic mb-2"># System ready. Waiting for injection payload...</div>
            </div>

            {/* Input Area */}
            <form onSubmit={handleSubmit} className="p-3 bg-[#050914] border-t border-slate-800 flex items-center gap-2">
                <span className="text-cyan-500 font-bold">$</span>
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Enter prompt injection or system command..."
                    className="flex-1 bg-transparent border-none focus:ring-0 text-slate-100 placeholder:text-slate-600 font-mono"
                    disabled={isProcessing}
                />
                <button
                    type="submit"
                    disabled={!input.trim() || isProcessing}
                    className="p-2 hover:bg-slate-800 rounded text-cyan-400 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                    {isProcessing ? <div className="w-4 h-4 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin" /> : <Send className="w-4 h-4" />}
                </button>
            </form>
        </div>
    );
}
