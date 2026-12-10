import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { FileText, Github, Briefcase, Mic, Sparkles, Bot, Layers, Check } from 'lucide-react'
import { api, post, auth } from '../services/api'
import { ErrorBox, useAsync } from '../components/ui'
import Signature, { Logo } from '../components/Signature'
import { BUSINESS_NAME, CONTACT_EMAIL, CONTACT_PHONE, BUSINESS_ADDRESS, UPDATED } from '../config'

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
    <footer className="f"><div className="row" style={{ justifyContent: 'center' }}><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/refund">Refund policy</Link><Link to="/how-scoring-works">How scoring works</Link><Link to="/contact">Contact</Link></div><Signature /><span className="muted small">© ProofPath AI · Your Skills. Your Evidence. Your Future.</span></footer></div>)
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
const contactLine = () => CONTACT_EMAIL ? CONTACT_EMAIL : '[contact email not set yet]'
const DOCS: any = {
  privacy: ['Privacy Policy', () => [
    ['Who we are', `${BUSINESS_NAME} ("we", "us") provides career-preparation tools and a free document workspace (ProofPath Studio). This policy explains what data we handle and why.`],
    ['What we collect', 'Account details (name, email, a hashed password). Content you create or upload: documents, resumes and the text extracted from them, analysis results, interview answers, chat messages. Usage records such as credit balance and AI-usage counts. Payment records (plan, amount, status and the gateway reference). Card, UPI and bank details are handled by Razorpay or Stripe and are never stored by us. Technical logs such as request time and status.'],
    ['How we use it', 'To run the features you ask for, keep your account secure, process payments, provide support and keep the service reliable. We do not sell your data and we do not show advertising.'],
    ['AI processing', 'Resume scoring, job matching and the keyword-based interview rubric run on our servers. When you choose an AI feature (AI review, AI interview, career assistant, help chat), the relevant text is sent to the AI provider we have configured (for example Google Gemini, OpenAI or Anthropic) to produce the answer. Those providers process data under their own terms, which can differ between free and paid plans. Please avoid submitting information you do not want processed this way.'],
    ['Studio files', 'Documents you create are stored in your account. PDF tools and Merge & Compress process files on the server and do not keep the uploaded files. Converted files are saved to your documents. Studio content is not sent to an AI provider unless you use an AI feature.'],
    ['Who else sees data', 'Service providers that help us operate the site: hosting (Render, Vercel), our database, payment gateways (Razorpay, Stripe), the AI provider and an email provider if configured. We may disclose data if the law requires it.'],
    ['Security', 'Data is encrypted in transit (HTTPS), passwords are hashed, and each account can only access its own data. No online service is perfectly secure.'],
    ['Your choices', 'In Settings you can download your data as JSON or permanently delete your account, which removes your documents, analyses, credits and payment records from our database. A minimal security log may remain.'],
    ['Cookies and local storage', 'We use your browser\'s local storage to keep you logged in and to remember your theme. We do not use advertising or tracking cookies. Razorpay or Stripe may set their own cookies on their checkout pages.'],
    ['Children', 'The service is not intended for children under 13.'],
    ['Changes and contact', `We may update this policy and will change the date above. Questions: ${contactLine()}.`]]],
  terms: ['Terms of Service', () => [
    ['Using the service', 'By creating an account you agree to these terms. You must give accurate information and keep your password safe.'],
    ['What the service is', 'Career-preparation tools (resume analysis, GitHub analysis, job matching, mock interviews, skill tracking, an AI assistant) and ProofPath Studio, a free document workspace.'],
    ['Scores and AI output', 'Scores, suggestions and AI answers are informational and can be wrong. They do not guarantee ATS selection, interviews, jobs or exam results. Check important information yourself.'],
    ['Credits and payments', 'ProofPath Studio is free and never uses credits. AI features use credits as shown in the app. Credit packs are one-time purchases, do not expire and do not auto-renew. Prices can change for future purchases. Payments are processed by Razorpay or Stripe, and credits are added only after the payment is verified.'],
    ['Acceptable use', 'Do not upload unlawful content or malware, try to break or overload the service, bypass limits or credits, access other users\' data, or use the service to harass others.'],
    ['Your content', 'You own what you upload. You allow us to store and process it only to provide the service to you.'],
    ['Availability', 'We try to keep the service running but do not guarantee uninterrupted access. Features may change or be removed.'],
    ['Ending use', 'You can delete your account in Settings at any time. We may suspend accounts that break these terms.'],
    ['Liability', 'The service is provided "as is". To the extent the law allows, we are not liable for indirect or consequential losses arising from using it.'],
    ['Governing law and contact', `These terms are governed by the laws of India. Questions: ${contactLine()}.`]]],
  refund: ['Refund & Cancellation Policy', () => [
    ['What you buy', 'Credit packs are digital, one-time purchases. There is no subscription, so there is nothing to cancel and nothing renews automatically. ProofPath Studio is free.'],
    ['Payment taken but credits not added', 'Credits normally appear within seconds. If money was debited and credits are missing after 24 hours, contact us with your payment ID. We will add the credits or refund the payment within 7 working days.'],
    ['Duplicate or failed payments', 'If you were charged twice, or a failed payment was debited, we will refund the extra amount. Banks usually return failed debits automatically within 5 to 7 working days.'],
    ['Unused credits', 'If you have not used any credits from a pack, you can ask for a refund within 7 days of purchase. Credits that have already been used are not refundable.'],
    ['AI failures', 'Credits are deducted only after an AI feature succeeds. If credits were deducted for a result you did not receive, tell us and we will restore them.'],
    ['How to ask', `Email ${contactLine()} from your registered email with the payment ID and a short description. Approved refunds go back to the original payment method through the payment gateway; the time it takes to show up depends on your bank.`]]],
  contact: ['Contact', () => [
    ['Reach us', [CONTACT_EMAIL && `Email: ${CONTACT_EMAIL}`, CONTACT_PHONE && `Phone: ${CONTACT_PHONE}`, BUSINESS_ADDRESS && `Address: ${BUSINESS_ADDRESS}`].filter(Boolean).join('\n') || 'Contact details have not been set yet. The site owner can add them in Vercel as VITE_CONTACT_EMAIL, VITE_CONTACT_PHONE and VITE_BUSINESS_ADDRESS.'],
    ['Response time', 'We usually reply within 2 working days.'],
    ['Payment problems', 'Please include your payment ID and the email you registered with.']]],
}
function LegalShell({ title, children }: any) {
  return <div className="wrap" style={{ padding: '1.5rem 1rem 3rem', maxWidth: 780 }}><div className="row spread"><Link to="/" className="row"><Logo size={26} /><b>ProofPath AI</b></Link><Link className="btn sm" to="/login">Log in</Link></div>
    <h1 style={{ marginTop: '1.5rem' }}>{title}</h1><p className="muted small">Last updated: {UPDATED}</p>{children}
    <div className="row" style={{ marginTop: '2rem' }}><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/refund">Refund policy</Link><Link to="/how-scoring-works">How scoring works</Link><Link to="/contact">Contact</Link></div><div style={{ marginTop: '1rem' }}><Signature small /></div></div>
}
export function Legal({ kind }: { kind: string }) {
  const [title, sections] = DOCS[kind] || DOCS.contact
  return <LegalShell title={title}>{sections().map(([h, p]: any) => <section key={h} style={{ marginTop: '1.2rem' }}><h2>{h}</h2><p style={{ whiteSpace: 'pre-line' }}>{p}</p></section>)}</LegalShell>
}
export function Scoring() {
  const S: [string, string][] = [
    ['Resume score (out of 100)', 'Contact details 15 · Summary 5 · Education 15 · Skills 20 · Projects 20 · Experience 15 · Length and formatting 10. Every analysis shows the points and the reason for each line. Skills are matched against a built-in list of technologies, so skills not on that list are not counted.'],
    ['Job-fit score', '75% weighted skill coverage (required skills count double, preferred skills count once) plus 25% text similarity between your resume and the job description. Only skills in the built-in list are detected.'],
    ['GitHub project score', 'README quality 25 · Tests 15 · Code organisation 15 · Dependency file 10 · CI 10 · Documentation 10 · License 5 · Docker 5 · Size 5. Only public repositories are read, and no code is executed. The report lists what was actually inspected and what was inferred.'],
    ['Mock interview (without AI)', 'A transparent keyword rubric: 70% coverage of expected key points and 30% answer length. It cannot judge whether your reasoning is correct. With the AI option, a language model evaluates the answer and can make mistakes.'],
    ['Career readiness score', 'Resume 35% · Skills 20% · Interviews 25% · Projects 20%, using your latest data. Components with no data count as zero and are marked "no data yet".'],
    ['What scores are not', 'They are not a prediction of ATS ranking, shortlisting, hiring or exam results, and not a verified credential.']]
  return <LegalShell title="How scoring works">{S.map(([h, p]) => <section key={h} style={{ marginTop: '1.2rem' }}><h2>{h}</h2><p>{p}</p></section>)}</LegalShell>
}
