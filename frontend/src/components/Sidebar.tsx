import { NavLink } from 'react-router-dom';
import { useTheme } from '../hooks/useTheme';

const navItems = [
  { to: '/', label: 'Live Feed', end: true },
  { to: '/heatmap', label: 'Map Intel', end: false },
  { to: '/signals', label: 'Signals', end: false },
  { to: '/focus', label: 'Focus', end: false },
  { to: '/simulation/latest', label: 'Simulation', end: false },
  { to: '/sessions', label: 'Sessions', end: false },
  { to: '/system', label: 'System', end: false },
];

const Sidebar = () => {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'UTC' });
  const { theme, toggle } = useTheme();

  return (
    <aside className="sidebar">
      {/* ═══ Brand ═══ */}
      <div className="px-7 pt-9 pb-7">
        <h1
          className="text-xl font-extrabold tracking-[0.14em] leading-none"
          style={{ color: 'var(--col-emerald)', textShadow: '0 0 20px rgba(16,185,129,0.3)' }}
        >
          AEGIS
        </h1>
        <p
          className="text-[0.58rem] tracking-[0.22em] uppercase mt-1.5"
          style={{ color: 'var(--text-muted)' }}
        >
          Intelligence System
        </p>
      </div>

      {/* ═══ Nav Divider ═══ */}
      <div className="mx-5 mb-4" style={{ height: 1, background: 'var(--border-subtle)' }} />

      {/* ═══ Navigation ═══ */}
      <nav className="flex flex-col gap-0.5 px-3 flex-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 rounded-lg text-[0.82rem] font-medium transition-all duration-150 ${
                isActive
                  ? 'text-emerald'
                  : 'hover:text-[var(--text-primary)]'
              }`
            }
            style={({ isActive }) => ({
              color: isActive ? 'var(--col-emerald)' : 'var(--text-secondary)',
              background: isActive ? 'rgba(16,185,129,0.07)' : 'transparent',
            })}
          >
            {({ isActive }) => (
              <>
                <span
                  className="w-1.5 h-1.5 rounded-full shrink-0"
                  style={{
                    background: isActive ? 'var(--col-emerald)' : 'var(--text-muted)',
                    boxShadow: isActive ? '0 0 6px rgba(16,185,129,0.6)' : 'none',
                    transition: 'all 0.2s',
                  }}
                />
                {item.label}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* ═══ Bottom Status ═══ */}
      <div className="px-7 pb-7 mt-auto">
        {/* Divider */}
        <div className="mb-4" style={{ height: 1, background: 'var(--border-subtle)' }} />

        {/* Theme Toggle */}
        <button
          onClick={toggle}
          className="w-full flex items-center gap-2.5 px-1 py-2 mb-4 rounded-lg text-[0.75rem] font-medium transition-all duration-200"
          style={{
            color: 'var(--text-secondary)',
            background: 'transparent',
            border: 'none',
            cursor: 'pointer',
          }}
          onMouseEnter={e => (e.currentTarget.style.color = 'var(--text-primary)')}
          onMouseLeave={e => (e.currentTarget.style.color = 'var(--text-secondary)')}
        >
          <span style={{ fontSize: '1rem', lineHeight: 1 }}>
            {theme === 'dark' ? '☀️' : '🌙'}
          </span>
          {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
        </button>

        <div className="flex items-center gap-2 mb-1">
          <div
            className="w-2 h-2 rounded-full"
            style={{
              background: 'var(--col-emerald)',
              animation: 'pulse-glow-emerald 2s ease-in-out infinite',
            }}
          />
          <span className="text-[0.65rem] font-bold tracking-[0.14em] uppercase" style={{ color: 'var(--col-emerald)' }}>
            Active
          </span>
        </div>
        <p className="text-[0.6rem] mb-4" style={{ color: 'var(--text-muted)' }}>
          Updated {timeStr} UTC
        </p>

        {/* Bar chart — emerald → amber → red gradient */}
        <div className="flex items-end gap-[4px] h-6">
          {[4, 6, 3, 7, 5, 8, 6, 4, 7].map((h, i) => {
            const colors = [
              '#10B981', '#10B981', '#10B981',
              '#F59E0B', '#F59E0B',
              '#F97316', '#EF4444', '#EF4444', '#EF4444',
            ];
            return (
              <div
                key={i}
                style={{
                  width: 5,
                  height: h * 3,
                  background: colors[i],
                  opacity: 0.55 + i * 0.05,
                  borderRadius: 2,
                }}
              />
            );
          })}
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
