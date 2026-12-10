import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './styles.css'

if (localStorage.getItem('bisonwords.cb') === '1') document.documentElement.classList.add('cb')

async function boot() {
  // Pick up server-side settings (Firebase web config) before auth loads.
  try {
    const res = await fetch('/api/config/')
    if (res.ok) window.__BISONWORDS_CONFIG__ = await res.json()
  } catch {
    // Server unreachable: the app still loads and shows its own error messages.
  }
  const [{ default: App }, { AuthProvider }, { ToastProvider }] = await Promise.all([
    import('./App'),
    import('./lib/auth'),
    import('./components/Toast'),
  ])
  createRoot(document.getElementById('root')).render(
    <StrictMode>
      <BrowserRouter>
        <AuthProvider>
          <ToastProvider>
            <App />
          </ToastProvider>
        </AuthProvider>
      </BrowserRouter>
    </StrictMode>,
  )
}

boot()
