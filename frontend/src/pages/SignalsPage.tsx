import { useState, useEffect, useMemo } from 'react';
import { Search, Filter, Signal, Activity, Clock, MapPin, Radio, LayoutList, ChevronDown, AlertTriangle, ExternalLink } from 'lucide-react';
import { API_BASE } from '../config';

// --- MOCK SIGNALS REMOVED ---

const SignalsPage = () => {
  const [loading, setLoading] = useState(true);
  const [signals, setSignals] = useState<any[]>([]);

  // State: Filters, Search, Sort
  const [searchQuery, setSearchQuery] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [urgencyFilter, setUrgencyFilter] = useState('');
  const [sortOption, setSortOption] = useState('latest');

  useEffect(() => {
    fetch(`${API_BASE}/signals`)
      .then(res => res.json())
      .then(data => {
        // Map backend schema to frontend expectations
        const mappedSignals = (data.signals || []).map((s: any) => ({
          id: s.id || Math.random(),
          title: (s.summary || s.text || 'Signal Detected').substring(0, 60) + '...',
          content: s.summary || s.text || 'No description available',
          source: (s.source || 'Unknown').toUpperCase(),
          location: s.location_string || 'Global',
          urgency: s.urgency_score > 0.8 ? 'critical' : s.urgency_score > 0.5 ? 'high' : 'moderate',
          timestamp: s.timestamp ? new Date(s.timestamp).toLocaleTimeString() : 'Recently',
          url: s.url || '',
          type: 'general'
        }));
        setSignals(mappedSignals);
        setLoading(false);
      })
      .catch(err => {
        console.error('Failed to fetch signals:', err);
        // Fallback to empty array
        setSignals([]);
        setLoading(false);
      });
  }, []);

  const filteredSignals = useMemo(() => {
    let result = [...signals];

    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      result = result.filter(sig => sig.title.toLowerCase().includes(q) || sig.content.toLowerCase().includes(q));
    }

    if (sourceFilter) {
      result = result.filter(sig => sig.source.toLowerCase() === sourceFilter.toLowerCase());
    }

    if (urgencyFilter) {
      result = result.filter(sig => sig.urgency.toLowerCase() === urgencyFilter.toLowerCase());
    }

    if (sortOption === 'urgency') {
      const urgencyRank: Record<string, number> = { 'critical': 4, 'high': 3, 'moderate': 2, 'low': 1 };
      result.sort((a, b) => urgencyRank[b.urgency] - urgencyRank[a.urgency]);
    } else {
      // Dummy sort by latest (keeping array order as mock latest)
    }

    return result;
  }, [signals, searchQuery, sourceFilter, urgencyFilter, sortOption]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center animate-fade-in">
        <Activity className="w-8 h-8 text-emerald animate-pulse" />
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 space-y-8 animate-fade-in pb-32">
      {/* SECTION 1: HEADER */}
      <header className="border-b border-subtle pb-5 pt-4">
        <div className="flex items-center space-x-3 mb-2">
          <Signal className="w-8 h-8 text-violet drop-shadow-sm" />
          <div>
            <h1 className="text-3xl font-light tracking-wide text-primary">Signals Feed</h1>
            <p className="text-sm text-secondary tracking-wide flex items-center gap-2 mt-1">
              <span className="w-2 h-2 rounded-full bg-emerald shadow-[0_0_8px_var(--col-emerald)] animate-pulse" />
              Real-time intelligence inputs from multiple sources
            </p>
          </div>
        </div>
      </header>

      {/* SECTION 2: FILTERS + SEARCH */}
      <section className="bg-surface border border-default p-4 rounded-lg shadow-sm flex flex-col lg:flex-row gap-4 items-center justify-between">
        <div className="relative w-full lg:w-96">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Search className="h-4 w-4 text-secondary" />
          </div>
          <input
            type="text"
            placeholder="Search signals..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-base border border-subtle focus:border-violet focus:ring-1 focus:ring-violet rounded-md pl-10 pr-4 py-2.5 text-sm text-primary outline-none transition-all placeholder:text-secondary/50 shadow-inner"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 w-full lg:w-auto">
          <div className="flex items-center space-x-2 bg-base border border-subtle rounded-md px-3 py-2">
            <Filter className="w-4 h-4 text-secondary outline-none" />
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="bg-transparent text-sm text-primary appearance-none outline-none pr-4 cursor-pointer"
            >
              <option value="">All Sources</option>
              <option value="rss">RSS</option>
              <option value="reddit">Reddit</option>
              <option value="gdelt">GDELT</option>
              <option value="gnews">GNews</option>
              <option value="telegram">Telegram</option>
            </select>
          </div>

          <div className="flex items-center space-x-2 bg-base border border-subtle rounded-md px-3 py-2">
            <AlertTriangle className="w-4 h-4 text-secondary outline-none" />
            <select
              value={urgencyFilter}
              onChange={(e) => setUrgencyFilter(e.target.value)}
              className="bg-transparent text-sm text-primary appearance-none outline-none pr-4 cursor-pointer"
            >
              <option value="">All Urgencies</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="moderate">Moderate</option>
              <option value="low">Low</option>
            </select>
          </div>

          <div className="flex items-center space-x-2 bg-base border border-subtle rounded-md px-3 py-2">
            <LayoutList className="w-4 h-4 text-secondary outline-none" />
            <select
              value={sortOption}
              onChange={(e) => setSortOption(e.target.value)}
              className="bg-transparent text-sm text-primary appearance-none outline-none pr-4 cursor-pointer"
            >
              <option value="latest">Latest First</option>
              <option value="urgency">Highest Urgency</option>
            </select>
          </div>
        </div>
      </section>

      {/* SECTION 3: SIGNALS DISPLAY */}
      <section className="space-y-4">
        {filteredSignals.length === 0 ? (
          <div className="text-center py-20 text-secondary border border-dashed border-subtle rounded-lg">
            No signals match the current filters.
          </div>
        ) : (
          filteredSignals.map((sig) => (
            <div
              key={sig.id}
              className={`bg-surface border border-default p-5 rounded-lg hover:bg-elevated transition-colors shadow-sm flex flex-col md:flex-row md:items-start justify-between gap-6 group ${sig.url ? 'cursor-pointer' : ''}`}
              onClick={() => sig.url && window.open(sig.url, '_blank', 'noopener,noreferrer')}
            >
              <div className="flex-1 space-y-3">
                <div className="flex items-center space-x-3 mb-1">
                  <span className={`text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded border shadow-sm flex items-center gap-1 ${
                    sig.urgency === 'critical' ? 'bg-criticalDim text-critical border-critical/30' :
                    sig.urgency === 'high' ? 'bg-highDim text-high border-high/30' :
                    sig.urgency === 'moderate' ? 'bg-gold/10 text-gold border-gold/30' :
                    'bg-elevated text-secondary border-subtle'
                  }`}>
                    {sig.urgency}
                  </span>
                  <span className="text-[10px] uppercase tracking-widest px-2 py-0.5 bg-base border border-subtle rounded-full text-secondary flex items-center gap-1">
                    <Radio className="w-3 h-3 text-violetLight" /> {sig.source}
                  </span>
                </div>
                
                <h3 className="text-lg font-medium text-primary tracking-wide">{sig.title}</h3>
                <p className="text-sm text-secondary font-light leading-relaxed max-w-4xl">{sig.content}</p>
              </div>

              <div className="flex flex-row md:flex-col items-center md:items-end justify-between md:justify-start gap-4 shrink-0 text-secondary md:border-l border-subtle md:pl-6">
                <div className="flex items-center space-x-1 text-xs">
                  <MapPin className="w-3.5 h-3.5" />
                  <span>{sig.location}</span>
                </div>
                <div className="flex items-center space-x-1 text-xs opacity-70">
                  <Clock className="w-3 h-3" />
                  <span>{sig.timestamp}</span>
                </div>
                {sig.url && (
                  <div className="flex items-center space-x-1 text-xs text-violetLight opacity-0 group-hover:opacity-100 transition-opacity">
                    <ExternalLink className="w-3 h-3" />
                    <span>Source</span>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </section>

      {/* SECTION 4: LOAD MORE */}
      {filteredSignals.length > 0 && (
        <section className="flex justify-center pt-6">
          <button className="px-6 py-2.5 text-sm font-medium border border-subtle text-secondary rounded hover:bg-elevated hover:text-primary transition-all flex items-center gap-2">
            Load More Signals <ChevronDown className="w-4 h-4" />
          </button>
        </section>
      )}
    </div>
  );
};

export default SignalsPage;
