import { useState } from 'react'
import { Link, useOutletContext, useNavigate } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid } from 'recharts'
import { api, post, patch, del, download, auth } from '../services/api'
import { useAsync, Skeleton, Empty, ErrorBox, Score, Tabs, Confirm, useToast } from '../components/ui'
import Signature from '../components/Signature'

const fmt = (d: string) => new Date(d + 'Z').toLocaleDateString()

export function Dashboard() {
  const { data: d, loading, error } = useAsync(() => api('/dashboard'), [])
  if (loading) return <Skeleton n={6} />; if (error) return <ErrorBox e={error} />
  return <div className="stack">
    <div className="row spread"><div><h1>Welcome back, {d.user.name}</h1><p className="muted">Everything below is calculated from your stored activity.</p></div><span className="row"><button className="btn sm" onClick={() => download('/career/report', 'career-evidence-report.pdf').catch((e: any) => window.alert(e.message))}>Career Evidence Report (PDF)</button><Signature small /></span></div>
    {!d.ai_configured && <div className="alert warn">AI provider not configured on this server. Rule-based analysis and the free Studio work; generative AI features show a setup message.</div>}
    {d.checklist && d.checklist.some((c: any) => !c.done) && <div className="card stack"><div className="row spread"><h2 style={{ margin: 0 }}>Get started</h2><span className="muted small">{d.checklist.filter((c: any) => c.done).length}/{d.checklist.length} done</span></div><Score value={Math.round(d.checklist.filter((c: any) => c.done).length / d.checklist.length * 100)} />{d.checklist.map((c: any) => <div key={c.key} className="row spread"><span>{c.done ? '✓' : '○'} {c.label}</span>{!c.done && c.to && <Link className="btn sm" to={c.to}>Start</Link>}</div>)}</div>}
    <div className="grid g4">
      <div className="card"><span className="muted small">Career readiness</span><div className="stat">{d.readiness.score}<span className="muted small">/100</span></div></div>
      <div className="card"><span className="muted small">AI credits</span><div className="stat">{d.credits.balance}</div><span className="muted small">{d.credits.used_this_month} used this month</span></div>
      <div className="card"><span className="muted small">Latest resume</span><div className="stat">{d.resume ? d.resume.score : '-'}</div><span className="muted small">{d.resume?.filename || 'none uploaded'}</span></div>
      <div className="card"><span className="muted small">Studio documents</span><div className="stat">{d.studio.documents}</div><Link to="/studio" className="small">Open Studio (free)</Link></div></div>
    <div className="grid g2">
      <div className="card stack"><h2>Readiness breakdown</h2>{d.readiness.components.map((c: any) => <div key={c.component}><Score value={c.value} label={`${c.component} (weight ${c.weight}%) · ${c.basis}`} /></div>)}<p className="small muted">{d.readiness.disclaimer}</p></div>
      <div className="card"><h2>Skills by category</h2>{d.skills_by_category.length ? <ResponsiveContainer width="100%" height={230}><BarChart data={d.skills_by_category}><XAxis dataKey="category" tick={false} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#7c83ff" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer> : <Empty title="No skills yet" hint="Upload a resume to detect skills."><Link className="btn primary" to="/resume">Analyze resume</Link></Empty>}</div>
      <div className="card"><h2>Interview performance</h2>{d.interviews.length ? <ResponsiveContainer width="100%" height={200}><LineChart data={[...d.interviews].reverse()}><CartesianGrid stroke="#252f57" /><XAxis dataKey="category" tick={false} /><YAxis domain={[0, 100]} /><Tooltip /><Line dataKey="score" stroke="#38bdf8" strokeWidth={2} /></LineChart></ResponsiveContainer> : <Empty title="No finished interviews" hint="Complete a mock interview to see results."><Link className="btn" to="/interview">Start one</Link></Empty>}</div>
      <div className="card"><h2>GitHub insights</h2>{d.repos.length ? d.repos.map((r: any) => <Score key={r.url} value={r.score} label={r.url} />) : <Empty title="No repositories analyzed" hint="Analyze a public repository."><Link className="btn" to="/github">Analyze</Link></Empty>}</div></div>
    <div className="card"><h2>Recent activity</h2>{d.activities.length ? <ul>{d.activities.map((a: any, i: number) => <li key={i}>{a.action.replace(/_/g, ' ')} <span className="muted small">{a.detail} · {fmt(a.at)}</span></li>)}</ul> : <p className="muted">Nothing yet.</p>}</div>
    <div className="card row spread"><div><b>Need more AI credits?</b><div className="muted small">Studio never needs credits.</div></div><Link className="btn primary" to="/pricing">View plans</Link></div></div>
}

export function Analytics() {
  const { data: d, loading, error } = useAsync(() => api('/career/analytics'), [])
  if (loading) return <Skeleton />; if (error) return <ErrorBox e={error} />
  const chart = (title: string, rows: any[], key: string) => <div className="card"><h2>{title}</h2>{rows.length ? <ResponsiveContainer width="100%" height={220}><LineChart data={rows}><CartesianGrid stroke="#252f57" /><XAxis dataKey={key} /><YAxis domain={[0, 100]} /><Tooltip /><Line dataKey="score" stroke="#7c83ff" strokeWidth={2} /></LineChart></ResponsiveContainer> : <p className="muted">No data yet.</p>}</div>
  return <div className="stack"><div className="row spread"><h1>Career Analytics</h1><button className="btn" onClick={() => download('/career/report', 'career-evidence-report.pdf').catch((e: any) => window.alert(e.message))}>Download Career Evidence Report (PDF)</button></div><div className="card"><h2>Readiness score: {d.readiness.score}/100</h2><table><thead><tr><th>Component</th><th>Value</th><th>Weight</th><th>Points</th><th>Basis</th></tr></thead><tbody>{d.readiness.components.map((c: any) => <tr key={c.component}><td>{c.component}</td><td>{c.value ?? '-'}</td><td>{c.weight}%</td><td>{c.points}</td><td>{c.basis}</td></tr>)}</tbody></table><p className="small muted">{d.readiness.disclaimer}</p></div>
    <div className="grid g2">{chart('Resume score trend', d.resume_trend, 'date')}{chart('Interview score trend', d.interview_trend, 'date')}{chart('Job-fit scores', d.job_fit, 'title')}</div></div>
}

export function Profile() {
  const { me, setMe } = useOutletContext<any>(); const [name, setName] = useState(me?.name || ''); const t = useToast()
  if (!me) return <Skeleton />
  return <div className="stack" style={{ maxWidth: 560 }}><h1>My Profile</h1><div className="card stack"><label>Name<input value={name} onChange={e => setName(e.target.value)} /></label><label>Email<input value={me.email} disabled /></label><div className="row"><span className="pill">{me.role}</span><span className="pill">{me.plan} plan</span><span className={'pill ' + (me.verified ? 'ok' : 'warn')}>{me.verified ? 'email verified' : 'email not verified'}</span></div><button className="btn primary" onClick={async () => { setMe(await patch('/users/me', { name })); t('Profile saved') }}>Save</button></div><p className="muted small">Profile photo upload is not included in this version.</p></div>
}

export function SettingsPage() {
  const { me, setMe } = useOutletContext<any>(); const nav = useNavigate(); const t = useToast(); const [confirm, setConfirm] = useState(false); const [pw, setPw] = useState(''); const [err, setErr] = useState<any>()
  const theme = (v: string) => { document.documentElement.dataset.theme = v; localStorage.setItem('pp_theme', v); patch('/users/me', { preferences: { ...(me?.preferences || {}), theme: v } }).then(setMe) }
  return <div className="stack" style={{ maxWidth: 600 }}><h1>Settings</h1>
    <div className="card stack"><h2>Appearance</h2><div className="row"><button className="btn" onClick={() => theme('dark')}>Dark</button><button className="btn" onClick={() => theme('light')}>Light</button></div></div>
    <div className="card stack"><h2>Your data</h2><button className="btn" onClick={async () => { const d = await api('/users/me/export'); const b = new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'proofpath-export.json'; a.click() }}>Export my data (JSON)</button></div>
    <div className="card stack"><h2>Delete account</h2><p className="muted small">Permanently deletes your account, documents, analyses and wallet. This cannot be undone.</p><ErrorBox e={err} /><input type="password" placeholder="Confirm with password" value={pw} onChange={e => setPw(e.target.value)} /><button className="btn danger" disabled={!pw} onClick={() => setConfirm(true)}>Delete my account</button></div>
    {confirm && <Confirm text="Delete your account and all data forever?" onNo={() => setConfirm(false)} onYes={async () => { try { await del('/users/me', { password: pw }); auth.clear(); nav('/') } catch (e) { setErr(e); setConfirm(false) } }} />}</div>
}

export function Help() {
  return <div className="stack" style={{ maxWidth: 700 }}><h1>Help & Support</h1>{[['Why did an AI feature say "not configured"?', 'The site owner must set AI_PROVIDER and an API key in the backend .env file. Studio and rule-based analysis work without it.'], ['Why can’t I convert a file?', 'Office-to-Office conversions need LibreOffice on the server. The Converter page lists what is currently available.'], ['Do documents cost credits?', 'Never. Only AI features use credits.'], ['Are scores a guarantee?', 'No. They summarise visible criteria and never predict hiring.']].map(([q, a]) => <details className="card" key={q}><summary><b>{q}</b></summary><p className="muted">{a}</p></details>)}<Signature /></div>
}

declare global { interface Window { Razorpay: any } }
function loadRzp() { return new Promise<void>((res, rej) => { if (window.Razorpay) return res(); const s = document.createElement('script'); s.src = 'https://checkout.razorpay.com/v1/checkout.js'; s.onload = () => res(); s.onerror = () => rej(new Error('Could not load Razorpay')); document.body.appendChild(s) }) }

export function Credits({ view }: { view: 'credits' | 'pricing' | 'payments' }) {
  const plans = useAsync(() => api('/credits/plans'), []); const cr = useAsync(() => api('/credits'), []); const pay = useAsync(() => api('/payments'), [])
  const [err, setErr] = useState<any>(); const [busyId, setBusyId] = useState(''); const t = useToast(); const [sp] = [new URLSearchParams(location.search)]
  const buy = async (plan: any, provider: string) => {
    setErr(null); setBusyId(plan.id + provider)
    try {
      const o = await post('/payments/create-order', { plan_id: plan.id, provider })
      if (o.provider === 'stripe') { location.href = o.checkout_url; return }
      await loadRzp()
      new window.Razorpay({ key: o.key_id, order_id: o.order_id, amount: o.amount, currency: o.currency, name: o.name, description: o.description,
        handler: async (r: any) => { try { await post('/payments/razorpay/verify', { order_id: r.razorpay_order_id, payment_id: r.razorpay_payment_id, signature: r.razorpay_signature }); t('Payment verified. Credits added.'); cr.reload(); pay.reload() } catch (e) { setErr(e) } } }).open()
    } catch (e: any) {
      console.error('Payment error:', e)
      setErr(new Error(e?.status === 502 || e?.status === 503 ? 'Payments are temporarily unavailable. Please try again in a few minutes.' : (e?.message || 'Payment could not be started.')))
    }
    setBusyId('')
  }
  if (plans.loading || cr.loading) return <Skeleton />
  const g = plans.data.gateways
  const paid = plans.data.plans.filter((p: any) => p.kind !== 'free' && p.credits > 0)
  const bestId = paid.length ? paid.reduce((a: any, b: any) => (b.price_inr / b.credits < a.price_inr / a.credits ? b : a)).id : ''
  return <div className="stack"><h1>{view === 'credits' ? 'My AI Credits' : view === 'pricing' ? 'Pricing & Plans' : 'Payment History'}</h1>
    <div className="alert ok">{plans.data.studio_note}</div><ErrorBox e={err || cr.error} />
    {sp.get('status') === 'success' && <div className="alert ok">Payment received. Credits are added after the gateway confirms it (usually seconds).</div>}
    {view === 'credits' && <><div className="card"><span className="muted small">Balance</span><div className="stat">{cr.data.balance} credits</div></div>
      <div className="grid g2"><div className="card"><h2>Usage by feature</h2>{cr.data.usage_by_feature.length ? <table><tbody>{cr.data.usage_by_feature.map((u: any) => <tr key={u.feature}><td>{u.feature}</td><td>{u.calls} calls</td><td>{u.credits} credits</td></tr>)}</tbody></table> : <p className="muted">No AI usage yet.</p>}</div>
        <div className="card"><h2>Price list (credits per use)</h2><table><tbody>{Object.entries(plans.data.costs).map(([k, v]: any) => <tr key={k}><td>{k.replace(/_/g, ' ')}</td><td>{v}</td></tr>)}<tr><td>ProofPath Studio (everything)</td><td><b>0, always free</b></td></tr></tbody></table></div></div>
      <div className="card scroll"><h2>Credit ledger</h2><table><thead><tr><th>Date</th><th>Change</th><th>Balance</th><th>Reason</th></tr></thead><tbody>{cr.data.transactions.map((x: any) => <tr key={x.id}><td>{fmt(x.created_at)}</td><td style={{ color: x.amount > 0 ? 'var(--ok)' : 'var(--bad)' }}>{x.amount > 0 ? '+' : ''}{x.amount}</td><td>{x.balance_after}</td><td>{x.reason}</td></tr>)}</tbody></table></div></>}
    {view === 'pricing' && <>{!g.razorpay && !g.stripe && <div className="alert warn">No payment gateway is configured on this server yet, so purchase buttons are disabled. See the payment setup guide in DEPLOYMENT.md.</div>}
      <div className="grid g3">{plans.data.plans.filter((p: any) => p.kind !== 'free').map((p: any) => <div className="card stack" key={p.id}><div className="row spread"><h3>{p.name}</h3>{p.id === bestId && paid.length > 1 && <span className="pill ok">Best value</span>}</div><div className="stat">₹{p.price_inr}</div><div className="muted small">{p.credits} credits{p.kind === 'subscription' ? ' for 30 days (no auto-renew)' : ', one-time purchase'} · ₹{(p.price_inr / p.credits).toFixed(3)} per credit</div><ul className="small muted" style={{ paddingLeft: '1.1rem' }}>{p.features.map((f: string) => <li key={f}>{f}</li>)}</ul>
        <div className="row">{g.razorpay && <button className="btn primary" disabled={!!busyId} onClick={() => buy(p, 'razorpay')}>{busyId === p.id + 'razorpay' ? 'Opening...' : 'Pay with Razorpay'}</button>}{g.stripe && <button className="btn" disabled={!!busyId} onClick={() => buy(p, 'stripe')}>{busyId === p.id + 'stripe' ? 'Opening...' : 'Pay with Stripe'}</button>}</div></div>)}</div><p className="small muted">Payment mode: {g.environment}. Credits are added only after the server verifies the payment.</p></>}
    {view === 'payments' && <div className="card scroll">{pay.data?.length ? <table><thead><tr><th>Date</th><th>Plan</th><th>Provider</th><th>Amount</th><th>Status</th></tr></thead><tbody>{pay.data.map((p: any) => <tr key={p.id}><td>{fmt(p.created_at)}</td><td>{p.plan_id}</td><td>{p.provider}</td><td>{p.amount} {p.currency}</td><td><span className={'pill ' + (p.status === 'paid' ? 'ok' : p.status === 'failed' ? 'bad' : 'warn')}>{p.status}</span></td></tr>)}</tbody></table> : <Empty title="No payments yet" />}</div>}</div>
}
