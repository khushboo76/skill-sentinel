/** Colors are CSS variables (see index.css) so the theme switch needs no class juggling. */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        bg: 'var(--bg)', panel: 'var(--panel)', raised: 'var(--raised)', line: 'var(--line)',
        ink: 'var(--text)', dim: 'var(--dim)', faint: 'var(--faint)',
        accent: 'var(--accent)', 'on-accent': 'var(--on-accent)',
        ok: 'var(--ok)', up: 'var(--up)', warn: 'var(--warn)', bad: 'var(--bad)', dead: 'var(--dead)',
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      keyframes: { slide: { from: { transform: 'translateX(24px)', opacity: 0 }, to: { transform: 'none', opacity: 1 } } },
      animation: { slide: 'slide .16s ease-out' },
    },
  },
};
