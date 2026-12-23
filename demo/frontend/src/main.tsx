import { StrictMode } from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { keepUpWithTranslation } from './translated.ts'

const container = document.getElementById('root')!
const app = (
  <StrictMode>
    <App pathname={window.location.pathname} />
  </StrictMode>
)

// Before React touches the page, so that a translated page keeps working.
keepUpWithTranslation(container)

// A production build arrives with the first render already in the HTML (see
// prerender.js); the dev server sends an empty root.
if (container.hasChildNodes()) hydrateRoot(container, app)
else createRoot(container).render(app)
