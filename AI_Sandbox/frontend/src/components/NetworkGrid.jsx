import React, { useEffect, useState } from 'react';

const NetworkGrid = () => {
    const [offset, setOffset] = useState({ x: 0, y: 0 });

    useEffect(() => {
        const handleMouseMove = (e) => {
            const x = (e.clientX / window.innerWidth - 0.5) * 20;
            const y = (e.clientY / window.innerHeight - 0.5) * 20;
            setOffset({ x, y });
        };

        window.addEventListener('mousemove', handleMouseMove);
        return () => window.removeEventListener('mousemove', handleMouseMove);
    }, []);

    return (
        <div className="cyber-grid-container">
            <div
                className="cyber-grid"
                style={{
                    transform: `rotateX(60deg) translateX(${offset.x}px) translateY(${offset.y}px)`
                }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-950 via-transparent to-slate-950 pointer-events-none" />
        </div>
    );
};

export default NetworkGrid;
