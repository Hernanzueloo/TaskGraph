import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    watch: { usePolling: true }, // Le he puesto que revise los archivos periódicamente porque uso /mnt/c y no llegan los avisos de cambios desde Windows
  },
})
