import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Layers, ArrowLeft, HeartPulse, Map, GitBranch, ChevronRight, Shield, RefreshCw, Send, Target } from 'lucide-react';
import { API_BASE } from '../config';

const SimulationPage = () => {
  const { session_id } = useParams();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [hasSimulated, setHasSimulated] = useState(false);
  const [data, setData] = useState<any>(null);

  const [formData, setFormData] = useState({
    summary: '',
    location: '',
    actors: ''
  });

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          summary: formData.summary,
          location: formData.location,
          actors: formData.actors.split(',').map(a => a.trim()).filter(a => a),
          session_id: session_id
        })
      });
      const backendData = await res.json();

      // Ensure we extract predictions from the brief payload deeply if wrapped
      const predictions = backendData.brief?.brief?.predictions || backendData.brief?.predictions || [];
      
      const scenarios = predictions.length > 0
        ? predictions.map((p: any, i: number) => ({
            type: i === 0 ? "Primary Scenario" : i === 1 ? "Alternative" : "Tail Risk",
            title: p.timeframe || "Unknown Timeframe",
            desc: p.description || "No description provided.",
            risk: p.probability || "Moderate",
            factors: ["AI Generative Model", "Causal Engine"],
            colorClass: i === 0 ? "emerald" : i === 1 ? "violet" : "critical"
          }))
        : [
            { type: "Simulated Case", title: "Scenario 1", desc: "Awaiting simulation output", risk: "Low", factors: [], colorClass: "emerald" },
            { type: "Simulated Case", title: "Scenario 2", desc: "Awaiting simulation output", risk: "Moderate", factors: [], colorClass: "violet" },
            { type: "Simulated Case", title: "Scenario 3", desc: "Awaiting simulation output", risk: "Critical", factors: [], colorClass: "critical" }
          ];

      const recommendations = backendData.brief?.brief?.actions || backendData.brief?.actions;
      const recsObj = recommendations && recommendations.length > 0
        ? [{ scenario: "Strategic Response", actions: recommendations }]
        : [{ scenario: "General Response", actions: ["Monitor situation closely."] }];

      setData({
        overview: backendData.brief?.brief?.summary || backendData.brief?.summary || "Simulation generated strategic parameters based on input.",
        scenarios: scenarios,
        suggestions: backendData.suggestions || [],
        comparison: [
          { metric: "Expected Escalation", best: "Minimal", likely: "Sustained", worst: "Severe" },
          { metric: "Regional Impact", best: "Localized", likely: "Multi-national", worst: "Continental" },
          { metric: "Stability Index", best: "Recovering", likely: "Fragile", worst: "Deteriorating" }
        ],
        recommendations: recsObj
      });
      setHasSimulated(true);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getScenarioStyling = (typeClass: string) => {
    switch (typeClass) {
      case 'emerald': return { border: 'border-emerald/30', bg: 'bg-emerald/5', text: 'text-emerald', badge: 'bg-emerald/10 border-emerald/20' };
      case 'violet': return { border: 'border-violet/30', bg: 'bg-violet/5', text: 'text-violetLight', badge: 'bg-violet/10 border-violet/20' };
      case 'critical': return { border: 'border-critical/30', bg: 'bg-criticalDim', text: 'text-critical', badge: 'bg-critical/20 border-critical/20' };
      default: return { border: 'border-subtle', bg: 'bg-surface', text: 'text-secondary', badge: 'bg-elevated' };
    }
  };

  if (!hasSimulated && !loading) {
    return (
      <div className="min-h-screen p-8 flex flex-col items-center justify-center animate-fade-in">
        <div className="w-full max-w-2xl bg-elevated border border-default p-8 rounded-xl shadow-xl">
          <div className="flex items-center space-x-3 mb-6 border-b border-subtle pb-4">
            <GitBranch className="w-6 h-6 text-violetLight" />
            <h1 className="text-2xl font-light tracking-wide text-primary">What-If Simulation Engine</h1>
          </div>
          <p className="text-secondary text-sm mb-8 leading-relaxed">
            Configure hypothetical scenario parameters. The agentic pipeline will synthesize the context, generate probabilistic timelines, and output validated strategic countermeasures.
          </p>

          <form onSubmit={handleSimulate} className="space-y-6">
             <div>
              <label className="block text-[10px] font-bold tracking-widest uppercase text-violetLight mb-2">Scenario Context</label>
              <textarea 
                required
                rows={4}
                value={formData.summary}
                onChange={e => setFormData({...formData, summary: e.target.value})}
                className="w-full bg-surface border border-subtle p-3 rounded-md text-primary text-sm focus:border-violet outline-none transition-colors"
                placeholder="e.g. A sudden offensive operation cuts off major logistics routes in the eastern province..."
              />
            </div>
            
            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-[10px] font-bold tracking-widest uppercase text-secondary mb-2">Location Target</label>
                <input 
                  type="text"
                  required
                  value={formData.location}
                  onChange={e => setFormData({...formData, location: e.target.value})}
                  className="w-full bg-surface border border-subtle p-3 rounded-md text-primary text-sm focus:border-violet outline-none transition-colors"
                  placeholder="e.g. Kyiv region"
                />
              </div>
              <div>
                <label className="block text-[10px] font-bold tracking-widest uppercase text-secondary mb-2">Involved Actors (comma separated)</label>
                <input 
                  type="text"
                  value={formData.actors}
                  onChange={e => setFormData({...formData, actors: e.target.value})}
                  className="w-full bg-surface border border-subtle p-3 rounded-md text-primary text-sm focus:border-violet outline-none transition-colors"
                  placeholder="e.g. NATO, Russian Armed Forces"
                />
              </div>
            </div>

            <button 
              type="submit"
              className="w-full flex items-center justify-center gap-3 bg-violet/20 hover:bg-violet/30 border border-violet/40 text-violetLight px-6 py-3 rounded-md font-medium tracking-wide transition-all shadow-lg"
            >
              <Send className="w-4 h-4" /> Run Predictive AI Simulation
            </button>
          </form>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center animate-fade-in">
        <div className="flex flex-col items-center space-y-4">
          <RefreshCw className="w-6 h-6 text-violet animate-spin" />
          <p className="text-secondary tracking-widest uppercase text-sm">Modeling Strategic Scenarios...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 space-y-10 animate-fade-in pb-32">
      {/* SECTION 1: HEADER */}
      <header className="border-b border-subtle pb-5 pt-8 flex justify-between items-end">
        <div>
           <div className="flex items-center space-x-3 mb-2">
             <GitBranch className="w-7 h-7 text-violetLight drop-shadow-sm" />
             <h1 className="text-3xl font-light tracking-wide text-primary">Simulation Results</h1>
           </div>
           <p className="text-sm text-secondary tracking-wide">Projected strategic outcomes based on inputted hypothetical scenario</p>
        </div>
        <button 
          onClick={() => setHasSimulated(false)}
          className="text-xs px-4 py-2 border border-subtle rounded hover:bg-elevated text-secondary uppercase tracking-wider"
        >
          New Simulation
        </button>
      </header>

      {/* SECTION 2: SCENARIO OVERVIEW */}
      <section className="bg-elevated border border-default p-8 rounded-lg shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-gradientCard pointer-events-none" />
        <h2 className="text-xs font-semibold tracking-widest text-violetLight uppercase mb-4 relative z-10 flex items-center gap-2">
          <Layers className="w-4 h-4" /> Final Assessment overview
        </h2>
        <p className="text-[1.05rem] leading-[1.8] text-primary relative z-10 font-light filter drop-shadow-sm max-w-4xl">
          {data.overview}
        </p>
      </section>

      {/* SECTION 3: CORE SCENARIOS */}
      <section className="space-y-6">
        <h2 className="text-sm font-semibold tracking-widest text-primary uppercase border-l-2 border-violetLight pl-3">Predicted Timelines</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {data.scenarios.map((scenario: any, i: number) => {
            const styles = getScenarioStyling(scenario.colorClass);
            return (
              <div key={i} className={`p-6 bg-surface border ${styles.border} rounded-lg shadow-lg relative flex flex-col group transition-all hover:bg-elevated`}>
                <div className={`absolute top-0 right-0 p-3 opacity-10 pointer-events-none ${styles.text}`}>
                  <GitBranch className="w-16 h-16" />
                </div>
                
                <div className="flex justify-between items-start mb-4">
                  <span className={`text-[10px] uppercase font-bold tracking-widest ${styles.text}`}>{scenario.type}</span>
                  <span className={`text-[10px] uppercase font-semibold px-2 py-0.5 rounded border ${styles.badge} ${styles.text}`}>
                    Probability: {scenario.risk}
                  </span>
                </div>
                
                <h3 className="text-lg font-medium text-primary mb-2 tracking-wide">{scenario.title}</h3>
                <p className="text-[0.9rem] text-secondary font-light mb-6 flex-grow leading-relaxed">{scenario.desc}</p>
                
                <div className="border-t border-subtle/50 pt-4 mt-auto">
                  <p className="text-[10px] text-secondary uppercase tracking-widest mb-2 font-semibold">Key Driving Factors</p>
                  <ul className="space-y-2">
                    {scenario.factors.map((factor: string, idx: number) => (
                      <li key={idx} className="flex items-start gap-2 text-[0.85rem] text-primary/80">
                        <ChevronRight className="w-4 h-4 text-secondary/50 shrink-0" />
                        <span>{factor}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* SECTION 5: POST-SIMULATION SUGGESTIONS */}
      {data.suggestions && data.suggestions.length > 0 && (
         <section className="bg-surface border border-gold/20 p-7 rounded-lg shadow-lg">
           <h2 className="text-sm font-semibold tracking-widest text-gold uppercase mb-5 flex items-center gap-2">
             <Target className="w-4 h-4" /> AI Interaction Suggestions
           </h2>
           <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
             {data.suggestions.map((sug: any, i: number) => (
               <div key={i} className="p-4 bg-elevated border border-gold/10 rounded cursor-pointer hover:border-gold/40 transition-colors">
                  <div className="flex justify-between mb-2">
                     <span className="text-[10px] uppercase tracking-wider text-gold font-bold">{sug.type}</span>
                  </div>
                  <p className="text-[0.9rem] text-primary">{sug.prompt}</p>
                  <p className="text-xs text-secondary mt-2 opacity-70 border-t border-subtle pt-2">{sug.reason}</p>
               </div>
             ))}
           </div>
         </section>
      )}

      {/* SECTION 6: STRATEGIC RECOMMENDATIONS */}
      <section className="mt-10">
        <h2 className="text-sm font-semibold tracking-widest text-gold uppercase border-l-2 border-gold pl-3 mb-6 flex items-center gap-2">
          <Shield className="w-4 h-4" /> Recommended Dispositions
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {data.recommendations.map((rec: any, i: number) => (
            <div key={i} className="p-5 bg-surface border border-gold/20 rounded-lg group hover:border-gold/40 transition-colors">
              <h3 className="text-[0.9rem] font-medium text-primary mb-4 pb-2 border-b border-subtle">If: {rec.scenario}</h3>
              <ul className="space-y-4">
                {rec.actions.map((action: string, idx: number) => (
                  <li key={idx} className="flex items-start space-x-3">
                    <div className="mt-1.5 w-1.5 h-1.5 rounded-full bg-gold shrink-0 opacity-70 group-hover:opacity-100 transition-opacity" />
                    <span className="text-[0.9rem] text-primary font-light leading-relaxed">{action}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* SECTION 7: NAVIGATION */}
      <section className="fixed bottom-0 left-0 right-0 bg-base/80 backdrop-blur-xl border-t border-subtle p-5 z-50 animate-fade-in shadow-[0_-10px_30px_rgba(0,0,0,0.5)]">
        <div className="max-w-6xl mx-auto flex flex-wrap gap-4 justify-between items-center">
          <button 
            onClick={() => navigate(`/analysis/${session_id}`)}
            className="px-4 py-2 text-sm font-medium border border-subtle text-secondary rounded hover:bg-elevated hover:text-primary transition-all flex items-center gap-2"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Analysis
          </button>
        </div>
      </section>
    </div>
  );
};

export default SimulationPage;
