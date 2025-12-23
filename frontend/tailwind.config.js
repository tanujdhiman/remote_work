/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
    // We can leave this line, it won't cause an error, but it's now inactive
    // "./node_modules/@clasing/ui/dist/index.umd.js",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
