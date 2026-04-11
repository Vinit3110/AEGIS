import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Layers, Activity, Maximize, X } from 'lucide-react';
import { API_BASE } from '../config';

// --- CUSTOM HEATMAP LAYER INTEGRATION ---
const HeatmapOverlay = ({ points, showLayer }: { points: any[], showLayer: boolean }) => {
  const map = useMap();

  useEffect(() => {
    if (!map || !showLayer || points.length === 0) return;

    let heatLayer: any = null;
    let cancelled = false;

    // Dynamic import ensures leaflet.heat attaches to L at runtime
    import('leaflet.heat').then(() => {
      if (cancelled) return; // Guard against unmount during pending import

      const heatData = points
        .map(p => {
          const lat = Number(p.lat);
          const lng = Number(p.lon);
          const intensity = Number(p.intensity);
          if (isNaN(lat) || isNaN(lng)) return null;
          return [lat, lng, isNaN(intensity) ? 0.5 : intensity];
        })
        .filter(Boolean);

      heatLayer = (L as any).heatLayer(heatData, {
        radius: 50,
        blur: 30,
        maxZoom: 10,
        minOpacity: 0.4,
        gradient: {
          0.0: 'rgba(139, 92, 246, 0.3)',
          0.3: 'rgba(139, 92, 246, 0.6)',
          0.6: 'rgba(245, 158, 11, 0.8)',
          1.0: 'rgba(239, 68, 68, 1.0)'
        }
      });

      heatLayer.addTo(map);
    }).catch(err => {
      console.error('[Heatmap] Failed to load leaflet.heat:', err);
    });

    return () => {
      cancelled = true;
      if (heatLayer && map.hasLayer(heatLayer)) {
        map.removeLayer(heatLayer);
      }
    };
  }, [map, points, showLayer]);

  return null;
};

// --- MOCK DATA REMOVED ---

