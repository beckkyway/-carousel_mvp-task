/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './components/**/*.{vue,js,ts}',
    './pages/**/*.vue',
    './app.vue'
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Manrope', 'Avenir Next', 'Segoe UI', 'sans-serif'],
        display: ['Sora', 'Manrope', 'Avenir Next', 'sans-serif']
      },
      colors: {
        ink: '#101733',
        panel: '#ffffff',
        accent: '#3950ff',
        accentSoft: '#e8ecff'
      }
    }
  },
  plugins: []
}
