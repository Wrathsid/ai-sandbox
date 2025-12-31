import React, { useState, useEffect } from 'react';
import './CyberRange.css';

const CyberRange = () => {
  const [score, setScore] = useState(0);
  const [level, setLevel] = useState(1);
  const [activeAttacks, setActiveAttacks] = useState([]);
  const [selectedTarget, setSelectedTarget] = useState(null);
  const [gameLog, setGameLog] = useState([]);
  const [powerUps, setPowerUps] = useState({ shield: 0, scanner: 0, bypass: 0 });

  const targets = [
    { id: 'web', name: 'Web Server', icon: '🌐', health: 100, difficulty: 1, points: 10 },
    { id: 'db', name: 'Database', icon: '🗄️', health: 150, difficulty: 2, points: 20 },
    { id: 'api', name: 'API Gateway', icon: '⚡', health: 120, difficulty: 2, points: 15 },
    { id: 's3', name: 'S3 Bucket', icon: '🪣', health: 80, difficulty: 1, points: 12 },
    { id: 'ec2', name: 'EC2 Instance', icon: '💻', health: 200, difficulty: 3, points: 30 },
  ];

  const attacks = [
    { id: 'sqli', name: 'SQL Injection', icon: '💉', damage: 15, cooldown: 3000, color: '#e74c3c' },
    { id: 'xss', name: 'XSS Attack', icon: '🔥', damage: 10, cooldown: 2000, color: '#f39c12' },
    { id: 'csrf', name: 'CSRF', icon: '🎣', damage: 12, cooldown: 2500, color: '#9b59b6' },
    { id: 'brute', name: 'Brute Force', icon: '🔨', damage: 8, cooldown: 1500, color: '#3498db' },
    { id: 'ddos', name: 'DDoS', icon: '💥', damage: 20, cooldown: 5000, color: '#e67e22' },
  ];

  const addLog = (message, type = 'info') => {
    const timestamp = new Date().toLocaleTimeString();
    setGameLog(prev => [{ message, type, timestamp }, ...prev].slice(0, 10));
  };

  const launchAttack = (attack) => {
    if (!selectedTarget) {
      addLog('⚠️ Select a target first!', 'warning');
      return;
    }

    if (activeAttacks.includes(attack.id)) {
      addLog('⏳ Attack on cooldown!', 'warning');
      return;
    }

    // Simulate attack
    setActiveAttacks(prev => [...prev, attack.id]);
    const damage = attack.damage + (level * 2);
    const targetHealth = targets.find(t => t.id === selectedTarget).health;
    
    addLog(`🎯 Launching ${attack.name} against ${targets.find(t => t.id === selectedTarget).name}!`, 'attack');
    
    setTimeout(() => {
      const success = Math.random() > 0.3; // 70% success rate
      if (success) {
        const points = targets.find(t => t.id === selectedTarget).points;
        setScore(prev => prev + points);
        addLog(`✅ ${attack.name} successful! +${points} points`, 'success');
        
        // Level up every 100 points
        if ((score + points) % 100 < points) {
          setLevel(prev => prev + 1);
          addLog(`🎊 LEVEL UP! Now level ${level + 1}`, 'levelup');
        }
      } else {
        addLog(`❌ ${attack.name} blocked by firewall!`, 'error');
      }
    }, 1000);

    setTimeout(() => {
      setActiveAttacks(prev => prev.filter(a => a !== attack.id));
    }, attack.cooldown);
  };

  const usePowerUp = (type) => {
    if (powerUps[type] <= 0) {
      addLog('⚠️ No power-ups available!', 'warning');
      return;
    }

    setPowerUps(prev => ({ ...prev, [type]: prev[type] - 1 }));
    
    if (type === 'shield') {
      addLog('🛡️ Shield activated! Defense +50%', 'powerup');
    } else if (type === 'scanner') {
      addLog('🔍 Vulnerability scanner activated!', 'powerup');
      setScore(prev => prev + 25);
    } else if (type === 'bypass') {
      addLog('🔓 WAF bypass activated! Next attack guaranteed!', 'powerup');
    }
  };

  useEffect(() => {
    // Give random power-ups every 30 seconds
    const interval = setInterval(() => {
      const types = ['shield', 'scanner', 'bypass'];
      const randomType = types[Math.floor(Math.random() * types.length)];
      setPowerUps(prev => ({ ...prev, [randomType]: prev[randomType] + 1 }));
      addLog(`🎁 Received ${randomType} power-up!`, 'powerup');
    }, 30000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="cyber-range">
      {/* Header Stats */}
      <div className="cr-header">
        <div className="cr-stats">
          <div className="cr-stat">
            <span className="cr-stat-label">SCORE</span>
            <span className="cr-stat-value">{score}</span>
          </div>
          <div className="cr-stat">
            <span className="cr-stat-label">LEVEL</span>
            <span className="cr-stat-value">{level}</span>
          </div>
          <div className="cr-stat">
            <span className="cr-stat-label">RANK</span>
            <span className="cr-stat-value">
              {level >= 10 ? '👑 Elite' : level >= 5 ? '⭐ Pro' : '🎯 Novice'}
            </span>
          </div>
        </div>
        <div className="cr-title">
          <h1>🎮 CYBER RANGE</h1>
          <p>Train your hacking skills in a safe environment</p>
        </div>
      </div>

      {/* Main Game Area */}
      <div className="cr-game-area">
        {/* Targets Section */}
        <div className="cr-targets">
          <h2>🎯 Select Target</h2>
          <div className="cr-targets-grid">
            {targets.map(target => (
              <div
                key={target.id}
                className={`cr-target ${selectedTarget === target.id ? 'selected' : ''} difficulty-${target.difficulty}`}
                onClick={() => {
                  setSelectedTarget(target.id);
                  addLog(`🎯 Target locked: ${target.name}`, 'info');
                }}
              >
                <div className="cr-target-icon">{target.icon}</div>
                <div className="cr-target-name">{target.name}</div>
                <div className="cr-target-health">
                  <div className="cr-health-bar">
                    <div className="cr-health-fill" style={{ width: `${target.health}%` }}></div>
                  </div>
                </div>
                <div className="cr-target-points">+{target.points} pts</div>
              </div>
            ))}
          </div>
        </div>

        {/* Attacks Section */}
        <div className="cr-attacks">
          <h2>⚔️ Launch Attack</h2>
          <div className="cr-attacks-grid">
            {attacks.map(attack => (
              <button
                key={attack.id}
                className={`cr-attack-btn ${activeAttacks.includes(attack.id) ? 'cooldown' : ''}`}
                style={{ borderColor: attack.color }}
                onClick={() => launchAttack(attack)}
                disabled={activeAttacks.includes(attack.id)}
              >
                <span className="cr-attack-icon">{attack.icon}</span>
                <span className="cr-attack-name">{attack.name}</span>
                <span className="cr-attack-damage">DMG: {attack.damage + (level * 2)}</span>
                {activeAttacks.includes(attack.id) && (
                  <div className="cr-cooldown-overlay">
                    <span>⏳</span>
                  </div>
                )}
              </button>
            ))}
          </div>

          {/* Power-ups */}
          <div className="cr-powerups">
            <h3>💎 Power-ups</h3>
            <div className="cr-powerups-grid">
              <button className="cr-powerup" onClick={() => usePowerUp('shield')}>
                🛡️ Shield ({powerUps.shield})
              </button>
              <button className="cr-powerup" onClick={() => usePowerUp('scanner')}>
                🔍 Scanner ({powerUps.scanner})
              </button>
              <button className="cr-powerup" onClick={() => usePowerUp('bypass')}>
                🔓 Bypass ({powerUps.bypass})
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Game Log */}
      <div className="cr-log">
        <h2>📜 Activity Log</h2>
        <div className="cr-log-content">
          {gameLog.map((log, index) => (
            <div key={index} className={`cr-log-entry ${log.type}`}>
              <span className="cr-log-time">[{log.timestamp}]</span>
              <span className="cr-log-message">{log.message}</span>
            </div>
          ))}
          {gameLog.length === 0 && (
            <div className="cr-log-empty">Select a target and launch attacks!</div>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div className="cr-instructions">
        <h3>📖 How to Play</h3>
        <ul>
          <li>🎯 Click on a target to select it</li>
          <li>⚔️ Launch different attack types against your target</li>
          <li>💎 Collect power-ups that appear every 30 seconds</li>
          <li>🎊 Level up every 100 points for stronger attacks</li>
          <li>⚠️ This is a SIMULATION - no real systems are attacked</li>
        </ul>
      </div>
    </div>
  );
};

export default CyberRange;
