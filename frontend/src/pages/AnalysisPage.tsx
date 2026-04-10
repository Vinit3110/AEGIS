import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CheckCircle2, Target, AlertTriangle, Shield, Map, ActivitySquare } from 'lucide-react';
import { API_BASE } from '../config';

const STAGES = ['Fetching Signals', 'Normalizing Data', 'Correlating Events', 'Running AI Analysis', 'Generating Recommendations'];

const AnalysisPage = () => {
  const { session_id } = useParams();
  const navigate = useNavigate();
  
  // Real-time state
  const [status, setStatus] = useState<'processing' | 'complete' | 'error'>('processing');
  const [currentStageIdx, setCurrentStageIdx] = useState(0);
  const [data, setData] = useState<any>({
    summary: '',
    signals: [],
    insights: [],
    predictions: [],
    actions: []
  });
  const [versions, setVersions] = useState<any[]>([]);

  useEffect(() => {
    let isMounted = true;
    let sseSource: EventSource | null = null;
    
    // First fetch current result in case it's already complete or in-progress
    Promise.all([
      fetch(`${API_BASE}/result/${session_id}`).then(res => res.json()).catch(() => ({})),
      fetch(`${API_BASE}/sessions/${session_id}/versions`).then(res => res.json()).catch(() => ({ versions: [] }))
    ]).then(([initialData, versionData]) => {
        if (!isMounted) return;
        if (initialData && !initialData.error) {
          setStatus(initialData.status || 'processing');
          
          // Move stage appropriately (backend: analyzing, strategizing, final)
          const stg = (initialData.stage || '').toLowerCase();
          let sidx = 0;
          if (stg === 'strategizing') sidx = 2;
          if (stg === 'governance') sidx = 3;
          if (stg === 'final' || initialData.status === 'complete') sidx = 4;
          setCurrentStageIdx(sidx);
          
          setData((prev: any) => ({
            ...prev,
            summary: initialData.summary || prev.summary,
            signals: Array.isArray(initialData.signals) && typeof initialData.signals[0] === 'object' ? initialData.signals : (initialData.signals?.map((s: string) => ({ title: s, location: 'Global', source: 'AICS', urgency: 'high' })) || prev.signals),
            insights: initialData.insights || prev.insights,
            predictions: initialData.predictions || prev.predictions,
            actions: initialData.actions || prev.actions
          }));

          if (versionData && versionData.versions) {
             setVersions(versionData.versions);
          }

          // Connect SSE only if not complete
          if (initialData.status !== 'complete') {
             sseSource = new EventSource(`${API_BASE}/sessions/${session_id}/stream`);
             
             sseSource.addEventListener('stage', (e) => {
               try {
                 const parsed = JSON.parse(e.data);
                 const pstg = (parsed.stage || '').toLowerCase();
                 let psidx = currentStageIdx;
                 if (pstg === 'strategizing') psidx = 2;
                 if (pstg === 'governance') psidx = 3;
                 if (pstg === 'final') psidx = 4;
                 setCurrentStageIdx(psidx);

                 // also refresh versions occasionally if active
                 fetch(`${API_BASE}/sessions/${session_id}/versions`)
                    .then(r => r.json())
                    .then(vData => {
                       if (vData.versions) setVersions(vData.versions);
                    }).catch(()=>{});
               } catch (err) {}
             });
             
             sseSource.addEventListener('final', (e) => {
               try {
                 const parsed = JSON.parse(e.data);
                 setStatus('complete');
                 setCurrentStageIdx(4);
                 setData({
                   summary: parsed.summary || '',
                   signals: Array.isArray(parsed.signals) && typeof parsed.signals[0] === 'object' ? parsed.signals : (parsed.signals?.map((s: string) => ({ title: s, location: 'Global', source: 'AICS', urgency: 'high' })) || []),
                   insights: parsed.insights || [],
                   predictions: parsed.predictions || [],
                   actions: parsed.actions || []
                 });
                 if (sseSource) sseSource.close();
               } catch (err) {}
             });
             
             sseSource.onerror = (err) => {
               console.error("SSE Error:", err);
               if (sseSource) sseSource.close();
             };
          }
        }
      })
      .catch(err => {
         console.error('Failed to init analysis state:', err);
         if (isMounted) setStatus('error');
      });

    return () => { 
      isMounted = false; 
      if (sseSource) sseSource.close();
    };
  }, [session_id]);

  return (
    <div className="min-h-screen p-8 space-y-8 animate-fade-in relative pb-32">
      {/* SECTION 1: HEADER */}
      <header className="sticky top-0 z-50 bg-base/90 backdrop-blur-md border-b pb-4 mb-8 flex justify-between items-end pt-4" style={{ borderColor: 'var(--border-subtle)' }}>
        <div>
          <h1 className="text-2xl font-bold tracking-wide" style={{ color: 'var(--text-primary)' }}>Intelligence Analysis</h1>
          <p className="text-xs mt-1 tracking-widest uppercase font-mono" style={{ color: 'var(--text-muted)' }}>Session ID: {session_id}</p>
        </div>
        <div className="flex items-center space-x-2 px-3 py-1.5 rounded-full border" style={{ background: 'var(--bg-card)', borderColor: 'var(--border-subtle)' }}>
          {status === 'processing' ? (
            <>
              <div className="w-2.5 h-2.5 rounded-full bg-emerald animate-pulse shadow-[0_0_8px_var(--col-emerald)]" />
              <span className="text-sm text-emerald font-medium tracking-wide">Processing...</span>
            </>
          ) : (
            <>
              <CheckCircle2 className="w-4 h-4 text-emerald drop-shadow-md" />
              <span className="text-sm text-emerald font-medium tracking-wide">Complete</span>
            </>
          )}
        </div>
      </header>

      {/* SECTION 2: LIVE PROCESSING TIMELINE */}
      <div className="flex items-center justify-between relative px-2 my-10 overflow-x-auto pb-4 hide-scrollbar">
        <div className="absolute left-0 right-0 top-1/2 h-px bg-subtle -z-10" />
        {(versions.length > 0 ? versions.map((v: any) => `Version ${v.version}`) : STAGES).map((stage: string, idx: number, arr: any[]) => {
          const isCompleted = versions.length > 0 
                ? idx < arr.length - 1 || status === 'complete' 
                : (idx < currentStageIdx || status === 'complete');
          const isActive = versions.length > 0 
                ? idx === arr.length - 1 && status !== 'complete'
                : (idx === currentStageIdx && status !== 'complete');
          return (
            <div key={stage} className="flex flex-col items-center space-y-3 bg-base px-3 py-1 min-w-[120px]">
              <div className={`w-4 h-4 rounded-full border-2 transition-all duration-300 ${
                isCompleted ? 'bg-emerald border-emerald shadow-[0_0_8px_var(--col-emerald)]' : 
                isActive ? 'border-violet bg-violetLight animate-pulse shadow-[0_0_12px_var(--col-violet)]' : 'border-subtle bg-surface'
              }`} />
              <span className={`text-[10px] uppercase font-bold tracking-wider ${
                isCompleted ? 'text-emerald' :
                isActive ? 'text-violetLight drop-shadow-sm' : 'text-secondary/40'
              }`}>{stage}</span>
            </div>
          )
        })}
      </div>

      {/* DYNAMIC CONTENT REVEAL */}
      <div className="space-y-8 mt-12">
        {/* SECTION 3: SUMMARY */}
        {data.summary && (
          <section className="bg-elevated border border-default p-8 rounded-lg relative overflow-hidden animate-fade-in shadow-xl transition-all duration-500 ease-out">
            <div className="absolute inset-0 bg-gradientCard pointer-events-none" />
            <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-5 sticky relative z-10 flex items-center gap-2 drop-shadow-sm">
               <ActivitySquare className="w-4 h-4" /> Final Assessment
            </h2>
            <p className="text-[1.1rem] leading-[1.8] text-primary relative z-10 font-light tracking-wide filter drop-shadow-sm">
              {data.summary}
            </p>
          </section>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-8">
            {/* SECTION 5: INSIGHTS */}
            {data.insights.length > 0 && (
              <section className="bg-surface border border-default p-7 rounded-lg animate-fade-in shadow-lg">
                <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-5">Key Insights</h2>
                <ul className="space-y-4">
                  {data.insights.map((insight: string, i: number) => (
                    <li key={i} className="flex items-start space-x-4 group">
                      <Target className="w-5 h-5 text-gold mt-0.5 shrink-0 group-hover:scale-110 transition-transform" />
                      <span className="text-[0.95rem] text-primary font-light leading-relaxed">{insight}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {/* SECTION 7: RECOMMENDED ACTIONS */}
            {data.actions.length > 0 && (
              <section className="bg-surface border border-gold/40 p-7 rounded-lg animate-fade-in shadow-[0_0_15px_rgba(245,158,11,0.05)]">
                <h2 className="text-sm font-semibold tracking-widest text-gold uppercase mb-5 flex items-center gap-2 drop-shadow-sm">
                  <Shield className="w-5 h-5" /> Recommended Actions
                </h2>
                <ul className="space-y-4">
                  {data.actions.map((action: string, i: number) => (
                    <li key={i} className="p-4 bg-elevated border border-gold/20 rounded-md text-[0.95rem] text-primary shadow-sm hover:border-gold/40 transition-colors">
                      {action}
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>

          <div className="space-y-8">
            {/* SECTION 6: PREDICTIONS */}
            {data.predictions.length > 0 && (
              <section className="bg-surface border border-default p-7 rounded-lg animate-fade-in shadow-lg">
                <h2 className="text-sm font-semibold tracking-widest text-violetLight uppercase mb-5">Risk Predictions</h2>
                <div className="space-y-5">
                  {data.predictions.map((pred: any, i: number) => (
                    <div key={i} className="p-5 bg-elevated border border-subtle rounded-lg flex flex-col space-y-3 relative overflow-hidden group hover:border-default transition-colors">
                      <div className="absolute top-0 right-0 p-3 opacity-5 group-hover:opacity-10 transition-opacity">
                        <AlertTriangle className="w-16 h-16" />
                      </div>
                      <span className={`text-[10px] font-bold uppercase tracking-wider w-max px-2.5 py-1 rounded shadow-sm ${
                        (pred.risk || '').includes('High') ? 'bg-criticalDim text-critical border border-critical/20' : 'bg-highDim text-high border border-high/20'
                      }`}>
                        {pred.risk || pred.probability || 'Unknown'}
                      </span>
                      <p className="text-[0.95rem] text-primary relative z-10 font-light leading-relaxed">{pred.text || pred.description || ''}</p>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* SECTION 4: SIGNALS USED */}
            {data.signals.length > 0 && (
              <section className="bg-surface border border-default p-7 rounded-lg animate-fade-in shadow-lg">
                <h2 className="text-sm font-semibold tracking-widest text-secondary uppercase mb-5">Tracing: Signals Used</h2>
                <div className="space-y-3">
                  {data.signals.map((sig: any, i: number) => (
                    <div key={i} className="p-4 border border-subtle rounded-md flex flex-col space-y-2 bg-base hover:bg-elevated transition-colors">
                      <span className="text-[0.9rem] font-medium tracking-wide">{sig.title}</span>
                      <div className="flex justify-between items-center mt-2 pt-2 border-t border-subtle/50">
                        <span className="text-[10px] bg-surface border border-default px-2 py-0.5 rounded text-secondary uppercase tracking-wider shadow-sm">{sig.source}</span>
                        <span className="text-[10px] text-secondary font-mono">{sig.location}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        </div>
      </div>

      {/* SECTION 8: NAVIGATION TO DEEPER PAGES */}
      {status === 'complete' && (
        <section className="fixed bottom-0 left-0 right-0 bg-base/80 backdrop-blur-xl border-t border-subtle p-5 z-50 animate-fade-in shadow-[0_-10px_30px_rgba(0,0,0,0.5)]">
          <div className="max-w-6xl mx-auto flex justify-end space-x-5">
            <button 
              onClick={() => navigate(`/heatmap`)}
              className="px-5 py-2.5 text-sm font-medium border border-subtle text-primary rounded-md hover:bg-elevated transition-all flex items-center gap-2 shadow-sm"
            >
              <Map className="w-4 h-4 text-emerald" /> View Heatmap
            </button>
            <button 
              onClick={() => navigate(`/simulation/${session_id}`)}
              className="px-5 py-2.5 text-sm font-medium border border-violet/30 bg-violet/5 text-violetLight rounded-md hover:bg-violet/10 hover:border-violet/50 transition-all shadow-sm flex items-center gap-2"
            >
              View Simulation Scenarios
            </button>
          </div>
        </section>
      )}
    </div>
  );
};

export default AnalysisPage;
