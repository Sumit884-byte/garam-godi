import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// VITE_API_BASE_URL comes from the shared .env in the repo root.
export default defineConfig({ plugins: [react()], envDir: '..' })
