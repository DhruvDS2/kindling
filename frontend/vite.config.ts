import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The UI lives on 4200 and the API on 8200 (src/api.ts). strictPort: fail instead of drifting to
// another port. `--port` on the command line still overrides (make demo UI_PORT=...).
const ui = { port: 4200, strictPort: true }

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: ui,
  preview: ui,
})
