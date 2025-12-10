import React, { useMemo, useState, useEffect, useRef } from 'react';
import axios from 'axios';
import NetworkGrid from './NetworkGrid';
import MiniTerminalHUD from './MiniTerminalHUD';
import ThreatPanel from './ThreatPanel';
import ReplayControls from './ReplayControls';
import '../cyberpunk.css';

function NetworkDiagram({ job }) {
  // --- State ---
  const [events, setEvents] = useState([]);
  const [playbackIndex, setPlaybackIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);
  const [loadingEvents, setLoadingEvents] = useState(false);

  // --- Refs for Animation Loop ---
  const playbackTimer = useRef(null);

  // --- 1. Fetch Telemetry Events ---
  useEffect(() => {
    if (!job?.job_id) return;

    const fetchEvents = async () => {
      try {
        setLoadingEvents(true);
        const res = await axios.get(`http://localhost:5000/api/v1/runs/${job.job_id}/events`);
        if (res.data.events) {
          // Sort by timestamp
          const sorted = res.data.events.sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));
          setEvents(sorted);
          // If job is done, default to end; if running, default to latest but keep updating
          if (job.status === 'completed' || job.status === 'failed') {
            setPlaybackIndex(sorted.length - 1);
          } else {
            setPlaybackIndex(sorted.length - 1);
          }
        }
      } catch (err) {
        console.error("Failed to fetch events:", err);
      } finally {
        setLoadingEvents(false);
      }
    };

    fetchEvents();
    // Poll every 2s if running
    let interval = null;
    if (job.status === 'running') {
      interval = setInterval(fetchEvents, 2000);
    }
    return () => clearInterval(interval);
  }, [job?.job_id, job?.status]);


  // --- 2. Replay Logic ---
  useEffect(() => {
    if (isPlaying) {
      playbackTimer.current = setInterval(() => {
        setPlaybackIndex(prev => {
          if (prev >= events.length - 1) {
            setIsPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, 1000 / playbackSpeed); // Adjust speed
    } else {
      clearInterval(playbackTimer.current);
    }
    return () => clearInterval(playbackTimer.current);
  }, [isPlaying, events.length, playbackSpeed]);

  // --- 3. Determine Visual State based on Current Event ---
  const currentEvent = events[playbackIndex] || {};
  const historyEvents = events.slice(0, playbackIndex + 1);

  const visualState = useMemo(() => {
    if (!job) return 'idle';
    if (currentEvent.type === 'EXECUTION_FAILED') return 'blocked';
    if (currentEvent.type === 'EXECUTION_COMPLETED') return 'success';
    if (job.status === 'running') return 'analyzing';
    if (job.status === 'failed') return 'blocked';
    if (job.status === 'completed') return 'success';
    return 'idle';
  }, [job, currentEvent]);

  // Action Handler (Mock for now)
  const handleAction = async (action) => {
    console.log(`Action triggered: ${action}`);
    // In real implementation, call /api/v1/runs/:id/actions
    if (job?.job_id) {
      try {
        await axios.post(`http://localhost:5000/api/v1/runs/${job.job_id}/actions`, { action });
        alert(`COMMAND SENT: ${action.toUpperCase()}`);
      } catch (e) {
        alert("COMMAND FAILED");
      }
    }
  };

  return (
    <div className="relative group w-full h-[600px] bg-slate-950 rounded-lg overflow-hidden border border-slate-800 shadow-2xl">
      {/* 1. 3D Grid Background */}
      <NetworkGrid />

      {/* 2. Main Architecture SVG (Floating) */}
      <div className="absolute inset-x-0 top-0 h-[400px] z-10 p-4 transition-all duration-500">
        {/* Live Status Overlay */}
        <div className="absolute top-4 right-4 z-20 font-mono text-xs flex flex-col items-end gap-1">
          <div className="bg-black/60 border border-green-500/30 text-green-400 px-2 py-1 rounded backdrop-blur-sm">
            NET_STATUS: {visualState.toUpperCase()}
          </div>
          {job && (
            <div className="bg-black/60 border border-slate-700 text-slate-400 px-2 py-1 rounded backdrop-blur-sm">
              PID: {job.job_id?.substring(0, 8)}
            </div>
          )}
          {(visualState === 'blocked' || currentEvent.sensitive) && (
            <div className="bg-red-950/80 border border-red-500 text-red-500 px-2 py-1 rounded animate-pulse font-bold">
              THREAT DETECTED
            </div>
          )}
        </div>

        <svg viewBox="0 0 800 400" className="w-full h-full drop-shadow-[0_0_15px_rgba(6,182,212,0.3)]">
          <defs>
            <filter id="neon-glow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
              <feMerge>
                <feMergeNode in="coloredBlur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
              <polygon points="0 0, 10 3.5, 0 7" fill="#64748b" />
            </marker>
          </defs>

          {/* Connecting Lines */}
          <path d="M 100 200 L 250 200" stroke="#334155" strokeWidth="2" markerEnd="url(#arrowhead)" />
          <path d="M 350 200 L 500 200" stroke="#334155" strokeWidth="2" markerEnd="url(#arrowhead)" />
          <path d="M 600 200 L 700 200" stroke="#334155" strokeWidth="2" markerEnd="url(#arrowhead)" />

          {/* Packet Animations based on State */}
          {(visualState === 'analyzing' || isPlaying) && (
            <>
              <circle r="4" fill="#3b82f6" filter="url(#neon-glow)">
                <animateMotion dur="2s" repeatCount="indefinite" path="M 100 200 L 250 200" />
              </circle>
              <circle r="4" fill="#3b82f6" filter="url(#neon-glow)">
                <animateMotion dur="2s" begin="1s" repeatCount="indefinite" path="M 350 200 L 500 200" />
              </circle>
            </>
          )}
          {visualState === 'blocked' && (
            <circle r="6" fill="#ef4444" filter="url(#neon-glow)">
              <animateMotion dur="3s" repeatCount="indefinite" path="M 100 200 L 250 200" />
            </circle>
          )}


          {/* Nodes */}
          {/* User Node */}
          <g transform="translate(50, 170)">
            <rect width="100" height="60" rx="8" fill="#1e293b" stroke={visualState === 'idle' ? '#64748b' : '#3b82f6'} strokeWidth="2" filter="url(#neon-glow)" />
            <text x="50" y="35" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="bold">USER</text>
          </g>

          {/* Guard Node */}
          <g transform="translate(250, 170)">
            <rect width="100" height="60" rx="8"
              fill={visualState === 'blocked' ? '#450a0a' : '#1e293b'}
              stroke={visualState === 'blocked' ? '#ef4444' : '#22c55e'}
              strokeWidth="2" filter="url(#neon-glow)"
            />
            <text x="50" y="35" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="bold">AI GUARD</text>
            {visualState === 'blocked' && <text x="50" y="80" textAnchor="middle" fill="#ef4444" fontSize="10" className="animate-pulse">BLOCKED</text>}
          </g>

          {/* Executor Node */}
          <g transform="translate(500, 170)">
            <rect width="100" height="60" rx="8" fill="#1e293b" stroke="#eab308" strokeWidth="2" filter="url(#neon-glow)" />
            <text x="50" y="35" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="bold">EXECUTOR</text>
          </g>

          {/* Storage Node */}
          <g transform="translate(700, 150)">
            <path d="M0 10 C0 5 20 0 40 0 S80 5 80 10 L80 90 C80 95 60 100 40 100 S0 95 0 90 Z" fill="#1e293b" stroke="#a855f7" strokeWidth="2" filter="url(#neon-glow)" />
            <path d="M0 10 C0 15 20 20 40 20 S80 15 80 10" fill="none" stroke="#a855f7" strokeWidth="2" />
            <text x="40" y="60" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="bold">DB/LOGS</text>
          </g>
        </svg>
      </div>

      {/* 3. Bottom Dashboard (HUD & Controls) */}
      <div className="absolute inset-x-0 bottom-0 h-[220px] bg-slate-950/90 border-t border-slate-800 p-4 grid grid-cols-12 gap-4 backdrop-blur-md z-20">
        {/* Left: Threat Panel (Actions) - 3 cols */}
        <div className="col-span-3">
          <ThreatPanel onAction={handleAction} status={visualState} />
        </div>

        {/* Center: Replay Controls & Timeline - 5 cols */}
        <div className="col-span-5 flex flex-col justify-end">
          <div className="text-center mb-2">
            <h3 className="text-cyan-500 font-bold uppercase text-xs tracking-[0.2em] mb-1">Incident Replay</h3>
            <div className="w-16 h-0.5 bg-cyan-800 mx-auto"></div>
          </div>
          <ReplayControls
            totalEvents={events.length}
            currentIndex={playbackIndex}
            onSeek={setPlaybackIndex}
            isPlaying={isPlaying}
            onTogglePlay={() => setIsPlaying(!isPlaying)}
            playbackSpeed={playbackSpeed}
            onSpeedChange={setPlaybackSpeed}
          />
        </div>

        {/* Right: Live Terminal - 4 cols */}
        <div className="col-span-4">
          <MiniTerminalHUD logs={historyEvents} />
        </div>
      </div>
    </div>
  );
}

export default NetworkDiagram;
