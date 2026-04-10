import { useState, useEffect, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Target, Search, Clock, ArrowRight, Loader2, Database, MapPin, Radio, Signal, AlertTriangle } from 'lucide-react';
import { API_BASE } from '../config';

const RECENT_QUERIES = [
  "Taiwan Strait naval deployments",
  "Nord Stream secondary telemetry",
  "Sub-Saharan supply chain anomalies"
];

const FocusPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [query, setQuery] = useState(location.state?.query || '');
  const [loading, setLoading] = useState(false);
  const [loadingText, setLoadingText] = useState('Filtering signals...');

  // Historical retrieval state
  const [historicalSignals, setHistoricalSignals] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);
  const [searchedQuery, setSearchedQuery] = useState('');

  // Debounced search — fires 500ms after user stops typing
  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setHistoricalSignals([]);
      setSearchedQuery('');
      return;
    }

    const timer = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await fetch(`${API_BASE}/signals/search?q=${encodeURIComponent(trimmed)}&limit=15`);
        if (res.ok) {
          const data = await res.json();
          setHistoricalSignals(data.signals || []);
          setSearchedQuery(trimmed);
        }
      } catch {
        // Silently fail — historical results are optional
      } finally {
        setSearching(false);
      }
    }, 500);

    return () => clearTimeout(timer);
  }, [query]);

  const handleAnalyze = async (e?: React.FormEvent, presetQuery?: string) => {
    if (e) e.preventDefault();
    
    const activeQuery = presetQuery || query;
    if (!activeQuery.trim()) return;

    setLoading(true);
    setLoadingText('Running focused analysis...');

    try {
      const payload = {
        summary: activeQuery.trim(),
        location: 'Global',
        actors: []
      };

      const res = await fetch(`${API_BASE}/analyze`, { 
        method: 'POST', 
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload) 
      });

      if (!res.ok) throw new Error('Network response was not ok');
      const data = await res.json();
      
      navigate(`/analysis/${data.session_id}`);
    } catch (e) {
      console.error(e);
      setLoading(false);
      alert('Failed to run focused analysis. Ensure backend is running.');
    }
  };

  const urgencyStyle = (confidence: number) => {
    if (confidence >= 0.8) return { label: 'critical', cls: 'bg-criticalDim text-critical border-critical/30' };
    if (confidence >= 0.6) return { label: 'high', cls: 'bg-highDim text-high border-high/30' };
    if (confidence >= 0.4) return { label: 'moderate', cls: 'bg-gold/10 text-gold border-gold/30' };
    return { label: 'low', cls: 'bg-elevated text-secondary border-subtle' };
  };

  return (
    <div className="min-h-screen max-w-3xl mx-auto p-8 space-y-10 animate-fade-in flex flex-col pb-32">
      {/* SECTION 1: HEADER */}
      <header className="border-b border-subtle pb-6 text-center">
        <div className="flex items-center justify-center space-x-3 mb-3">
          <Target className="w-8 h-8 text-violet drop-shadow-[0_0_8px_var(--col-violet)]" />
          <h1 className="text-3xl font-light tracking-wide text-primary">Focused Analysis</h1>
        </div>
        <p className="text-sm text-secondary tracking-wide">Command-level targeting for specific regional or contextual anomalies.</p>
      </header>

      {/* SECTION 2: INPUT PANEL */}
      <section className="bg-elevated border border-default p-8 rounded-xl shadow-[0_10px_30px_rgba(0,0,0,0.4)] relative overflow-hidden max-w-2xl mx-auto w-full">
        <div className="absolute inset-0 bg-gradientCard pointer-events-none" />
        
        <form onSubmit={handleAnalyze} className="relative z-10 flex flex-col gap-6">
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-secondary" />
            </div>
            <input
              type="text"
              autoFocus
              disabled={loading}
              placeholder="Enter region, event, or topic..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full bg-base border border-subtle focus:border-violet focus:ring-1 focus:ring-violet rounded-lg pl-12 pr-4 py-4 text-base text-primary outline-none transition-all placeholder:text-secondary/50 shadow-inner disabled:opacity-50"
            />
            {searching && (
              <div className="absolute inset-y-0 right-0 pr-4 flex items-center">
                <Loader2 className="w-4 h-4 text-violetLight animate-spin" />
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2 justify-center">
            <span className="text-[10px] uppercase text-secondary tracking-widest mt-1 mr-2">Suggestions:</span>
            {["Ukraine conflict", "South China Sea", "Middle East tensions"].map((chip, i) => (
              <button
                key={i}
                type="button"
                disabled={loading}
                onClick={() => setQuery(chip)}
                className="text-xs bg-surface border border-subtle hover:border-violet/50 hover:bg-violet/10 text-secondary hover:text-primary px-3 py-1 rounded-full transition-colors disabled:opacity-50"
              >
                {chip}
              </button>
            ))}
          </div>

          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="mt-2 w-full py-4 rounded-lg bg-gradientAccent text-white font-medium text-lg shadow-[0_4px_14px_0_rgba(139,92,246,0.39)] hover:shadow-[0_6px_20px_rgba(139,92,246,0.23)] hover:-translate-y-0.5 transition-all disabled:opacity-50 disabled:hover:-translate-y-0 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>{loadingText}</span>
              </>
            ) : (
              <>
                <span>Analyze</span>
                <ArrowRight className="w-5 h-5" />
              </>
            )}
          </button>
        </form>
      </section>

      {/* SECTION 3: HISTORICAL INTELLIGENCE RETRIEVAL */}
      {historicalSignals.length > 0 && (
        <section className="max-w-2xl mx-auto w-full animate-fade-in">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xs font-semibold tracking-widest text-emerald uppercase flex items-center gap-2">
              <Database className="w-4 h-4" /> Historical Intelligence
            </h3>
            <span className="text-[10px] text-secondary tracking-widest uppercase">
              {historicalSignals.length} signal{historicalSignals.length !== 1 ? 's' : ''} matching "{searchedQuery}"
            </span>
          </div>

          <div className="space-y-3">
            {historicalSignals.map((sig, i) => {
              const urg = urgencyStyle(sig.confidence || 0);
              return (
                <div
                  key={sig.id || i}
                  className="bg-surface border border-default p-4 rounded-lg hover:bg-elevated transition-colors group"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-2">
                        <span className={`text-[9px] uppercase font-bold tracking-wider px-2 py-0.5 rounded border ${urg.cls}`}>
                          {urg.label}
                        </span>
                        <span className="text-[9px] uppercase tracking-widest px-2 py-0.5 bg-base border border-subtle rounded-full text-secondary flex items-center gap-1">
                          <Radio className="w-2.5 h-2.5 text-violetLight" /> {(sig.source || 'unknown').toUpperCase()}
                        </span>
                        {sig.signal_type && (
                          <span className="text-[9px] uppercase tracking-widest text-secondary px-2 py-0.5 bg-base border border-subtle rounded-full">
                            {sig.signal_type}
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-primary font-light leading-relaxed line-clamp-2">
                        {sig.summary || sig.text?.substring(0, 120) || 'Signal detected'}
                      </p>
                      <div className="flex items-center gap-3 mt-2">
                        {sig.location_string && (
                          <span className="text-[10px] text-secondary flex items-center gap-1">
                            <MapPin className="w-3 h-3" /> {sig.location_string}
                          </span>
                        )}
                        {sig.timestamp && (
                          <span className="text-[10px] text-secondary opacity-70">
                            {new Date(sig.timestamp).toLocaleDateString()}
                          </span>
                        )}
                        {sig.confidence != null && (
                          <span className="text-[10px] text-secondary opacity-70">
                            Conf: {(sig.confidence * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <p className="text-[10px] text-secondary text-center mt-4 tracking-wide opacity-60">
            Showing historical signals from the intelligence database. Press "Analyze" to run a full pipeline assessment.
          </p>
        </section>
      )}

      {/* Empty state when query typed but no results */}
      {query.trim().length >= 2 && !searching && historicalSignals.length === 0 && searchedQuery && (
        <section className="max-w-2xl mx-auto w-full text-center py-8">
          <div className="flex flex-col items-center gap-3 text-secondary">
            <Signal className="w-6 h-6 opacity-40" />
            <p className="text-sm">No historical signals match "<span className="text-primary">{searchedQuery}</span>"</p>
            <p className="text-xs opacity-60">Run a full analysis to scan live OSINT sources for this topic.</p>
          </div>
        </section>
      )}

      {/* SECTION 4: RECENT QUERIES */}
      {historicalSignals.length === 0 && (
        <section className="max-w-md mx-auto w-full border-t border-subtle pt-8">
          <h3 className="text-xs font-semibold tracking-widest text-violetLight uppercase flex items-center gap-2 mb-4 justify-center">
            <Clock className="w-4 h-4" /> Personal Trace History
          </h3>
          <ul className="space-y-2">
            {RECENT_QUERIES.map((rq, i) => (
              <li key={i}>
                <button 
                  onClick={() => handleAnalyze(undefined, rq)}
                  disabled={loading}
                  className="w-full text-left px-4 py-3 bg-surface border border-subtle hover:bg-elevated hover:border-default text-secondary hover:text-primary rounded-lg transition-all text-sm font-light disabled:opacity-50"
                >
                  {rq}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};

export default FocusPage;
