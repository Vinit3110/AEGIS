import { NavLink } from 'react-router-dom';
import { Shield, Radio, Map, Target, BrainCircuit } from 'lucide-react';

const TopNav = () => {
  return (
    <nav className="sticky top-0 z-[100] bg-base/80 backdrop-blur-md border-b border-subtle">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        
        <div className="flex items-center gap-2">
          <Shield className="w-6 h-6 text-emerald" />
          <span className="text-primary font-medium tracking-widest text-lg">AEGIS</span>
        </div>

        <div className="flex items-center gap-6">
          <NavLink 
            to="/" 
            className={({ isActive }) => `text-sm font-medium transition-colors flex items-center gap-2 ${isActive ? 'text-primary' : 'text-secondary hover:text-primary'}`}
          >
            Overview
          </NavLink>
          <NavLink 
            to="/signals" 
            className={({ isActive }) => `text-sm font-medium transition-colors flex items-center gap-2 ${isActive ? 'text-violetLight' : 'text-secondary hover:text-violetLight'}`}
          >
            <Radio className="w-4 h-4" /> Signals
          </NavLink>
          <NavLink 
            to="/heatmap" 
            className={({ isActive }) => `text-sm font-medium transition-colors flex items-center gap-2 ${isActive ? 'text-emerald' : 'text-secondary hover:text-emerald'}`}
          >
            <Map className="w-4 h-4" /> Heatmap
          </NavLink>
          <NavLink 
            to="/focus" 
            className={({ isActive }) => `text-sm font-medium transition-colors flex items-center gap-2 ${isActive ? 'text-gold' : 'text-secondary hover:text-gold'}`}
          >
            <Target className="w-4 h-4" /> Focus
          </NavLink>
        </div>

        <div className="flex items-center">
          <NavLink 
            to="/system" 
            className="px-3 py-1.5 text-xs font-semibold tracking-widest uppercase border border-subtle text-secondary rounded hover:text-primary hover:bg-elevated transition-colors flex items-center gap-2"
          >
            <BrainCircuit className="w-4 h-4" /> System
          </NavLink>
        </div>
        
      </div>
    </nav>
  );
};

export default TopNav;
