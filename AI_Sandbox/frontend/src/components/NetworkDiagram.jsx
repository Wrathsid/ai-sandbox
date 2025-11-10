import React from 'react';

function NetworkDiagram() {
  return (
    <svg viewBox="0 0 800 600" className="w-full h-auto rounded-lg">
      <defs>
        <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
          <polygon points="0 0, 10 3.5, 0 7" fill="#64748b" />
        </marker>
      </defs>
      <rect width="800" height="600" fill="transparent" />
      <text x="400" y="40" textAnchor="middle" fill="#e2e8f0" fontSize="22" fontWeight="bold">AI Sandbox Architecture</text>
      
      {/* Nodes */}
      <g> {/* Frontend */}
        <rect x="50" y="240" width="150" height="80" rx="10" fill="#2563eb" stroke="#3b82f6" strokeWidth="2" />
        <text x="125" y="275" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Frontend</text>
        <text x="125" y="295" textAnchor="middle" fill="#dbeafe" fontSize="12">React UI</text>
      </g>
      <g> {/* Backend */}
        <rect x="325" y="100" width="150" height="80" rx="10" fill="#16a34a" stroke="#22c55e" strokeWidth="2" />
        <text x="400" y="135" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Backend API</text>
        <text x="400" y="155" textAnchor="middle" fill="#dcfce7" fontSize="12">Flask</text>
      </g>
      <g> {/* Gemini */}
        <rect x="550" y="100" width="150" height="80" rx="10" fill="#7c3aed" stroke="#8b5cf6" strokeWidth="2" />
        <text x="625" y="135" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Gemini AI</text>
        <text x="625" y="155" textAnchor="middle" fill="#f5f3ff" fontSize="12">Task Synthesis</text>
      </g>
      <g> {/* Safety Filter */}
        <rect x="325" y="240" width="150" height="80" rx="10" fill="#d97706" stroke="#f59e0b" strokeWidth="2" />
        <text x="400" y="275" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Safety Filter</text>
        <text x="400" y="295" textAnchor="middle" fill="#fffbeb" fontSize="12">Denylist</text>
      </g>
      <g> {/* Runner */}
        <rect x="325" y="420" width="150" height="80" rx="10" fill="#dc2626" stroke="#ef4444" strokeWidth="2" />
        <text x="400" y="455" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Job Runner</text>
        <text x="400" y="475" textAnchor="middle" fill="#fee2e2" fontSize="12">K8s / Docker</text>
      </g>
      <g> {/* Storage */}
        <rect x="550" y="420" width="150" height="80" rx="10" fill="#0891b2" stroke="#06b6d4" strokeWidth="2" />
        <text x="625" y="455" textAnchor="middle" fill="white" fontSize="16" fontWeight="bold">Storage</text>
        <text x="625" y="475" textAnchor="middle" fill="#cffafe" fontSize="12">Logs & Artifacts</text>
      </g>
      
       {/* VULNERABLE HIGHLIGHT */}
        <rect x="315" y="410" width="170" height="100" rx="15" fill="none" stroke="#ef4444" strokeWidth="3" strokeDasharray="8 4" />
        <text x="400" y="535" fill="#f87171" fontSize="12" textAnchor="middle" fontWeight="bold">⚠️ Sandboxed Execution</text>
      
      {/* Arrows */}
      <path d="M200,280 C262,280 262,140 325,140" stroke="#64748b" strokeWidth="2" fill="none" markerEnd="url(#arrowhead)"/>
      <text x="260" y="200" fill="#94a3b8" fontSize="12">API Call</text>
      
      <line x1="400" y1="180" x2="400" y2="240" stroke="#64748b" strokeWidth="2" markerEnd="url(#arrowhead)"/>
      <text x="405" y="215" fill="#94a3b8" fontSize="12">Validate</text>
      
      <line x1="475" y1="140" x2="550" y2="140" stroke="#64748b" strokeWidth="2" markerEnd="url(#arrowhead)"/>
      <text x="505" y="135" fill="#94a3b8" fontSize="12">Prompt</text>
      
      <line x1="400" y1="320" x2="400" y2="420" stroke="#64748b" strokeWidth="2" markerEnd="url(#arrowhead)"/>
      <text x="405" y="370" fill="#94a3b8" fontSize="12">Dispatch</text>
      
      <path d="M475,460 C512,460 512,460 550,460" stroke="#64748b" strokeWidth="2" fill="none" markerEnd="url(#arrowhead)" strokeDasharray="5,5"/>
      <text x="500" y="455" fill="#94a3b8" fontSize="12">Store</text>
    </svg>
  );
}

export default NetworkDiagram;

