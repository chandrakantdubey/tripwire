import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import { fixtureApi } from './api/fixtures'
import { httpApi } from './api/http'
import './index.css'
import { AppProvider } from './state'

const useFixtures =
  import.meta.env.VITE_FIXTURES === '1' || new URLSearchParams(window.location.search).get('fixtures') === '1'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AppProvider api={useFixtures ? fixtureApi : httpApi}>
      <App />
    </AppProvider>
  </StrictMode>,
)
