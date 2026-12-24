import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { App } from './App'
import { rememberSource } from './lib/source'
import { loadTelegram } from './lib/telegram'
import './styles.css'

// Once, before anything renders: the tag is in the URL only until the first navigation.
rememberSource(window.location.search)

async function start(): Promise<void> {
  const root = document.getElementById('root')
  if (!root) throw new Error('#root is missing from index.html')
  await loadTelegram()
  createRoot(root).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
}

void start()
