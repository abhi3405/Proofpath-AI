import { useState, useEffect } from 'react'
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom'
import { LayoutDashboard, Bot, FileText, Github, Briefcase, Mic, Sparkles, LineChart, FolderOpen, FilePlus, Presentation, Table2, FileDigit, Repeat, User, Coins, Tag, Receipt, Settings, LifeBuoy, Shield, Menu, LogOut, Layers } from 'lucide-react'
import { api, auth, post } from '../services/api'
import Signature, { Logo } from './Signature'
import SupportChat from './SupportChat'

const NAV = [
  ['MAIN', [['/dashboard', 'Dashboard', LayoutDashboard], ['/assistant', 'AI Career Assistant', Bot], ['/resume', 'Resume Intelligence', FileText], ['/github', 'GitHub Analyzer', Github], ['/jobs', 'Job Matcher', Briefcase], ['/interview', 'Mock Interview', Mic], ['/skills', 'Skill Intelligence', Sparkles], ['/analytics', 'Career Analytics', LineChart]]],
  ['WORKSPACE (FREE)', [['/studio', 'ProofPath Studio', Layers], ['/studio/docs', 'My Documents', FolderOpen], ['/studio/new', 'Create Document', FilePlus], ['/studio/presentations', 'Presentations', Presentation], ['/studio/spreadsheets', 'Spreadsheets', Table2], ['/studio/pdf', 'PDF Tools', FileDigit], ['/studio/merge', 'Merge & Compress', Layers], ['/studio/convert', 'File Converter', Repeat]]],
  ['ACCOUNT', [['/profile', 'My Profile', User], ['/credits', 'My AI Credits', Coins], ['/pricing', 'Pricing & Plans', Tag], ['/payments', 'Payment History', Receipt], ['/settings', 'Settings', Settings], ['/help', 'Help & Support', LifeBuoy]]],
] as any[]

export default function Layout() {
  const [open, setOpen] = useState(false); const [me, setMe] = useState<any>(null); const [sent, setSent] = useState(''); const nav = useNavigate()
  useEffect(() => { api('/users/me').then(setMe).catch(() => nav('/login')) }, [])
  if (!auth.has()) { nav('/login'); return null }
  const logout = async () => { try { await post('/auth/logout', { refresh_token: localStorage.getItem('pp_r') }) } catch {} auth.clear(); nav('/') }
  const sections = [...NAV, ...(me?.role === 'admin' ? [['ADMIN', [['/admin', 'Admin Dashboard', Shield]]]] : [])]
  return (
    <div className="app">
      <header className="top"><button className="btn sm" aria-label="Open menu" onClick={() => setOpen(true)}><Menu size={18} /></button><Link to="/dashboard" className="row"><Logo size={24} /><b>ProofPath AI</b></Link><span /></header>
      <aside className={'side' + (open ? ' open' : '')} onClick={() => setOpen(false)}>
        <div className="brand"><Logo /><div>ProofPath AI<small>Your Skills. Your Evidence. Your Future.</small></div></div>
        <nav className="nav" aria-label="Main">
          {sections.map(([h, items]: any) => <div key={h}><div className="nav-h">{h}</div>{items.map(([to, label, Icon]: any) => <NavLink key={to} to={to} end={to === '/studio' || to === '/dashboard'} className={({ isActive }) => (isActive ? 'active' : '')}><Icon size={17} />{label}</NavLink>)}</div>)}
        </nav>
        <div style={{ marginTop: 'auto', paddingTop: '1rem' }} className="stack">
          <button className="btn sm" onClick={logout}><LogOut size={14} /> Log out</button>
          <Signature small />
        </div>
      </aside>
      <main className="main">
        {me && !me.verified && <div className="verify-bar" role="status">Please verify your email address. <button className="btn sm" onClick={async () => { try { const r = await post('/auth/resend-verification'); setSent(r.delivered ? 'Verification email sent. Check your inbox.' : 'The email service is not set up on this server yet. Please contact the site owner.') } catch (e: any) { setSent(e.message) } }}>Resend email</button> {sent && <span className="small">{sent}</span>}</div>}
        <Outlet context={{ me, setMe }} /></main>
      <SupportChat />
      <nav className="bottom" aria-label="Quick">
        {[['/dashboard', 'Home', LayoutDashboard], ['/resume', 'Resume', FileText], ['/studio', 'Studio', Layers], ['/interview', 'Interview', Mic], ['/credits', 'Credits', Coins]].map(([to, l, I]: any) => <NavLink key={to} to={to} className={({ isActive }) => (isActive ? 'active' : '')}><I size={20} />{l}</NavLink>)}
      </nav>
    </div>
  )
}
