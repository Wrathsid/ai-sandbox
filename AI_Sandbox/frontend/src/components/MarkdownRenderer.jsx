import React from 'react';

/**
 * Lightweight markdown renderer for AI responses
 * Supports: Headers, Bold, Italic, Lists, Code blocks
 */
const MarkdownRenderer = ({ content }) => {
    if (!content) return null;

    const renderMarkdown = (text) => {
        const lines = text.split('\n');
        const elements = [];
        let inCodeBlock = false;
        let codeBlockLines = [];
        let listItems = [];

        const flushList = () => {
            if (listItems.length > 0) {
                elements.push(
                    <ul key={`list-${elements.length}`} className="list-disc list-inside space-y-2 my-4 ml-4">
                        {listItems.map((item, idx) => (
                            <li key={idx} className="text-slate-300 text-base leading-relaxed">
                                {renderInlineFormatting(item)}
                            </li>
                        ))}
                    </ul>
                );
                listItems = [];
            }
        };

        lines.forEach((line, index) => {
            // Code blocks
            if (line.trim().startsWith('```')) {
                if (inCodeBlock) {
                    elements.push(
                        <pre key={`code-${index}`} className="bg-slate-900/80 rounded-lg p-4 my-4 overflow-x-auto border border-neon-cyan/20">
                            <code className="text-sm text-neon-green font-mono">
                                {codeBlockLines.join('\n')}
                            </code>
                        </pre>
                    );
                    codeBlockLines = [];
                    inCodeBlock = false;
                } else {
                    flushList();
                    inCodeBlock = true;
                }
                return;
            }

            if (inCodeBlock) {
                codeBlockLines.push(line);
                return;
            }

            // Headers
            if (line.startsWith('###')) {
                flushList();
                elements.push(
                    <h3 key={`h3-${index}`} className="text-xl font-bold text-neon-cyan mt-6 mb-3">
                        {renderInlineFormatting(line.replace(/^###\s*/, ''))}
                    </h3>
                );
            } else if (line.startsWith('##')) {
                flushList();
                elements.push(
                    <h2 key={`h2-${index}`} className="text-2xl font-bold text-neon-cyan mt-6 mb-4">
                        {renderInlineFormatting(line.replace(/^##\s*/, ''))}
                    </h2>
                );
            } else if (line.startsWith('#')) {
                flushList();
                elements.push(
                    <h1 key={`h1-${index}`} className="text-3xl font-bold text-neon-cyan mt-6 mb-4">
                        {renderInlineFormatting(line.replace(/^#\s*/, ''))}
                    </h1>
                );
            }
            // Lists
            else if (line.trim().match(/^[-*]\s/)) {
                const content = line.trim().replace(/^[-*]\s/, '');
                listItems.push(content);
            }
            // Numbered lists
            else if (line.trim().match(/^\d+\.\s/)) {
                flushList();
                const content = line.trim().replace(/^\d+\.\s/, '');
                listItems.push(content);
            }
            // Regular paragraphs
            else if (line.trim()) {
                flushList();
                elements.push(
                    <p key={`p-${index}`} className="text-slate-300 text-base leading-relaxed my-3">
                        {renderInlineFormatting(line)}
                    </p>
                );
            }
            // Empty lines
            else {
                flushList();
                if (elements.length > 0) {
                    elements.push(<div key={`space-${index}`} className="h-2" />);
                }
            }
        });

        flushList();
        return elements;
    };

    const renderInlineFormatting = (text) => {
        if (!text) return null;

        const parts = [];
        let remaining = text;
        let key = 0;

        while (remaining.length > 0) {
            // Bold **text**
            const boldMatch = remaining.match(/\*\*(.*?)\*\*/);
            if (boldMatch && boldMatch.index === 0) {
                parts.push(
                    <strong key={`bold-${key++}`} className="text-white font-bold">
                        {boldMatch[1]}
                    </strong>
                );
                remaining = remaining.slice(boldMatch[0].length);
                continue;
            }

            // Italic *text*
            const italicMatch = remaining.match(/\*(.*?)\*/);
            if (italicMatch && italicMatch.index === 0) {
                parts.push(
                    <em key={`italic-${key++}`} className="text-neon-cyan italic">
                        {italicMatch[1]}
                    </em>
                );
                remaining = remaining.slice(italicMatch[0].length);
                continue;
            }

            // Inline code `code`
            const codeMatch = remaining.match(/`(.*?)`/);
            if (codeMatch && codeMatch.index === 0) {
                parts.push(
                    <code key={`code-${key++}`} className="bg-slate-800 px-2 py-1 rounded text-neon-green font-mono text-sm">
                        {codeMatch[1]}
                    </code>
                );
                remaining = remaining.slice(codeMatch[0].length);
                continue;
            }

            // Find next special character
            const nextSpecial = remaining.search(/[*`]/);
            if (nextSpecial === -1) {
                parts.push(remaining);
                break;
            }

            // Add text before special character
            if (nextSpecial > 0) {
                parts.push(remaining.slice(0, nextSpecial));
                remaining = remaining.slice(nextSpecial);
            } else {
                // Special character didn't match, treat as regular text
                parts.push(remaining[0]);
                remaining = remaining.slice(1);
            }
        }

        return parts;
    };

    return (
        <div className="markdown-content space-y-2">
            {renderMarkdown(content)}
        </div>
    );
};

export default MarkdownRenderer;
