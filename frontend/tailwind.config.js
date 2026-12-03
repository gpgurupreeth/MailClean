/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      // MailClean Pro Design System — Colour Tokens
      colors: {
        // Primary — Navy and Blue
        primary: {
          50:  '#eff6ff',
          100: '#dbeafe',
          200: '#bfdbfe',
          300: '#93c5fd',
          400: '#60a5fa',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
          800: '#1e40af',
          900: '#1e3a8a',
          950: '#172554',
        },
        // Dark Navy — Header and Accents
        navy: {
          800: '#1e2a4a',
          900: '#152040',
          950: '#0d1731',
        },
        // Status Colors
        status: {
          valid:       '#16a34a',  // Green-600
          invalid:     '#dc2626',  // Red-600
          duplicate:   '#6b7280',  // Gray-500
          disposable:  '#9333ea',  // Purple-600
          unknown:     '#9ca3af',  // Gray-400
          risky:       '#ea580c',  // Orange-600
        },
        // Neutral — workspace
        surface: {
          DEFAULT:  '#ffffff',
          muted:    '#f8fafc',
          border:   '#e2e8f0',
          subtle:   '#f1f5f9',
        },
      },
      
      // Typography
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      
      // Spacing
      spacing: {
        '18': '4.5rem',
        '88': '22rem',
      },
      
      // Border Radius
      borderRadius: {
        'xl': '0.75rem',
        '2xl': '1rem',
      },
      
      // Box Shadow — Subtle, professional
      boxShadow: {
        'card':  '0 1px 3px 0 rgb(0 0 0 / 0.08), 0 1px 2px -1px rgb(0 0 0 / 0.08)',
        'panel': '0 4px 6px -1px rgb(0 0 0 / 0.07), 0 2px 4px -2px rgb(0 0 0 / 0.07)',
        'modal': '0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)',
      },
    },
  },
  plugins: [],
}
