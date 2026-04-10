/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        base: 'var(--bg-base)',
        surface: 'var(--bg-surface)',
        sidebar: 'var(--bg-sidebar)',
        elevated: 'var(--bg-elevated)',
        card: 'var(--bg-card)',
        emerald: 'var(--col-emerald)',
        violet: 'var(--col-violet)',
        violetLight: 'var(--col-violet-light)',
        gold: 'var(--col-gold)',
        amber: 'var(--col-amber)',
        critical: 'var(--col-critical)',
        criticalDim: 'var(--col-critical-dim)',
        high: 'var(--col-high)',
        highDim: 'var(--col-high-dim)',
        muted: 'var(--text-muted)',
      },
      textColor: {
        primary: 'var(--text-primary)',
        secondary: 'var(--text-secondary)',
        muted: 'var(--text-muted)',
      },
      borderColor: {
        subtle: 'var(--border-subtle)',
        default: 'var(--border-default)',
        strong: 'var(--border-strong)',
      },
      backgroundImage: {
        gradientCard: 'var(--gradient-card)',
        gradientAccent: 'var(--gradient-accent)',
        gradientMain: 'var(--bg-gradient)',
        gradientConfidence: 'var(--gradient-confidence)',
        gradientSidebar: 'var(--gradient-sidebar)',
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
