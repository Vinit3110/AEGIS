import { useState, useEffect } from 'react';
import { Layers, Activity, Target, BrainCircuit, SearchCheck, GitCommit, ShieldAlert, ZapIcon } from 'lucide-react';
import { API_BASE } from '../config';

const SystemPage = () => {
  const [health, setHealth] = useState<any>(null);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then(res => res.json())
      .then(data => setHealth(data))
      .catch(console.error);
  }, []);

  return (
    <div className="min-h-screen p-8 space-y-12 animate-fade-in pb-32">
      {/* SECTION 1: HEADER */}
      <header className="border-b border-subtle pb-6 pt-8 text-center max-w-3xl mx-auto">
        <div className="flex items-center justify-center space-x-3 mb-3">
          <BrainCircuit className="w-8 h-8 text-emerald drop-shadow-[0_0_8px_var(--col-emerald)]" />
          <h1 className="text-3xl font-light tracking-wide text-primary">System Overview</h1>
        </div>
        <p className="text-sm text-secondary tracking-wide">Transparency architecture and internal workflow logic</p>
      </header>

      {/* SECTION 2: OVERVIEW */}
      <section className="bg-elevated border border-default p-8 rounded-xl shadow-lg relative overflow-hidden text-center max-w-4xl mx-auto">
        <div className="absolute inset-0 bg-gradientCard pointer-events-none" />
        <h2 className="text-xs font-semibold tracking-widest text-violetLight uppercase mb-4 relative z-10">AICS Engine core</h2>
        <p className="text-[1.05rem] leading-[1.8] text-primary relative z-10 font-light filter drop-shadow-sm">
          Autonomous multi-agent system that ingests global OSINT data, detects early geopolitical signals, simulates structural outcomes, and generates actionable intelligence briefs in real-time.
        </p>
      </section>

      {/* SECTION: LIVE HEALTH */}
      {health && (
      <section className="max-w-4xl mx-auto mb-8 grid grid-cols-1 md:grid-cols-3 gap-6">
         <div className="bg-surface border border-emerald/30 p-5 rounded-lg flex flex-col gap-1 items-center shadow-lg">
            <span className="text-secondary text-[10px] uppercase tracking-widest font-bold">API Engine</span>
            <span className="text-emerald font-mono uppercase tracking-widest">{health.status}</span>
         </div>
         <div className="bg-surface border border-violet/30 p-5 rounded-lg flex flex-col gap-1 items-center shadow-lg">
            <span className="text-secondary text-[10px] uppercase tracking-widest font-bold">Active Listeners</span>
            <span className="text-violetLight font-mono text-xl">{health.sse_subscribers}</span>
         </div>
         <div className="bg-surface border border-subtle p-5 rounded-lg flex flex-col gap-1 items-center shadow-lg">
            <span className="text-secondary text-[10px] uppercase tracking-widest font-bold">Graph Entities</span>
            <span className="text-primary font-mono text-xl">{health.actor_graph?.nodes || 0}</span>
         </div>
      </section>
      )}

      {/* SECTION 4: PIPELINE FLOW */}
      <section className="max-w-4xl mx-auto">
        <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-6 flex items-center gap-2 justify-center">
          <Layers className="w-4 h-4" /> Processing Architecture
        </h2>
        
        <div className="flex flex-col md:flex-row items-center justify-between bg-surface border border-subtle p-6 rounded-lg gap-4 text-center md:text-left shadow-sm">
           {['Ingestion', 'Signal Processing', 'AI Analysis', 'Simulation', 'Output'].map((step, i, arr) => (
             <div key={i} className="flex flex-col md:flex-row items-center gap-4 w-full">
               <div className="bg-elevated border border-default p-3 rounded-lg text-primary text-sm font-medium w-full md:w-auto shadow-sm tracking-wide">
                 {step}
               </div>
               {i !== arr.length - 1 && (
                 <div className="text-violetLight/50 hidden md:block">→</div>
               )}
               {i !== arr.length - 1 && (
                 <div className="text-violetLight/50 md:hidden">↓</div>
               )}
             </div>
           ))}
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-5xl mx-auto">
        <div className="space-y-8">
          {/* SECTION 3: DATA SOURCES */}
          <section className="bg-surface border border-default p-7 rounded-lg shadow-lg">
            <h2 className="text-sm font-semibold tracking-widest text-emerald uppercase mb-6 flex items-center gap-2">
              <Activity className="w-4 h-4" /> Validated OSINT Vectors
            </h2>
            <div className="space-y-4">
              <div className="p-4 bg-elevated border border-subtle rounded-md group hover:border-emerald/30 transition-colors">
                <span className="text-[10px] uppercase font-bold text-emerald bg-emerald/10 px-2 py-0.5 rounded inline-block mb-2">RSS Feeds</span>
                <p className="text-sm text-primary font-medium mb-1">Syndicated Reporting</p>
                <p className="text-xs text-secondary font-light">Global news engines including Reuters, BBC, and local syndicates.</p>
              </div>
              <div className="p-4 bg-elevated border border-subtle rounded-md group hover:border-emerald/30 transition-colors">
                <span className="text-[10px] uppercase font-bold text-emerald bg-emerald/10 px-2 py-0.5 rounded inline-block mb-2">Reddit</span>
                <p className="text-sm text-primary font-medium mb-1">Social Geopolitics</p>
                <p className="text-xs text-secondary font-light">Aggregated human intelligence across r/worldnews and local boards.</p>
              </div>
              <div className="p-4 bg-elevated border border-subtle rounded-md group hover:border-emerald/30 transition-colors">
                <span className="text-[10px] uppercase font-bold text-emerald bg-emerald/10 px-2 py-0.5 rounded inline-block mb-2">GDELT</span>
                <p className="text-sm text-primary font-medium mb-1">Event Databases</p>
                <p className="text-xs text-secondary font-light">Real-time global event database mapping events directly to geospatial grids.</p>
              </div>
            </div>
          </section>

          {/* SECTION 7: SYSTEM FEATURES */}
          <section className="bg-surface border border-default p-7 rounded-lg shadow-lg">
             <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-6 flex items-center gap-2">
              <ZapIcon className="w-4 h-4" /> Core Feature Logic
            </h2>
            <ul className="space-y-4">
               {[
                 'Real-Time Signal Ingestion',
                 'Early Threat Correlation',
                 'Multi-Variable Scenario Simulation',
                 'Civilian Logistics & Impact Modeling',
                 'Global Geospatial Heatmap'
               ].map((feature, i) => (
                 <li key={i} className="flex items-center gap-3 border-b border-subtle pb-3 last:border-0 last:pb-0">
                    <Target className="w-4 h-4 text-secondary shrink-0" />
                    <span className="text-sm text-primary font-light">{feature}</span>
                 </li>
               ))}
            </ul>
          </section>
        </div>

        <div className="space-y-8">
          {/* SECTION 5: AI + ANALYSIS */}
          <section className="bg-surface border border-default p-7 rounded-lg shadow-lg">
            <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-6 flex items-center gap-2">
              <BrainCircuit className="w-4 h-4" /> Cognitive Architecture
            </h2>
            <ul className="space-y-5">
              <li>
                 <p className="text-sm font-medium text-primary mb-1">Gemini AI Reasoning Core</p>
                 <p className="text-[0.85rem] text-secondary font-light leading-relaxed">Agentic logic is backed by state-of-the-art LLMs configured to deduce complex situational variables autonomously.</p>
              </li>
              <li>
                 <p className="text-sm font-medium text-primary mb-1">Batched Vector Correlator</p>
                 <p className="text-[0.85rem] text-secondary font-light leading-relaxed">Avoids hallucination and alert fatigue by grouping redundant global signals into centralized event timelines before processing.</p>
              </li>
              <li>
                 <p className="text-sm font-medium text-primary mb-1">Single-Call State Logic</p>
                 <p className="text-[0.85rem] text-secondary font-light leading-relaxed">Utilizes structured outputs to dictate multi-stage workflow transitions dynamically within a single execution cycle.</p>
              </li>
            </ul>
          </section>

          {/* SECTION 6: EXPLAINABILITY */}
          <section className="bg-elevated border border-gold/30 p-7 rounded-lg shadow-lg relative overflow-hidden">
             <div className="absolute top-0 right-0 p-6 opacity-5 pointer-events-none">
              <SearchCheck className="w-24 h-24 text-gold" />
            </div>
            <h2 className="text-sm font-semibold tracking-widest text-gold uppercase mb-6 flex items-center gap-2 relative z-10">
              <SearchCheck className="w-4 h-4" /> Explainability Matrix
            </h2>
            <p className="text-sm text-primary font-medium mb-4 relative z-10">Every systemic recommendation is fully traceable backwards to its origin.</p>
            
            <div className="bg-surface border border-gold/20 p-4 rounded text-[0.85rem] relative z-10 text-secondary space-y-3">
              <div className="flex gap-2 items-center">
                <span className="text-gold tracking-widest font-semibold uppercase text-[10px]">1. Signal</span> 
                <span className="font-light">Anomaly detected in DB</span>
              </div>
              <div className="flex gap-2 items-center pl-2 border-l-2 border-gold/30">
                <span className="text-gold tracking-widest font-semibold uppercase text-[10px]">2. Insight</span> 
                <span className="font-light">AI maps anomaly to known pattern</span>
              </div>
              <div className="flex gap-2 items-center pl-4 border-l-4 border-gold/50">
                <span className="text-gold tracking-widest font-semibold uppercase text-[10px]">3. Action</span> 
                <span className="text-primary font-medium block">Issue security escalation protocol</span>
              </div>
            </div>
          </section>

          {/* SECTION 8: LIMITATIONS */}
          <section className="bg-surface border border-subtle p-7 rounded-lg opacity-80 hover:opacity-100 transition-opacity">
            <h2 className="text-xs font-semibold tracking-widest text-secondary uppercase mb-4 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4" /> Technical Limitations
            </h2>
            <div className="space-y-3">
               <div className="flex items-start gap-3">
                 <GitCommit className="w-3 h-3 text-secondary mt-1 shrink-0" />
                 <div>
                   <p className="text-[0.85rem] text-primary">API Rate Throttling</p>
                   <p className="text-[10px] text-secondary">High frequency signals may be dropped if OSINT streams exceed configured proxy limits.</p>
                 </div>
               </div>
               <div className="flex items-start gap-3">
                 <GitCommit className="w-3 h-3 text-secondary mt-1 shrink-0" />
                 <div>
                   <p className="text-[0.85rem] text-primary">Data Freshness Windows</p>
                   <p className="text-[10px] text-secondary">Cashing thresholds may impose a 60-second latency constraint on Heatmap and Alert streams.</p>
                 </div>
               </div>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};

export default SystemPage;
