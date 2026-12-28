import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import { initializeTab } from './services/tabSession.js'
import './styles/tailwind.pcss'

initializeTab().then(() => {
  ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
  )
})

window.addEventListener('pageshow', event => {
  if (event.persisted) window.location.reload()
})
