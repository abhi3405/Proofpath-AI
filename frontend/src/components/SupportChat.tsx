import { useState, useRef, useEffect } from 'react'
import { MessageCircle, X, Send } from 'lucide-react'
import { post } from '../services/api'

const IDEAS = ['Is Studio really free?', 'How do credits work?', 'Why is payment unavailable?', 'My file will not convert']

export default function SupportChat() {
  const [open, setOpen] = useState(false); const [msgs, setMsgs] = useState<any[]>([]); const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, open])
  const send = async (m: string) => {
    if (!m.trim() || busy) return
    const history = msgs.filter(x => x.role).map(x => ({ role: x.role, content: x.content }))
    setMsgs(x => [...x, { role: 'user', content: m }]); setText(''); setBusy(true)
    try { const r = await post('/support/chat', { message: m, history }); setMsgs(x => [...x, { role: 'assistant', content: r.reply, mode: r.mode }]) }
    catch (e: any) { setMsgs(x => [...x, { role: 'assistant', content: e?.message || 'Sorry, the help chat is unavailable right now.', mode: 'error' }]) }
    setBusy(false)
  }
  return <>
    {!open && <button className="help-fab" aria-label="Open help chat" onClick={() => setOpen(true)}><MessageCircle size={20} /> Help</button>}
    {open && <div className="help-panel" role="dialog" aria-label="Help chat">
      <div className="row spread help-head"><b>ProofPath Help</b><button className="btn sm" aria-label="Close help chat" onClick={() => setOpen(false)}><X size={14} /></button></div>
      <div className="help-body">
        {msgs.length === 0 && <><p className="small muted">Ask how something works or what to do when something goes wrong. This chat is free and does not use credits.</p><div>{IDEAS.map(i => <button key={i} className="pill help-chip" onClick={() => send(i)}>{i}</button>)}</div></>}
        {msgs.map((m, i) => <div key={i} className={'help-msg ' + m.role}>{m.content}{m.mode === 'faq' && <div className="small muted">From help notes (AI is not configured)</div>}</div>)}
        {busy && <div className="help-msg assistant muted">Typing...</div>}<div ref={end} />
      </div>
      <form className="row help-form" onSubmit={e => { e.preventDefault(); send(text) }}>
        <input style={{ flex: 1 }} maxLength={500} placeholder="Type your question..." value={text} onChange={e => setText(e.target.value)} aria-label="Your question" />
        <button className="btn primary" disabled={busy || !text.trim()} aria-label="Send"><Send size={15} /></button>
      </form>
      <div className="small muted" style={{ padding: '0 .7rem .5rem' }}>Never share passwords or keys here.</div>
    </div>}
  </>
}
