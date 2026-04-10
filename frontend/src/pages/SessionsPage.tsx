import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Archive, ArrowRight, Activity, Clock, Trash2, ShieldAlert } from 'lucide-react';
import { API_BASE } from '../config';

const SessionsPage = () => {
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchSessions();
  }, []);

  const fetchSessions = () => {
    setLoading(true);
    fetch(`${API_BASE}/sessions`)
      .then(res => res.json())
      .then(data => {
        setSessions(data.sessions || []);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this session?')) return;
    try {
      await fetch(`${API_BASE}/sessions/${id}`, { method: 'DELETE' });
      setSessions(prev => prev.filter(s => s.session_id !== id));
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center animate-fade-in">
        <Activity className="w-8 h-8 text-violetLight animate-pulse" />
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 space-y-8 animate-fade-in pb-32">
      <header className="border-b border-subtle pb-5 pt-4">
        <div className="flex items-center space-x-3 mb-2">
          <Archive className="w-8 h-8 text-violet drop-shadow-sm" />
          <div>
            <h1 className="text-3xl font-light tracking-wide text-primary">Intelligence Sessions</h1>
            <p className="text-sm text-secondary tracking-wide flex items-center gap-2 mt-1">
              Historical analytical threat modeling loops
            </p>
          </div>
        </div>
      </header>

      {sessions.length === 0 ? (
        <div className="text-center py-20 text-secondary border border-dashed border-subtle rounded-lg flex flex-col items-center">
           <ShieldAlert className="w-8 h-8 text-secondary/50 mb-3" />
           <p>No historical sessions available.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {sessions.map(session => (
            <div 
              key={session.session_id} 
              onClick={() => navigate(`/analysis/${session.session_id}`)}
              className="bg-surface border border-default p-5 rounded-lg hover:border-violet/40 hover:bg-elevated cursor-pointer transition-all shadow-lg flex flex-col group relative overflow-hidden"
            >
               <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
                  <Archive className="w-16 h-16 text-violetLight" />
               </div>
               
               <div className="flex justify-between items-start mb-4">
                  <span className="text-[10px] uppercase font-bold tracking-widest text-violetLight bg-violet/10 px-2 py-0.5 rounded border border-violet/20">
                     Session {session.session_id.substring(0, 8)}
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-secondary flex items-center gap-1 uppercase tracking-widest">
                       <Clock className="w-3 h-3" /> 
                       {new Date(session.created_at).toLocaleDateString()}
                    </span>
                    <button 
                       onClick={(e) => handleDelete(e, session.session_id)}
                       className="text-secondary/50 hover:text-critical transition-colors"
                    >
                       <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
               </div>
               
               <p className="text-[0.95rem] text-primary font-light leading-relaxed mb-6 line-clamp-3 relative z-10">
                  {session.context_data?.summary || 'No overview summary generated yet.'}
               </p>

               <div className="mt-auto pt-4 border-t border-subtle/50 flex align-center justify-between z-10">
                  <span className="text-[10px] uppercase tracking-wider text-secondary">
                      Active: {new Date(session.last_active).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'})}
                  </span>
                  <div className="text-violetLight flex items-center gap-1 text-[0.8rem] font-semibold opacity-60 group-hover:opacity-100 transition-opacity uppercase tracking-widest">
                    View Thread <ArrowRight className="w-3 h-3 group-hover:translate-x-1 transition-transform" />
                  </div>
               </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default SessionsPage;
