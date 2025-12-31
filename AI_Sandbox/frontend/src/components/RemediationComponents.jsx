import React from 'react';
import { CheckCircle, ChevronRight, ChevronDown, Code, Copy } from 'lucide-react';
import { toast } from 'react-hot-toast';

const RiskEffortBar = ({ label, value, max = 10, color = 'cyan' }) => {
    const colorClasses = {
        green: 'bg-neon-green/60',
        cyan: 'bg-neon-cyan/60',
        orange: 'bg-neon-orange/60'
    };

    const textColors = {
        green: 'text-neon-green',
        cyan: 'text-neon-cyan',
        orange: 'text-neon-orange'
    };

    const labels = {
        low: value <= 3,
        medium: value > 3 && value <= 6,
        high: value > 6
    };

    const levelText = labels.low ? 'Low' : labels.medium ? 'Medium' : 'High';

    return (
        <div className="flex items-center gap-2">
            <span className="text-slate-400 w-32 text-xs">{label}:</span>
            <div className="flex-1 flex gap-0.5">
                {[...Array(value)].map((_, i) => (
                    <div
                        key={`filled-${i}`}
                        className={`h-2 w-full rounded-sm ${colorClasses[color]}`}
                    />
                ))}
                {[...Array(max - value)].map((_, i) => (
                    <div
                        key={`empty-${i}`}
                        className="h-2 w-full bg-slate-700 rounded-sm"
                    />
                ))}
            </div>
            <span className={`${textColors[color]} text-xs w-16`}>{levelText}</span>
        </div>
    );
};

const ProgressDots = ({ steps, currentStep = 0 }) => {
    return (
        <div className="flex items-center gap-2">
            {steps.map((step, index) => (
                <React.Fragment key={index}>
                    <div className="flex items-center gap-1">
                        {index < currentStep ? (
                            <CheckCircle size={12} className="text-neon-green" />
                        ) : index === currentStep ? (
                            <div className="w-3 h-3 rounded-full bg-neon-cyan" />
                        ) : (
                            <div className="w-3 h-3 rounded-full border-2 border-slate-600" />
                        )}
                        <span className={`text-xs ${
                            index <= currentStep ? 'text-slate-300' : 'text-slate-500'
                        }`}>
                            {step}
                        </span>
                    </div>
                    {index < steps.length - 1 && (
                        <ChevronRight size={12} className="text-slate-600" />
                    )}
                </React.Fragment>
            ))}
        </div>
    );
};

const RemediationOption = ({
    title,
    recommended = false,
    advanced = false,
    stepCount,
    riskReduction,
    effort,
    steps,
    codeExamples = [],
    isExpanded,
    onToggle,
    environment
}) => {
    const [showCode, setShowCode] = React.useState({});

    const toggleCode = (index) => {
        setShowCode(prev => ({ ...prev, [index]: !prev[index] }));
    };

    const copyCode = (code, index) => {
        navigator.clipboard.writeText(code);
        toast.success('Code copied to clipboard');
    };

    return (
        <div className={`rounded-lg p-4 transition-all ${
            recommended
                ? 'border border-neon-cyan/30 bg-neon-cyan/5'
                : 'border border-glass-border bg-black/30'
        }`}>
            {/* Header */}
            <button
                onClick={onToggle}
                className="w-full flex items-center justify-between hover:opacity-80 transition-opacity"
            >
                <div className="flex items-center gap-2">
                    {isExpanded ? (
                        <ChevronDown className="text-slate-400" size={18} />
                    ) : (
                        <ChevronRight className="text-slate-400" size={18} />
                    )}
                    <h4 className="font-semibold text-white">{title}</h4>
                    {recommended && (
                        <span className="text-xs px-2 py-0.5 rounded bg-neon-green/20 text-neon-green">
                            ✓ Recommended for your setup
                        </span>
                    )}
                    {advanced && (
                        <span className="text-xs px-2 py-0.5 rounded bg-neon-orange/20 text-neon-orange">
                            Advanced
                        </span>
                    )}
                </div>
                <span className="text-xs text-slate-400">{stepCount} steps</span>
            </button>

            {/* Expanded Content */}
            {isExpanded && (
                <div className="mt-4 space-y-4">
                    {/* Risk/Effort Indicators */}
                    <div className="space-y-2">
                        <RiskEffortBar
                            label="Risk Reduction"
                            value={riskReduction}
                            color="green"
                        />
                        <RiskEffortBar
                            label="Effort"
                            value={effort}
                            color="cyan"
                        />
                    </div>

                    {/* Progress Dots */}
                    {steps && steps.length > 0 && (
                        <ProgressDots
                            steps={steps.map(s => s.title)}
                            currentStep={0}
                        />
                    )}

                    {/* Steps */}
                    <div className="space-y-3 mt-4">
                        {steps && steps.map((step, index) => (
                            <div key={index} className="space-y-2">
                                <div className="flex gap-3 text-sm text-slate-300">
                                    <span className="flex-shrink-0 w-5 h-5 rounded-full bg-neon-cyan/10 text-neon-cyan flex items-center justify-center text-xs font-bold border border-neon-cyan/20">
                                        {index + 1}
                                    </span>
                                    <span className="leading-snug">{step.description}</span>
                                </div>

                                {/* Code Example (Collapsed by default) */}
                                {step.code && (
                                    <div className="ml-8">
                                        <button
                                            onClick={() => toggleCode(index)}
                                            className="flex items-center gap-2 text-xs text-neon-cyan hover:text-neon-cyan/80 transition-colors"
                                        >
                                            <Code size={14} />
                                            <span>
                                                {showCode[index] ? 'Hide' : 'View'} Code Example
                                            </span>
                                        </button>

                                        {showCode[index] && (
                                            <div className="mt-2 relative">
                                                <pre className="bg-black/60 rounded p-3 text-xs overflow-x-auto border border-slate-700">
                                                    <code className="text-slate-300">{step.code}</code>
                                                </pre>
                                                <div className="absolute top-2 right-2 flex gap-1">
                                                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-neon-green/20 text-neon-green">
                                                        Safe
                                                    </span>
                                                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-neon-cyan/20 text-neon-cyan">
                                                        Minimal
                                                    </span>
                                                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-700 text-slate-300">
                                                        Tested
                                                    </span>
                                                    <button
                                                        onClick={() => copyCode(step.code, index)}
                                                        className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 transition-colors"
                                                        title="Copy code"
                                                    >
                                                        <Copy size={10} className="text-slate-300" />
                                                    </button>
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
};

export { RemediationOption, ProgressDots, RiskEffortBar };
