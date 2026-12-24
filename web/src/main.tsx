import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { App } from './App'
import { rememberSource } from './lib/source'
import './styles.css'

const root = document.getElementById('root')
if (!root) throw new Error('#root is missing from index.html')

// Once, before anything renders: the tag is in the URL only until the first navigation.
rememberSource(window.location.search)

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
