/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Pretendard Variable', 'Pretendard', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
      },
      colors: {
        background: '#F8F9FA',
        surface: '#FFFFFF',
        primary: { DEFAULT: '#2563EB', light: '#DBEAFE', dark: '#1D4ED8' },
        auction:  { DEFAULT: '#EF4444', light: '#FEE2E2' },
        onbid:    { DEFAULT: '#F97316', light: '#FFEDD5' },
        naver:    { DEFAULT: '#22C55E', light: '#DCFCE7' },
        border:   '#E5E7EB',
        textPrimary:   '#111827',
        textSecondary: '#6B7280',
      },
      borderRadius: { xl: '12px', '2xl': '16px' },
      boxShadow: {
        card: '0 1px 3px 0 rgb(0 0 0 / .06), 0 1px 2px -1px rgb(0 0 0 / .06)',
        'card-hover': '0 4px 12px 0 rgb(0 0 0 / .10)',
      },
      animation: {
        'fade-in': 'fadeIn .2s ease-out',
        'slide-up': 'slideUp .25s ease-out',
      },
      keyframes: {
        fadeIn:  { from: { opacity: '0' },                    to: { opacity: '1' } },
        slideUp: { from: { transform: 'translateY(8px)', opacity: '0' }, to: { transform: 'translateY(0)', opacity: '1' } },
      },
    },
  },
  plugins: [],
}
