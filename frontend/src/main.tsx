import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { ToastProvider } from './components/ui'
import './styles/app.css'

const t = localStorage.getItem('pp_theme'); if (t) document.documentElement.dataset.theme = t
console.log('%cProofPath AI', 'font:800 22px system-ui;color:#7c83ff')
console.log('%c🇮🇳 Developed and integrated in India by Abhinn', 'font:600 13px system-ui;color:#ff9933;background:#0b1020;padding:4px 8px;border-left:4px solid #138808')

class Boundary extends React.Component<any, { err: any }> {
  state = { err: null as any }
  static getDerivedStateFromError(err: any) { return { err } }
  render() { return this.state.err ? <div className="auth"><div className="card"><h2>Something broke</h2><p className="muted">{String(this.state.err.message)}</p><button className="btn primary" onClick={() => location.reload()}>Reload</button></div></div> : this.props.children }
}
if ('serviceWorker' in navigator) window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}))
createRoot(document.getElementById('root')!).render(<Boundary><BrowserRouter><ToastProvider><App /></ToastProvider></BrowserRouter></Boundary>)
