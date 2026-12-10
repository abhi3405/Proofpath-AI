import { useState } from 'react'
import { blob } from '../services/api'
import { Drop, ErrorBox, Spinner, Tabs } from '../components/ui'
import { Download, ArrowUp, ArrowDown, Trash2 } from 'lucide-react'

const MODES: any = {
  'Merge PDFs': { accept: '.pdf,application/pdf', multi: true, path: '/pdf/process', out: 'merged.pdf', op: 'merge' },
  'Compress PDF': { accept: '.pdf,application/pdf', multi: false, path: '/pdf/compress', out: 'compressed.pdf', level: true },
  'Merge DOCX': { accept: '.docx', multi: true, path: '/docs/merge', out: 'merged.docx' },
  'Compress DOCX': { accept: '.docx', multi: false, path: '/docs/compress', out: 'compressed.docx', level: true },
}
const size = (n: number) => (n > 1048576 ? (n / 1048576).toFixed(2) + ' MB' : (n / 1024).toFixed(1) + ' KB')

export function Tools() {
  const [tab, setTab] = useState('Merge PDFs'); const m = MODES[tab]
  const [files, setFiles] = useState<File[]>([]); const [level, setLevel] = useState('medium'); const [busy, setBusy] = useState(false); const [err, setErr] = useState<any>(); const [out, setOut] = useState<any>(null)
  const switchTab = (t: string) => { setTab(t); setFiles([]); setOut(null); setErr(null) }
  const add = (f: File) => { setOut(null); setErr(null); setFiles(m.multi ? [...files, f] : [f]) }
  const move = (i: number, d: number) => { const a = [...files]; const j = i + d; if (j < 0 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; setFiles(a) }
  const run = async () => {
    setBusy(true); setErr(null); setOut(null)
    try {
      const fd = new FormData()
      if (m.multi) files.forEach(f => fd.append('files', f)); else fd.append('file', files[0])
      if (m.op) fd.append('op', m.op)
      if (m.level) fd.append('level', level)
      const b = await blob(m.path, { method: 'POST', body: fd })
      setOut({ url: URL.createObjectURL(b), size: b.size })
    } catch (e) { setErr(e) }
    setBusy(false)
  }
  const before = files.reduce((s, f) => s + f.size, 0)
  return <div className="stack"><h1>Merge & Compress <span className="pill ok">free</span></h1>
    <p className="muted">Files are processed on the server and not stored. Never uses credits.</p>
    <Tabs tabs={Object.keys(MODES)} value={tab} onChange={switchTab} />
    <div className="card stack">
      <Drop accept={m.accept} onFile={add} label={m.multi ? 'Add files one at a time, then arrange the order below' : 'Choose a file'} />
      {files.map((f, i) => <div className="row spread" key={i}><span>{m.multi ? i + 1 + '. ' : ''}{f.name} <span className="muted small">({size(f.size)})</span></span>
        <span className="row">{m.multi && <><button className="btn sm" aria-label="Move up" onClick={() => move(i, -1)}><ArrowUp size={13} /></button><button className="btn sm" aria-label="Move down" onClick={() => move(i, 1)}><ArrowDown size={13} /></button></>}
          <button className="btn sm danger" aria-label="Remove" onClick={() => setFiles(files.filter((_, j) => j !== i))}><Trash2 size={13} /></button></span></div>)}
      {m.level && <label>Compression level<select value={level} onChange={e => setLevel(e.target.value)}><option value="low">Low (best quality, smaller saving)</option><option value="medium">Medium (balanced)</option><option value="high">High (smallest file, lower image quality)</option></select></label>}
      <ErrorBox e={err} />
      <button className="btn primary" disabled={busy || !files.length || (m.multi && files.length < 2)} onClick={run}>{busy && <Spinner />} {tab.startsWith('Merge') ? 'Merge' : 'Compress'}</button>
      {m.multi && files.length === 1 && <span className="small muted">Add at least one more file.</span>}
    </div>
    {out && <div className="card stack">
      {tab.startsWith('Compress') && (out.size < before ? <div className="alert ok">Reduced from {size(before)} to {size(out.size)} (saved {Math.round((1 - out.size / before) * 100)}%).</div> : <div className="alert warn">This file could not be made smaller (it is already compact). You can still download it.</div>)}
      {tab === 'Merge DOCX' && <div className="alert">Check the result. Without full-fidelity mode on the server, images and headers may not be kept (see README).</div>}
      <a className="btn primary" href={out.url} download={m.out}><Download size={14} /> Download {m.out} ({size(out.size)})</a></div>}
    <p className="small muted">Compression lowers image quality and removes duplicate data; text is not changed. PDF compression needs images or repeated content to save much.</p></div>
}
