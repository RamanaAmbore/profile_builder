// Tailwind theme config, loaded via <script defer src="..."> AFTER tailwindcdn.js
// (also deferred) so relative document order is real browser-enforced ordering --
// `defer` has NO effect on an inline <script> (no `src`), so this MUST be an
// external file, never an inline <script defer> block, or window.tailwind won't
// exist yet when this assignment runs.
tailwind.config = {
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Space Grotesk', 'Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        bg: {
          900: '#f8fafc',
          800: '#ffffff',
          700: '#f1f5f9',
        },
        accent: {
          cyan: '#0891b2',
          indigo: '#1d4ed8',
          violet: '#059669',
        },
      },
      animation: {
        'fade-up': 'fadeUp 0.8s ease-out forwards',
        'blob': 'blob 18s infinite',
      },
      keyframes: {
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(24px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        blob: {
          '0%,100%': { transform: 'translate(0,0) scale(1)' },
          '33%': { transform: 'translate(40px,-60px) scale(1.1)' },
          '66%': { transform: 'translate(-30px,30px) scale(0.95)' },
        },
      },
    },
  },
};
