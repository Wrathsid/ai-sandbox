import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import CyberPromptJobsUI from './components/CyberPromptJobsUI';
import AttackDashboard from './components/AttackDashboard';
import BlueTeamDashboard from './components/BlueTeamDashboard';
import SecurityScanner from './components/SecurityScanner';
import LiveAttackMap from './components/LiveAttackMap';
import InfrastructureDiagram from './components/InfrastructureDiagram';
import './index.css';
import './performance.css';

function App() {
  return (
    <Router>
      <div className="app">
        <nav className="main-nav">
          <Link to="/" className="nav-link home">🏠 Home</Link>
          <Link to="/scanner" className="nav-link scanner">🔍 Security Scanner</Link>
          <Link to="/attack-map" className="nav-link map-link">🌐 Live Attack Map</Link>
          <Link to="/infrastructure" className="nav-link infra-link">🏗️ Infrastructure</Link>
        </nav>

        <Routes>
          <Route path="/" element={<CyberPromptJobsUI />} />
          <Route path="/attack" element={<AttackDashboard />} />
          <Route path="/defense" element={<BlueTeamDashboard />} />
          <Route path="/scanner" element={<SecurityScanner />} />
          <Route path="/attack-map" element={<LiveAttackMap />} />
          <Route path="/infrastructure" element={<InfrastructureDiagram />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;

