import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins: [react()],
  build: {
    target: 'es2020',
    rollupOptions: {output: {entryFileNames: 'app.js', chunkFileNames: '[name].js', assetFileNames: asset => asset.names?.some(name => name.endsWith('.css')) ? 'style.css' : '[name][extname]'}},
  },
  server: {proxy: {'/api': {target: 'http://127.0.0.1:8080', changeOrigin: true}}},
});
