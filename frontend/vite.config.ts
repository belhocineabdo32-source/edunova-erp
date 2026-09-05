import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// EduNova Frontend Pilot MVP — Vite config.
// The backend API base URL is provided via env (VITE_API_URL); default to the
// local backend origin. No secrets are stored here — the frontend never holds
// credentials beyond the session tokens it receives at login.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Dev proxy: avoid CORS in local development. Identity routes live under
    // /api/v1; business routers are root-mounted (app/main.py) — both are
    // proxied to the backend. Production uses a reverse proxy (nginx) per ADR-043.
    // API requests are proxied; page navigations (Accept: text/html) fall back
    // to the SPA (index.html) so client-side routes keep working in dev.
    proxy: {
      '/api': {
        target: process.env.VITE_API_URL || 'http://localhost:8000',
        changeOrigin: true,
        bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined),
      },
      // Business prefixes used by the pilot screens (root-mounted routers).
      '/students': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/groups': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/enrollments': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/lessons': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/sessions': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/attendance': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      // Reference lists used by the Groups create form (Sprint 2).
      '/subjects': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/programs': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/curricula': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/levels': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/scopes': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      // ADR-044 Phase 2 — Books Configuration (root-mounted router).
      '/book-source-books': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/book-products': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/book-packages': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/teachers': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/academic-years': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/classes': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/admission-requests': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/assessments': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/finance': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      // R-1 — Guardian HTTP surface. There is no guardians.py; the routes are
      // declared in students.py on the same root-mounted router (GET|POST
      // /guardians, GET|PUT /guardians/{id}, /guardians/{id}/students).
      '/guardians': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      // R-1 — Admission placement sub-resources. Root-mounted in admission.py:
      // /placement-tests/{id}/result and /placement-results/{id}/level-overrides
      // are top-level segments, not children of /admission-requests.
      '/placement-tests': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/placement-results': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      // R-1 — ADR-045 Document Engine (T1-T5). Each router carries its own
      // prefix and is root-mounted in app/main.py:118-123. /reports and
      // /operational-forms come from one factory (reports.py CATEGORY_PATHS)
      // and are reached by ConfigList/ConfigForm/ConfigRunner via `/api/v1/${category}`.
      '/templates': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/reports': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/operational-forms': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/documents': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/receipts': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
      '/certificates': { target: process.env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true, bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined) },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
  },
})
