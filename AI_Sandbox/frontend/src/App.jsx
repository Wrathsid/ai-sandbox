import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import CyberPromptJobsUI from './components/CyberPromptJobsUI';
import AttackDashboard from './components/AttackDashboard';
import BlueTeamDashboard from './components/BlueTeamDashboard';
import SecurityScanner from './components/SecurityScanner';
import CyberRange from './components/CyberRange';
import './index.css';
import './performance.css';

function App() {
  return (
    <Router>
      <div className="app">
        <nav className="main-nav">
          <Link to="/" className="nav-link home">🏠 Home</Link>
          <Link to="/scanner" className="nav-link scanner">🔍 Security Scanner</Link>
          <Link to="/cyber-range" className="nav-link cyber-range">🎮 Cyber Range</Link>
        </nav>

        <Routes>
          <Route path="/" element={<CyberPromptJobsUI />} />
          <Route path="/attack" element={<AttackDashboard />} />
          <Route path="/defense" element={<BlueTeamDashboard />} />
          <Route path="/scanner" element={<SecurityScanner />} />
          <Route path="/cyber-range" element={<CyberRange />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;

