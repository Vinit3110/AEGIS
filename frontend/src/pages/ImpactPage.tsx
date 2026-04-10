import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Users, Globe2, AlertTriangle, HeartPulse, ArrowLeft, Layers, Map } from 'lucide-react';
import { API_BASE } from '../config';

const ImpactPage = () => {
  const { session_id } = useParams();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    fetch(`${API_BASE}/result/${session_id}`)
      .then(res => res.json())
      .then(backendData => {
        const regions = backendData.signals && backendData.signals.length > 0
          ? backendData.signals.map((s: any) => ({
              name: typeof s === 'string' ? "Target Region" : s.location_name || "Global Scale",
              risk: typeof s === 'string' ? "high" : s.urgency_score > 0.8 ? "critical" : s.urgency_score > 0.5 ? "high" : "moderate",
              description: typeof s === 'string' ? s : s.text || "Active monitoring"
            }))
          : [
              { name: "Global Logistics Corridor", risk: "moderate", description: "Awaiting cross-verification." },
              { name: "Secondary Grid", risk: "high", description: "Susceptible to localized cascading failure." }
            ];

        const risks = backendData.predictions && backendData.predictions.length > 0
          ? backendData.predictions.map((p: any, i: number) => ({
              title: typeof p === 'string' ? `Risk Vector ${i+1}` : p.risk || "Systemic Risk",
              detail: typeof p === 'string' ? p : p.text || "Unforeseen secondary consequence."
            }))
          : [
              { title: "Infrastructure Disruption", detail: "Targeted failure cascading to adjacent energy systems." },
              { title: "Supply Chain Latency", detail: "Medicinal and essential goods delaying access." }
            ];

        const concerns = backendData.insights && backendData.insights.length > 0
          ? backendData.insights
          : ["Access to clean water if pumping stations lose primary and backup power.", "Healthcare disruption due to delayed triage routing.", "Civilian panic sparked by communication blackouts."];

        setData({
          summary: backendData.summary || "Generating civilian impact profiles based on current multi-domain signals.",
          regions: regions,
          risks: risks,
          population: {
            affected: "Estimated 10M+",
            severity: "Tier 1 (Critical Assessment Required)"
          },
          concerns: concerns
        });
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [session_id]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center animate-fade-in">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-6 h-6 rounded-full bg-violet animate-pulse shadow-[0_0_12px_var(--col-violet)]" />
          <p className="text-secondary tracking-widest uppercase text-sm">Aggregating Human Impact Data...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 space-y-10 animate-fade-in pb-32">
      {/* SECTION 1: HEADER */}
      <header className="border-b border-subtle pb-5 pt-8">
        <div className="flex items-center space-x-3 mb-2">
          <HeartPulse className="w-7 h-7 text-emerald drop-shadow-sm" />
          <h1 className="text-3xl font-light tracking-wide text-primary">Civilian Impact Assessment</h1>
        </div>
        <p className="text-sm text-secondary tracking-wide">Projected human consequences based on current geopolitical signals</p>
      </header>

      {/* SECTION 2: IMPACT OVERVIEW */}
      <section className="bg-elevated border border-default p-8 rounded-lg shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-gradientCard pointer-events-none" />
        <h2 className="text-xs font-semibold tracking-widest text-violetLight uppercase mb-4 relative z-10">Situation Overview</h2>
        <p className="text-lg leading-[1.8] text-primary relative z-10 font-light filter drop-shadow-sm">
          {data.summary}
        </p>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="space-y-8">
          {/* SECTION 3: AFFECTED REGIONS */}
          <section className="bg-surface border border-default p-7 rounded-lg shadow-lg">
            <h2 className="text-xs font-semibold tracking-widest text-violetLight uppercase mb-6 flex items-center gap-2">
              <Globe2 className="w-4 h-4" /> Affected Regions
            </h2>
            <div className="space-y-4">
              {data.regions.map((region: any, i: number) => (
                <div key={i} className="p-4 bg-elevated border border-subtle rounded-md group hover:border-default transition-colors">
                  <div className="flex justify-between items-center mb-2">
                    <span className="font-medium text-primary tracking-wide text-sm">{region.name}</span>
                    <span className={`text-[10px] uppercase font-bold px-2 py-1 rounded tracking-wider ${
                      region.risk === 'critical' ? 'bg-criticalDim text-critical/80 border border-critical/10' :
                      region.risk === 'high' ? 'bg-highDim text-high/80 border border-high/10' : 'bg-surface text-secondary border border-subtle/50'
                    }`}>
                      {region.risk}
                    </span>
                  </div>
                  <p className="text-[0.9rem] text-secondary font-light">{region.description}</p>
                </div>
              ))}
            </div>
          </section>

          {/* SECTION 5: POPULATION IMPACT */}
          <section className="bg-surface border border-gold/20 p-7 rounded-lg shadow-lg relative overflow-hidden">
            <div className="absolute top-0 right-0 p-6 opacity-5 pointer-events-none">
              <Users className="w-24 h-24 text-gold" />
            </div>
            <h2 className="text-xs font-semibold tracking-widest text-gold uppercase mb-6 flex items-center gap-2">
              <Users className="w-4 h-4" /> Population Under Threat
            </h2>
            <div className="space-y-6 relative z-10">
              <div>
                <p className="text-xs text-secondary uppercase tracking-widest mb-1">Estimated Affected</p>
                <p className="text-4xl font-light text-gold tracking-tight drop-shadow-sm">{data.population.affected}</p>
              </div>
              <div className="h-px bg-subtle/50 w-full" />
              <div>
                <p className="text-xs text-secondary uppercase tracking-widest mb-1">Assessed Severity</p>
                <p className="text-lg text-primary font-medium tracking-wide">{data.population.severity}</p>
              </div>
            </div>
          </section>
        </div>

        <div className="space-y-8">
          {/* SECTION 4: RISK BREAKDOWN */}
          <section className="bg-surface border border-default p-7 rounded-lg shadow-lg">
            <h2 className="text-xs font-semibold tracking-widest text-violetLight uppercase mb-6 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> Risk Vectors
            </h2>
            <div className="space-y-4">
              {data.risks.map((risk: any, i: number) => (
                <div key={i} className="pb-4 border-b border-subtle/50 last:border-0 last:pb-0">
                  <span className="text-[0.95rem] font-medium text-primary block mb-1">{risk.title}</span>
                  <span className="text-[0.9rem] text-secondary font-light leading-relaxed">{risk.detail}</span>
                </div>
              ))}
            </div>
          </section>

          {/* SECTION 6: KEY HUMANITARIAN CONCERNS */}
          <section className="bg-elevated border border-gold/10 p-7 rounded-lg shadow-lg">
            <h2 className="text-xs font-semibold tracking-widest text-gold uppercase mb-6">Key Humanitarian Concerns</h2>
            <ul className="space-y-4">
              {data.concerns.map((concern: string, i: number) => (
                <li key={i} className="flex items-start space-x-3 group">
                  <div className="mt-1.5 w-1.5 h-1.5 rounded-full bg-gold shrink-0 opacity-70 group-hover:opacity-100 transition-opacity" />
                  <span className="text-[0.95rem] text-primary font-light leading-relaxed">{concern}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      {/* SECTION 7: NAVIGATION */}
      <section className="fixed bottom-0 left-0 right-0 bg-base/80 backdrop-blur-xl border-t border-subtle p-5 z-50 animate-fade-in shadow-[0_-10px_30px_rgba(0,0,0,0.5)]">
        <div className="max-w-5xl mx-auto flex flex-wrap gap-4 justify-between items-center">
          <button 
            onClick={() => navigate(`/analysis/${session_id}`)}
            className="px-4 py-2 text-sm font-medium border border-subtle text-secondary rounded hover:bg-elevated hover:text-primary transition-all flex items-center gap-2"
          >
            <ArrowLeft className="w-4 h-4" /> Analysis
          </button>
          
          <div className="flex gap-4">
            <button 
              onClick={() => navigate(`/simulation/${session_id}`)}
              className="px-5 py-2 text-sm font-medium border border-violet/30 text-violetLight rounded hover:bg-violet/10 transition-all shadow-sm flex items-center gap-2"
            >
              <Layers className="w-4 h-4" /> Scenarios
            </button>
            <button 
              onClick={() => navigate('/heatmap')}
              className="px-5 py-2 text-sm font-medium border border-emerald/30 text-emerald rounded hover:bg-emerald/10 transition-all flex items-center gap-2"
            >
              <Map className="w-4 h-4" /> Heatmap
            </button>
          </div>
        </div>
      </section>
    </div>
  );
};

export default ImpactPage;