const HeatmapPage = () => {
  const navigate = useNavigate();
  const [points, setPoints] = useState<any[]>([]);
  const [showHeat, setShowHeat] = useState(true);
  const [selectedPoint, setSelectedPoint] = useState<any | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/heatmap`)
      .then(res => res.json())
      .then(data => {
        setPoints(Array.isArray(data) ? data : []);
      })
      .catch(err => {
        console.error('Failed to fetch heatmap:', err);
      });
  }, []);

  return (
    <div className="relative w-full h-screen overflow-hidden bg-base">
      
      {/* MAP CONTAINER */}
      <MapContainer 
        center={[30, 0]} 
        zoom={3} 
        className="w-full h-full z-0"
        zoomControl={false}
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>'
        />
        
        <HeatmapOverlay points={points} showLayer={showHeat} />

        {/* Interactive nodes over the heatmap to catch hover/clicks */}
        {points.map((p, i) => (
          <CircleMarker 
            key={i} 
            center={[p.lat, p.lon]} 
            radius={15} 
            pathOptions={{ color: 'transparent', fillColor: 'transparent' }} // Invisible, just for interaction
            eventHandlers={{
              click: () => setSelectedPoint(p)
            }}
          >
            <Tooltip direction="top" offset={[0, -10]} opacity={1} className="custom-leaflet-tooltip">
              <div className="bg-elevated border border-default p-3 rounded-lg shadow-xl !text-primary min-w-[200px] -m-2 backdrop-blur-md">
                <span className="text-[10px] uppercase font-bold text-violetLight tracking-wider mb-1 block">Active Zone</span>
                <p className="text-sm font-medium mb-2">{p.top_event}</p>
                <span className="text-xs text-secondary bg-surface px-2 py-1 rounded inline-block">{p.count} Signals</span>
              </div>
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>

      {/* TOP OVERLAY HEADER */}
      <div className="absolute top-0 left-0 right-0 p-6 z-[100] pointer-events-none">
        <div className="max-w-7xl mx-auto flex justify-between items-start pointer-events-auto">
          
          <div className="bg-surface/80 backdrop-blur-xl border border-subtle p-4 rounded-xl shadow-lg flex items-center gap-4">
            <div className="w-10 h-10 rounded-lg bg-base border border-subtle flex items-center justify-center">
              <Activity className="w-5 h-5 text-emerald shrink-0" />
            </div>
            <div>
              <h1 className="text-lg font-medium text-primary tracking-wide">Global Heatmap</h1>
              <p className="text-[10px] text-secondary tracking-widest uppercase">Geospatial Distribution of Active Signals</p>
            </div>
          </div>

          <div className="bg-surface/80 backdrop-blur-xl border border-subtle p-2 rounded-xl shadow-lg flex gap-2">
            <button 
              onClick={() => setShowHeat(!showHeat)}
              className={`px-4 py-2 text-xs font-medium rounded-lg transition-all flex items-center gap-2 ${showHeat ? 'bg-violet/20 text-violetLight border border-violet/30' : 'bg-base text-secondary border border-subtle hover:text-primary'}`}
            >
              <Layers className="w-3 h-3" /> {showHeat ? 'Heat Layer On' : 'Heat Layer Off'}
            </button>
            <button 
               onClick={() => navigate('/')}
               className="px-4 py-2 text-xs font-medium rounded-lg bg-base text-secondary border border-subtle hover:text-primary hover:bg-elevated transition-colors"
            >
              Exit to Dashboard
            </button>
          </div>
        </div>
      </div>

      {/* SIDE PANEL (ON CLICK) */}
      <div className={`absolute top-0 right-0 h-full w-[400px] bg-surface/95 backdrop-blur-2xl border-l border-subtle z-[200] shadow-[0_0_50px_rgba(0,0,0,0.8)] transition-transform duration-500 ease-out ${selectedPoint ? 'translate-x-0' : 'translate-x-full'}`}>
        {selectedPoint && (
          <div className="h-full flex flex-col pt-8 pb-6 px-6">
            <div className="flex justify-between items-start mb-8">
              <div>
                <span className="text-[10px] uppercase font-bold tracking-widest text-gold bg-gold/10 px-2 py-1 rounded inline-block mb-3 border border-gold/20">Selected Region</span>
                <h2 className="text-xl font-light text-primary break-words pr-4">{selectedPoint.top_event}</h2>
              </div>
              <button 
                onClick={() => setSelectedPoint(null)}
                className="p-2 rounded-lg bg-base border border-subtle text-secondary hover:text-primary hover:bg-elevated transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-4 mb-8">
              <div className="bg-base border border-subtle p-4 rounded-lg">
                <span className="text-[10px] text-secondary uppercase tracking-widest mb-1 block">Avg Intensity</span>
                <span className="text-xl text-primary font-light">{selectedPoint.intensity.toFixed(2)}</span>
              </div>
              <div className="bg-base border border-subtle p-4 rounded-lg">
                <span className="text-[10px] text-secondary uppercase tracking-widest mb-1 block">Clustered Signals</span>
                <span className="text-xl text-emerald font-light">{selectedPoint.count}</span>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto pr-2 custom-scrollbar space-y-4">
               <h3 className="text-xs tracking-widest uppercase text-violetLight border-b border-subtle pb-2 mb-4">Signal Telemetry (Mock)</h3>
               {[...Array(selectedPoint.count)].map((_, i) => (
                 <div key={i} className="p-4 bg-base border border-subtle rounded-lg flex flex-col gap-2">
                    <span className="text-[10px] bg-surface text-secondary px-2 py-0.5 rounded w-max border border-default uppercase">Log Entry</span>
                    <p className="text-sm text-primary font-light line-clamp-2">Automated system warning correlated against primary and secondary intelligence pipelines marking critical infrastructure anomaly.</p>
                 </div>
               ))}
            </div>
            
            <div className="pt-6 mt-4 border-t border-subtle">
              <button 
                onClick={() => navigate('/signals')}
                className="w-full py-3 text-sm font-medium border border-violet/30 text-violetLight rounded-lg hover:bg-violet/10 transition-colors flex items-center justify-center gap-2"
              >
                <Maximize className="w-4 h-4" /> Expand in Signal Feed
              </button>
            </div>
          </div>
        )}
      </div>

    </div>
  );
};

export default HeatmapPage;
