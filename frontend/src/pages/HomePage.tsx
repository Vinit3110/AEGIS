import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Play, AlertTriangle, CheckCircle2, Circle, Sparkles, ChevronDown, Loader2 } from 'lucide-react';
import { API_BASE } from '../config';

const PIPELINE_STAGES = [
  { label: 'Fetching signals from OSINT streams', key: 'fetching' },
  { label: 'Normalizing and clustering events', key: 'normalizing' },
  { label: 'Running AI correlation engine', key: 'correlating' },
  { label: 'Predicting escalation vectors', key: 'predicting' },
  { label: 'Generating intelligence brief', key: 'generating' },
];

const HomePage = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [pipelineOpen, setPipelineOpen] = useState(false);
  const [currentStage, setCurrentStage] = useState(-1);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const stageTimers = useRef<ReturnType<typeof setTimeout>[]>([]);

  const [stats, setStats] = useState({ activeSignals: 214, threatIndex: 67, clusters: 3 });
  const [signals, setSignals] = useState<any[]>([
    { source: 'GDELT', text: 'Armored units mobilizing toward eastern corridor', time: '2m ago', type: 'military', urgency: 0.8 },
    { source: 'RSS', text: 'SCADA anomaly — energy infrastructure breach', time: '5m ago', type: 'cyber', urgency: 0.7 },
  ]);

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE}/signals?limit=4`).then(r => r.json()).catch(() => ({ signals: [], count: 0 })),
      fetch(`${API_BASE}/events`).then(r => r.json()).catch(() => ({ events: [] }))
    ]).then(([signalsData, eventsData]) => {
        const sigs = (signalsData.signals || []).slice(0, 4).map((s: any) => ({
          source: (s.source || 'UNKNOWN').toUpperCase(),
          text: s.text || 'Signal detected',
          time: s.timestamp ? new Date(s.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'recently',
          type: s.event_type || 'general',
          urgency: s.urgency_score || 0.5,
        }));
        if (sigs.length > 0) setSignals(sigs);

        let threatScore = 50;
        let clusterCount = 3;
        
        if (eventsData.events && eventsData.events.length > 0) {
            clusterCount = eventsData.events.length;
            // Use actual threat_score (or fallback to confidence assuming 0-1)
            const scores = eventsData.events.map((e: any) => e.threat_score !== undefined ? (e.threat_score <= 1 ? e.threat_score * 100 : e.threat_score) : (e.avg_confidence * 100 || 50));
            threatScore = Math.max(1, Math.min(99, Math.round(scores.reduce((a: number,b: number)=>a+b, 0) / scores.length)));
        }

        setStats({
          activeSignals: signalsData.count || sigs.length || 214,
          threatIndex: threatScore,
          clusters: clusterCount,
        });
    });
  }, []);

  const handleForceScan = async () => {
    setLoading(true);
    try {
      await fetch(`${API_BASE}/brief/trigger`, { method: 'POST' });
      alert('Pipeline triggered natively. DB will populate in background.');
    } catch (e) {
      alert('Failed to trigger scan.');
    } finally {
      setLoading(false);
      window.location.reload();
    }
  };

  // Cleanup timers on unmount
  useEffect(() => () => stageTimers.current.forEach(clearTimeout), []);

  const handleTrigger = async () => {
    if (loading) return;

    // Open pipeline panel and start visual progress
    setPipelineOpen(true);
    setLoading(true);
    setCurrentStage(0);

    // Animate through stages 0→4 with delays
    PIPELINE_STAGES.forEach((_, idx) => {
      const t = setTimeout(() => setCurrentStage(idx + 1), 900 * (idx + 1));
      stageTimers.current.push(t);
    });

    try {
      const res = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ summary: 'Global Scan', location: 'Global', actors: [] }),
      });
      if (!res.ok) throw new Error('Failed');
      const data = await res.json();
      setSessionId(data.session_id);

      // Wait for visual completion then navigate
      const navTimer = setTimeout(() => navigate(`/analysis/${data.session_id}`), 5200);
      stageTimers.current.push(navTimer);
    } catch {
      stageTimers.current.forEach(clearTimeout);
      stageTimers.current = [];
      setLoading(false);
      setCurrentStage(-1);
      setPipelineOpen(false);
      alert('Backend unavailable. Ensure it is running on localhost:8000.');
    }
  };

  const threatLevel = stats.threatIndex >= 70 ? 'HIGH' : stats.threatIndex >= 40 ? 'MODERATE' : 'LOW';
  const threatColor = stats.threatIndex >= 70 ? 'var(--col-critical)' : stats.threatIndex >= 40 ? 'var(--col-gold)' : 'var(--col-emerald)';
  const threatEscalation = stats.threatIndex >= 70 ? 'escalating' : stats.threatIndex >= 40 ? 'elevated' : 'stable';

  const sourceBadge = (source: string) => {
    if (source === 'GDELT') return { bg: 'rgba(139,92,246,0.15)', text: '#A78BFA', border: 'rgba(139,92,246,0.3)' };
    if (source === 'RSS') return { bg: 'rgba(16,185,129,0.15)', text: '#10B981', border: 'rgba(16,185,129,0.3)' };
    if (source === 'REDDIT') return { bg: 'rgba(245,158,11,0.15)', text: '#F59E0B', border: 'rgba(245,158,11,0.3)' };
    return { bg: 'rgba(255,255,255,0.05)', text: 'var(--text-secondary)', border: 'var(--border-subtle)' };
  };

  const typeColor = (type: string) => {
    if (type === 'military') return '#10B981';
    if (type === 'cyber') return '#8B5CF6';
    if (type === 'diplomatic') return '#F59E0B';
    return '#F97316';
  };

  return (
    <div className="min-h-screen animate-fade-in" style={{ padding: '32px 36px' }}>

      {/* ══════════════════════════════════
          HEADER ROW
      ══════════════════════════════════ */}
      <header className="flex items-center justify-between mb-10">
        <div>
          <p className="text-xs font-bold tracking-[0.2em] uppercase" style={{ color: 'var(--text-muted)' }}>
            Live Feed
          </p>
        </div>

        <div className="flex gap-4">
          {/* Force Pipeline Scan */}
          <button
            onClick={handleForceScan}
            disabled={loading}
            className="flex items-center gap-2.5 px-5 py-2.5 rounded-lg font-semibold text-sm tracking-wide transition-all duration-200 disabled:opacity-80 border border-violet/30 hover:bg-violet/10 hover:border-violet/50 text-violetLight"
          >
            Run Background Pipeline
          </button>

          {/* Trigger Analysis Button */}
          <button
            onClick={handleTrigger}
            disabled={loading}
            className="flex items-center gap-2.5 px-6 py-2.5 rounded-lg font-semibold text-sm tracking-wide transition-all duration-200 disabled:opacity-80"
            style={{
              background: 'linear-gradient(135deg, #10B981 0%, #059669 50%, #8B5CF6 100%)',
              color: '#fff',
              boxShadow: loading
                ? '0 0 30px rgba(16, 185, 129, 0.4), 0 0 60px rgba(139, 92, 246, 0.2)'
                : '0 4px 24px rgba(16, 185, 129, 0.3), 0 2px 8px rgba(139, 92, 246, 0.2)',
            }}
          >
            {loading ? (
              <Loader2 className="w-4 h-4" style={{ animation: 'spin 1s linear infinite' }} />
            ) : (
              <Play className="w-4 h-4" fill="currentColor" />
            )}
            {loading ? 'Processing...' : 'Deep Analysis Session'}
            <ChevronDown
              className="w-3.5 h-3.5 transition-transform duration-300"
              style={{ transform: pipelineOpen ? 'rotate(180deg)' : 'rotate(0deg)', opacity: 0.7 }}
            />
          </button>
        </div>
      </header>

      {/* ══════════════════════════════════
          PIPELINE DROPDOWN — slide open on trigger
      ══════════════════════════════════ */}
      <div className={`pipeline-panel ${pipelineOpen ? 'open' : 'closed'} mb-8`}>
        <div
          className="aegis-card p-6"
          style={{
            borderColor: 'rgba(139, 92, 246, 0.25)',
            background: 'rgba(13, 10, 25, 0.85)',
            boxShadow: '0 0 40px rgba(139, 92, 246, 0.08), inset 0 1px 0 rgba(139, 92, 246, 0.1)',
          }}
        >
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-2">
              <Sparkles className="w-3.5 h-3.5 text-violetLight" />
              <span className="text-[0.7rem] font-bold tracking-[0.18em] uppercase text-violetLight">Agent Pipeline</span>
            </div>
            <span className="text-[0.65rem] tracking-widest uppercase" style={{ color: 'var(--text-muted)' }}>
              {sessionId ? `Session ${sessionId.slice(-8)}` : 'Initializing...'}
            </span>
          </div>

          <div className="space-y-3">
            {PIPELINE_STAGES.map((stage, i) => {
              const done = currentStage > i + 1;
              const active = currentStage === i + 1;
              const pending = currentStage <= i;

              return (
                <div
                  key={stage.key}
                  className="pipeline-stage flex items-center gap-4 py-2.5 px-4 rounded-lg transition-all duration-300"
                  style={{
                    animationDelay: `${i * 0.08}s`,
                    background: active
                      ? 'rgba(139, 92, 246, 0.08)'
                      : done
                      ? 'rgba(16, 185, 129, 0.04)'
                      : 'transparent',
                    borderLeft: active
                      ? '2px solid rgba(139, 92, 246, 0.6)'
                      : done
                      ? '2px solid rgba(16, 185, 129, 0.4)'
                      : '2px solid transparent',
                  }}
                >
                  {/* Icon */}
                  <div className="shrink-0 w-5 flex items-center justify-center">
                    {done && <CheckCircle2 className="w-4.5 h-4.5" style={{ color: 'var(--col-emerald)', width: 18, height: 18 }} />}
                    {active && (
                      <div className="w-4.5 h-4.5 rounded-full border-2 flex items-center justify-center"
                        style={{ borderColor: 'var(--col-violet-light)', width: 18, height: 18 }}
                      >
                        <div className="w-2 h-2 rounded-full bg-violetLight animate-pulse" />
                      </div>
                    )}
                    {pending && (
                      <Circle className="w-4 h-4" style={{ color: 'var(--text-muted)' }} />
                    )}
                  </div>

                  {/* Label + number */}
                  <div className="flex items-center gap-3 flex-1">
                    <span
                      className="text-xs font-medium tracking-wide"
                      style={{
                        color: active
                          ? 'var(--col-violet-light)'
                          : done
                          ? 'var(--text-primary)'
                          : 'var(--text-muted)',
                      }}
                    >
                      {stage.label}
                    </span>
                  </div>

                  {/* Stage number badge */}
                  <span className="text-[0.6rem] font-mono tabular-nums px-2 py-0.5 rounded"
                    style={{ background: 'rgba(255,255,255,0.04)', color: 'var(--text-muted)' }}>
                    {String(i + 1).padStart(2, '0')}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Progress bar */}
          <div className="mt-5 h-[2px] rounded-full" style={{ background: 'var(--border-subtle)' }}>
            <div
              className="h-full rounded-full transition-all duration-700"
              style={{
                width: `${Math.max(0, (currentStage / PIPELINE_STAGES.length) * 100)}%`,
                background: 'linear-gradient(90deg, var(--col-emerald), var(--col-violet))',
                boxShadow: '0 0 8px rgba(139, 92, 246, 0.4)',
              }}
            />
          </div>
        </div>
      </div>

      {/* ══════════════════════════════════
          STAT CARDS — 3 columns
      ══════════════════════════════════ */}
      <div className="grid grid-cols-3 gap-5 mb-8">
        {/* Active Signals — emerald accent */}
        <div className="aegis-card p-6" style={{ borderColor: 'rgba(16,185,129,0.15)', boxShadow: '0 0 24px rgba(16,185,129,0.04)' }}>
          <p className="text-[0.6rem] font-bold tracking-[0.18em] uppercase mb-3" style={{ color: 'var(--text-muted)' }}>Active Signals</p>
          <p className="text-4xl font-bold leading-none" style={{ color: 'var(--col-emerald)', textShadow: '0 0 20px rgba(16,185,129,0.3)' }}>
            {stats.activeSignals}
          </p>
          <p className="text-[0.65rem] mt-2.5 flex items-center gap-1" style={{ color: 'var(--text-muted)' }}>
            <span style={{ color: 'var(--col-emerald)', fontSize: '0.65rem' }}>↑</span>
            +18 last 10m
          </p>
        </div>

        {/* Threat Index — dynamic color */}
        <div className="aegis-card p-6" style={{ borderColor: `${threatColor}25`, boxShadow: `0 0 24px ${threatColor}08` }}>
          <p className="text-[0.6rem] font-bold tracking-[0.18em] uppercase mb-3" style={{ color: 'var(--text-muted)' }}>Threat Index</p>
          <p className="text-4xl font-bold leading-none">
            <span style={{ color: threatColor, textShadow: `0 0 20px ${threatColor}50` }}>{stats.threatIndex}</span>
            <span className="text-lg font-normal ml-0.5" style={{ color: 'var(--text-muted)' }}>/100</span>
          </p>
          <p className="text-[0.65rem] mt-2.5 uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>
            {threatLevel} — {threatEscalation}
          </p>
        </div>

        {/* Event Clusters — neutral */}
        <div className="aegis-card p-6">
          <p className="text-[0.6rem] font-bold tracking-[0.18em] uppercase mb-3" style={{ color: 'var(--text-muted)' }}>Event Clusters</p>
          <p className="text-4xl font-bold leading-none" style={{ color: 'var(--text-primary)' }}>{stats.clusters}</p>
          <p className="text-[0.65rem] mt-2.5" style={{ color: 'var(--text-muted)' }}>
            {Math.max(1, Math.floor(stats.clusters / 2))} critical zones
          </p>
        </div>
      </div>

      {/* ══════════════════════════════════
          INCOMING SIGNALS FEED
      ══════════════════════════════════ */}
      <div className="aegis-card p-7 mb-6">
        <div className="flex items-center justify-between mb-6">
          <p className="text-[0.6rem] font-bold tracking-[0.18em] uppercase" style={{ color: 'var(--text-muted)' }}>
            Incoming Signals
          </p>
          <div className="flex items-center gap-1.5">
            <div className="w-1.5 h-1.5 rounded-full bg-emerald" style={{ animation: 'pulse-glow-emerald 2s ease-in-out infinite' }} />
            <span className="text-[0.6rem] font-bold tracking-[0.12em] uppercase" style={{ color: 'var(--col-emerald)' }}>Live</span>
          </div>
        </div>

        <div className="space-y-6">
          {signals.map((sig, i) => {
            const badge = sourceBadge(sig.source);
            const tc = typeColor(sig.type);
            return (
              <div key={i}>
                <div className="flex items-start gap-4">
                  <span
                    className="text-[0.6rem] font-bold px-2.5 py-1 rounded shrink-0 mt-0.5 tracking-wider"
                    style={{ background: badge.bg, color: badge.text, border: `1px solid ${badge.border}` }}
                  >
                    {sig.source}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm leading-snug font-medium" style={{ color: 'var(--text-primary)' }}>
                      {sig.text}
                    </p>
                    <div className="flex items-center gap-3 mt-2">
                      <span className="text-[0.6rem]" style={{ color: 'var(--text-muted)' }}>{sig.time}</span>
                      <span
                        className="text-[0.6rem] px-2 py-0.5 rounded font-medium tracking-wide"
                        style={{ background: `${tc}12`, color: tc, border: `1px solid ${tc}28` }}
                      >
                        {sig.type}
                      </span>
                    </div>
                    {/* Type underline */}
                    <div className="mt-2.5 h-[2px] w-20 rounded-full" style={{ background: `linear-gradient(90deg, ${tc}, transparent)` }} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ══════════════════════════════════
          THREAT ASSESSMENT
      ══════════════════════════════════ */}
      <div
        className="aegis-card p-8 mb-6"
        style={{
          borderColor: `${threatColor}22`,
          boxShadow: `0 0 40px ${threatColor}06, inset 0 1px 0 ${threatColor}10`,
        }}
      >
        <div className="flex items-start justify-between mb-5">
          <div>
            <h2 className="text-2xl font-bold tracking-widest mb-1.5">
              <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>THREAT: </span>
              <span style={{ color: threatColor, textShadow: `0 0 24px ${threatColor}60` }}>{threatLevel}</span>
            </h2>
            <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>
              Confidence score — {stats.threatIndex}%
            </span>
          </div>

          <div
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg"
            style={{
              background: 'rgba(245,158,11,0.08)',
              border: '1px solid rgba(245,158,11,0.25)',
            }}
          >
            <AlertTriangle className="w-3.5 h-3.5 text-gold" />
            <span className="text-[0.7rem] font-bold text-gold tracking-wide">Review Required</span>
          </div>
        </div>

        {/* Confidence bar */}
        <div className="h-[3px] w-full rounded-full mb-6" style={{ background: 'rgba(255,255,255,0.05)' }}>
          <div
            className="h-full rounded-full"
            style={{
              width: `${stats.threatIndex}%`,
              background: 'linear-gradient(90deg, var(--col-emerald), var(--col-gold), var(--col-critical))',
              boxShadow: '0 0 6px rgba(245,158,11,0.3)',
              transition: 'width 1.2s cubic-bezier(0.16, 1, 0.3, 1)',
            }}
          />
        </div>

        <p className="text-[0.9rem] leading-[1.75]" style={{ color: 'var(--text-secondary)' }}>
          Sustained military activity detected across {stats.clusters} clusters. Cyber intrusion pattern consistent
          with pre-conflict infrastructure probing. Escalation probability rising — T+6h window flagged by Fusion Agent.
        </p>
      </div>

      {/* ══════════════════════════════════
          PALETTE REFERENCE
      ══════════════════════════════════ */}
      <div className="aegis-card p-5">
        <p className="text-[0.55rem] font-bold tracking-[0.22em] uppercase mb-3.5" style={{ color: 'var(--text-muted)' }}>Final Palette</p>
        <div className="flex flex-wrap gap-2">
          {[
            { label: 'Emerald — live', color: '#10B981' },
            { label: 'Violet — AI', color: '#8B5CF6' },
            { label: 'Gold — emphasis', color: '#F59E0B' },
            { label: 'Red — critical', color: '#EF4444' },
            { label: 'Amber — high', color: '#F97316' },
            { label: 'White — body', color: '#DDE3F0' },
          ].map((p) => (
            <span
              key={p.label}
              className="text-[0.7rem] font-semibold px-3 py-1.5 rounded-lg"
              style={{
                color: p.color,
                background: `${p.color}14`,
                border: `1px solid ${p.color}28`,
              }}
            >
              {p.label}
            </span>
          ))}
        </div>
      </div>

    </div>
  );
};

export default HomePage;
