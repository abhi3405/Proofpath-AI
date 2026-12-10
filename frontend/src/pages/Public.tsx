import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { FileText, Github, Briefcase, Mic, Sparkles, Bot, Layers, Check } from 'lucide-react'
import { api, post, auth } from '../services/api'
import { ErrorBox, useAsync } from '../components/ui'
import Signature, { Logo } from '../components/Signature'

export function Landing() {
  const { data } = useAsync(() => api('/credits/plans'), [])
  const F = [[FileText, 'Resume Intelligence', 'Upload a PDF/DOCX and get an explainable score, detected skills, gaps and fixes.'], [Github, 'GitHub Analyzer', 'Evidence of your skills from real public repositories, using the official GitHub API.'], [Briefcase, 'Job Matcher', 'Compare your resume to any job description and get a transparent fit score and roadmap.'], [Mic, 'Mock Interviewer', 'Practise by category and difficulty with per-answer feedback and a final report.'], [Sparkles, 'Skill Intelligence', 'Track detected skills, gaps and learning progress over time.'], [Bot, 'Career Assistant', 'Chat with an assistant that only sees your own stored career data.']]
  const FAQ = [['Is ProofPath Studio really free?', 'Yes. Creating, editing, converting and downloading documents never uses credits, has no watermark and needs no subscription.'], ['Do scores guarantee a job?', 'No. Scores summarise specific, visible criteria. They never predict ATS results or hiring.'], ['Do AI features work without an API key?', 'Rule-based features work. Generative AI features need the site owner to configure a provider.']]
  return (<div>
    <div className="nav-top"><div className="row"><Logo /><b>ProofPath AI</b></div><div className="row"><Link className="btn" to="/login">Log in</Link><Link className="btn primary" to="/register">Get started free</Link></div></div>
    <section className="hero"><span className="pill">Career intelligence + a free document studio</span><h1>Your Skills. <span className="grad">Your Evidence.</span> Your Future.</h1>
      <p className="muted" style={{ maxWidth: 640, margin: '0 auto 1.4rem' }}>ProofPath AI turns your resume and projects into verifiable evidence of what you can do, then shows exactly what to improve next.</p>
      <div className="row" style={{ justifyContent: 'center' }}><Link className="btn primary" to="/register">Create free account</Link><a className="btn" href="#studio">Explore Studio</a></div>
      <div style={{ marginTop: '2rem' }}><Signature /></div></section>
    <div className="wrap"><section className="s"><h2>Career Intelligence</h2><div className="grid g3">{F.map(([I, t, d]: any) => <div className="card" key={t}><I size={22} color="#7c83ff" /><h3 style={{ marginTop: '.6rem' }}>{t}</h3><p className="muted small">{d}</p></div>)}</div></section>
      <section className="s" id="studio"><div className="card"><div className="row"><Layers color="#38bdf8" /><h2 style={{ margin: 0 }}>ProofPath Studio: free forever</h2></div><p className="muted">Word, PowerPoint, Excel and PDF tools in your browser. No credits, no watermark, no paywall. Conversions use self-hosted open-source tools.</p><div className="row">{['DOCX editor', 'PPTX maker', 'XLSX workspace', 'PDF tools', 'Converter', '11 templates'].map(x => <span className="pill ok" key={x}><Check size={11} /> {x}</span>)}</div></div></section>
      <section className="s"><h2>Pricing</h2><div className="grid g3">{(data?.plans || []).map((p: any) => <div className="card" key={p.id}><h3>{p.name}</h3><div className="stat">{p.price_inr ? '₹' + p.price_inr : 'Free'}{p.price_inr ? <span className="muted small"> {p.kind === 'subscription' ? '/ 30 days' : 'one-time'}</span> : null}</div><ul className="small muted" style={{ paddingLeft: '1.1rem' }}>{p.features.map((f: string) => <li key={f}>{f}</li>)}</ul></div>)}</div><p className="muted small">Prices are configurable by the site administrator.</p></section>
      <section className="s"><h2>FAQ</h2><div className="stack">{FAQ.map(([q, a]) => <details className="card" key={q}><summary><b>{q}</b></summary><p className="muted">{a}</p></details>)}</div></section></div>
    <footer className="f"><div className="row"><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/contact">Contact</Link></div><Signature /><span className="muted small">© ProofPath AI · Your Skills. Your Evidence. Your Future.</span></footer></div>)
}

function Shell({ title, children }: any) { return <div className="auth"><div className="stack" style={{ width: 'min(420px,100%)' }}><Link to="/" className="row" style={{ justifyContent: 'center' }}><Logo /><b>ProofPath AI</b></Link><div className="card stack"><h2>{title}</h2>{children}</div><div style={{ textAlign: 'center' }}><Signature small /></div></div></div> }

export function Login() {
  const nav = useNavigate(); const [f, setF] = useState({ email: '', password: '' }); const [err, setErr] = useState<any>(); const [busy, setBusy] = useState(false)
  const go = async (e: any) => { e.preventDefault(); setBusy(true); try { const d = await post('/auth/login', f); auth.set(d.access_token, d.refresh_token); nav('/dashboard') } catch (x) { setErr(x) } setBusy(false) }
  return <Shell title="Welcome back"><form className="stack" onSubmit={go}><ErrorBox e={err} /><label>Email<input type="email" required value={f.email} onChange={e => setF({ ...f, email: e.target.value })} autoComplete="email" /></label><label>Password<input type="password" required value={f.password} onChange={e => setF({ ...f, password: e.target.value })} autoComplete="current-password" /></label><button className="btn primary" disabled={busy}>Log in</button></form><div className="row spread small"><Link to="/forgot">Forgot password?</Link><Link to="/register">Create account</Link></div></Shell>
}
export function Register() {
  const nav = useNavigate(); const [f, setF] = useState({ name: '', email: '', password: '' }); const [err, setErr] = useState<any>(); const [busy, setBusy] = useState(false)
  const go = async (e: any) => { e.preventDefault(); setBusy(true); try { const d = await post('/auth/register', f); auth.set(d.access_token, d.refresh_token); nav('/dashboard') } catch (x) { setErr(x) } setBusy(false) }
  return <Shell title="Create your account"><form className="stack" onSubmit={go}><ErrorBox e={err} /><label>Name<input required value={f.name} onChange={e => setF({ ...f, name: e.target.value })} /></label><label>Email<input type="email" required value={f.email} onChange={e => setF({ ...f, email: e.target.value })} /></label><label>Password (8+ characters)<input type="password" minLength={8} required value={f.password} onChange={e => setF({ ...f, password: e.target.value })} autoComplete="new-password" /></label><button className="btn primary" disabled={busy}>Sign up free</button></form><p className="small muted">You get starting AI credits. ProofPath Studio is always free.</p></Shell>
}
export function Forgot() {
  const [email, setEmail] = useState(''); const [msg, setMsg] = useState(''); const [err, setErr] = useState<any>()
  return <Shell title="Reset password"><form className="stack" onSubmit={async e => { e.preventDefault(); try { setMsg((await post('/auth/forgot-password', { email })).message) } catch (x) { setErr(x) } }}><ErrorBox e={err} />{msg && <div className="alert ok">{msg}</div>}<input type="email" required placeholder="you@example.com" value={email} onChange={e => setEmail(e.target.value)} /><button className="btn primary">Send reset link</button></form></Shell>
}
export function Reset() {
  const [q] = useSearchParams(); const nav = useNavigate(); const [pw, setPw] = useState(''); const [err, setErr] = useState<any>()
  return <Shell title="Choose a new password"><form className="stack" onSubmit={async e => { e.preventDefault(); try { await post('/auth/reset-password', { token: q.get('token'), password: pw }); nav('/login') } catch (x) { setErr(x) } }}><ErrorBox e={err} /><input type="password" minLength={8} required value={pw} onChange={e => setPw(e.target.value)} /><button className="btn primary">Update password</button></form></Shell>
}
export function Verify() {
  const [q] = useSearchParams(); const { data, error, loading } = useAsync(() => post('/auth/verify-email', { token: q.get('token') }), [])
  return <Shell title="Email verification">{loading ? <p>Verifying...</p> : error ? <ErrorBox e={error} /> : <div className="alert ok">Email verified. <Link to="/dashboard">Continue</Link></div>}</Shell>
}
export function Legal({ kind }: { kind: string }) {
  const T: any = {
    privacy: ['Privacy Policy', 'We store the account details, documents and analysis results you create so the product can work for you. Your data is only accessible to your account. You can export or permanently delete your data in Settings. Payment card data is handled by Razorpay/Stripe and never stored here. This is a template; the site owner must review it with a legal professional before launch.'],
    terms: ['Terms of Service', 'ProofPath AI provides career-preparation tools. Scores and suggestions are informational and do not guarantee employment, ATS ranking or exam results. ProofPath Studio tools are free. AI features consume credits as shown in the app. This is a template; the site owner must adapt it with legal advice.'],
    contact: ['Contact', 'Site owner contact details go here. Configure them in your deployment. Built by Abhinn, India.'] }
  return <div className="wrap" style={{ padding: '2rem 1rem' }}><Link to="/">&larr; Home</Link><h1>{T[kind][0]}</h1><p className="muted">{T[kind][1]}</p><Signature /></div>
}
