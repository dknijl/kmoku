import { cpSync, existsSync } from 'node:fs'
import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'

export default defineConfig({
  define: {
    'import.meta.env.VITE_HAS_NIJL': JSON.stringify(
      existsSync('public/assets/nijl/index.json') ? '1' : '0',
    ),
  },
  plugins: [
    svelte(),
    {
      name: 'pdf-assets',
      apply: 'build',
      writeBundle({ dir: output }) {
        for (const dir of ['wasm', 'cmaps'])
          cpSync('node_modules/pdfjs-dist/' + dir, output + '/' + dir, { recursive: true })
      },
    },
  ],
  server: { proxy: { '/api': 'http://127.0.0.1:8765' } },
})
