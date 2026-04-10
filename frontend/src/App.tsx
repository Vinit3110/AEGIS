import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import HomePage from './pages/HomePage';
import AnalysisPage from './pages/AnalysisPage';
import ImpactPage from './pages/ImpactPage';
import SimulationPage from './pages/SimulationPage';
import SignalsPage from './pages/SignalsPage';
import HeatmapPage from './pages/HeatmapPage';
import FocusPage from './pages/FocusPage';
import SystemPage from './pages/SystemPage';
import SessionsPage from './pages/SessionsPage';

function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        <Sidebar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/signals" element={<SignalsPage />} />
            <Route path="/heatmap" element={<HeatmapPage />} />
            <Route path="/focus" element={<FocusPage />} />
            <Route path="/sessions" element={<SessionsPage />} />
            <Route path="/system" element={<SystemPage />} />
            <Route path="/analysis/:session_id" element={<AnalysisPage />} />
            <Route path="/impact/:session_id" element={<ImpactPage />} />
            <Route path="/simulation/:session_id" element={<SimulationPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
