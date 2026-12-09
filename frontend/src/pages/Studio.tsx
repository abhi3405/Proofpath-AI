import { useState, useEffect, useRef, useCallback } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import Underline from '@tiptap/extension-underline'
import TextAlign from '@tiptap/extension-text-align'
import Image from '@tiptap/extension-image'
import { Table } from '@tiptap/extension-table'
import TableRow from '@tiptap/extension-table-row'
import TableCell from '@tiptap/extension-table-cell'
import TableHeader from '@tiptap/extension-table-header'
import { Bold, Italic, Underline as U, List, ListOrdered, AlignLeft, AlignCenter, AlignRight, AlignJustify, Table as T, ImageIcon, Minus, Undo2, Redo2, Plus, Trash2, Copy, ArrowUp, ArrowDown, Download, FileText, Presentation, Table2 } from 'lucide-react'
import { api, post, put, del, upload, download, blob } from '../services/api'
import { useAsync, Skeleton, Empty, ErrorBox, Drop, Confirm, useToast, Spinner, fileToDataUrl } from '../components/ui'

const ICON: any = { docx: FileText, pptx: Presentation, xlsx: Table2 }
const route = (d: any) => `/studio/doc/${d.id}`

export function StudioHome() {
  const recent = useAsync(() => api('/documents?per_page=6'), [])
  return <div className="stack"><h1>ProofPath Studio</h1><div className="alert ok"><b>Free for everyone.</b> Creating, editing, converting and downloading never uses credits. No watermark, no paywall, no AI needed.</div>
    <div className="grid g4">{[['/studio/new', 'Create document', 'Word-style editor + 11 templates'], ['/studio/presentations', 'Presentations', 'PPTX maker with themes'], ['/studio/spreadsheets', 'Spreadsheets', 'XLSX grid with formulas'], ['/studio/pdf', 'PDF Tools', 'Merge, split, rotate, annotate'], ['/studio/convert', 'File Converter', 'Supported formats only'], ['/studio/docs', 'My Documents', 'Folders, search, upload']].map(([to, t, d]) => <Link key={to} to={to} className="card" style={{ color: 'inherit' }}><h3>{t}</h3><p className="muted small">{d}</p></Link>)}</div>
    <div className="card"><h2>Recent</h2>{recent.loading ? <Skeleton n={2} /> : recent.data.items.length ? recent.data.items.map((d: any) => <div className="row spread" key={d.id}><Link to={route(d)}>{d.title}</Link><span className="muted small">{d.ext || d.kind}</span></div>) : <p className="muted">Nothing yet.</p>}</div></div>
}

export function NewDoc() {
  const nav = useNavigate(); const tpl = useAsync(() => api('/documents/templates'), []); const [err, setErr] = useState<any>()
  const make = async (b: any) => { try { const d = await post('/documents', b); nav(route(d)) } catch (e) { setErr(e) } }
  return <div className="stack"><h1>Create Document</h1><ErrorBox e={err} />
    <div className="grid g4">{[['docx', 'Blank document'], ['pptx', 'Blank presentation'], ['xlsx', 'Blank spreadsheet'], ['md', 'Markdown'], ['txt', 'Text file'], ['html', 'HTML file'], ['json', 'JSON file'], ['csv', 'CSV file']].map(([k, l]) => <button key={k} className="card btn" style={{ justifyContent: 'center' }} onClick={() => make({ kind: k, title: 'Untitled' })}><Plus size={16} />{l}</button>)}</div>
    <h2>Free templates</h2>{tpl.loading ? <Skeleton /> : <div className="grid g3">{tpl.data.map((t: any) => <button key={t.id} className="card btn" style={{ display: 'block', textAlign: 'left' }} onClick={() => make({ template: t.id })}><b>{t.title}</b><div className="muted small">{t.kind.toUpperCase()} · editable · downloadable</div></button>)}</div>}</div>
}

export function DocList({ title, kind }: { title: string; kind?: string }) {
  const nav = useNavigate(); const [q, setQ] = useState(''); const [sort, setSort] = useState('updated'); const [folder, setFolder] = useState<string | undefined>(undefined); const [k, setK] = useState(kind || '')
  const { data, loading, error, reload } = useAsync(() => api(`/documents?sort=${sort}&q=${encodeURIComponent(q)}${k ? '&kind=' + k : ''}${folder !== undefined ? '&folder=' + encodeURIComponent(folder) : ''}`), [q, sort, k, folder])
  const [rm, setRm] = useState<any>(null); const [err, setErr] = useState<any>(); const t = useToast()
  const up = async (f: File) => { try { const fd = new FormData(); fd.append('file', f); fd.append('folder', folder || ''); const r = await upload('/documents/upload', fd); t(r.note || 'Uploaded'); reload() } catch (e) { setErr(e) } }
  const create = async (kd: string) => { const d = await post('/documents', { kind: kd, folder: folder || '' }); nav(route(d)) }
  return <div className="stack"><div className="row spread"><h1>{title}</h1>{kind && <button className="btn primary" onClick={() => create(kind)}><Plus size={16} /> New {kind === 'pptx' ? 'presentation' : 'spreadsheet'}</button>}</div>
    <div className="row"><input style={{ maxWidth: 260 }} placeholder="Search files..." value={q} onChange={e => setQ(e.target.value)} aria-label="Search" />
      {!kind && <select style={{ width: 'auto' }} value={k} onChange={e => setK(e.target.value)}><option value="">All types</option><option value="docx">Documents</option><option value="pptx">Presentations</option><option value="xlsx">Spreadsheets</option><option value="text">Other files</option></select>}
      <select style={{ width: 'auto' }} value={sort} onChange={e => setSort(e.target.value)}><option value="updated">Recent</option><option value="name">Name</option><option value="created">Newest</option></select>
      <select style={{ width: 'auto' }} value={folder ?? '__all'} onChange={e => setFolder(e.target.value === '__all' ? undefined : e.target.value)}><option value="__all">All folders</option><option value="">(no folder)</option>{(data?.folders || []).map((f: string) => <option key={f}>{f}</option>)}</select></div>
    {!kind && <Drop accept="*" onFile={up} label="Drop a file to upload (docx, xlsx, csv, pdf, pptx, txt, md, html, json, odt, ods, odp, rtf)" />}
    <ErrorBox e={err || error} />
    {loading ? <Skeleton /> : data.items.length === 0 ? <Empty title="No files here" hint="Create one or upload a file." /> : <div className="card scroll"><table><thead><tr><th>Name</th><th>Type</th><th>Folder</th><th>Updated</th><th /></tr></thead><tbody>{data.items.map((d: any) => { const I = ICON[d.kind] || FileText; return <tr key={d.id}><td><I size={14} /> <Link to={route(d)}>{d.title}</Link></td><td>{d.ext || d.kind}</td><td>{d.folder || '-'}</td><td>{new Date(d.updated_at + 'Z').toLocaleString()}</td><td className="row"><button className="btn sm" onClick={() => nav(route(d))}>Open</button><button className="btn sm danger" onClick={() => setRm(d)}><Trash2 size={13} /></button></td></tr> })}</tbody></table></div>}
    {rm && <Confirm text={`Delete "${rm.title}"?`} onNo={() => setRm(null)} onYes={async () => { await del('/documents/' + rm.id); setRm(null); reload() }} />}</div>
}

/* ---------- editor router + shared save logic ---------- */
function useDoc(id: string) {
  const [doc, setDoc] = useState<any>(null); const [err, setErr] = useState<any>(); const [dirty, setDirty] = useState(false); const [saving, setSaving] = useState(false); const timer = useRef<any>(); const latest = useRef<any>(null); const t = useToast()
  useEffect(() => { api('/documents/' + id).then(setDoc).catch(setErr) }, [id])
  const flush = useCallback(async (content?: string, title?: string) => { setSaving(true); try { await put('/documents/' + id, { content: content ?? latest.current, title }); setDirty(false) } catch (e) { setErr(e) } setSaving(false) }, [id])
  const change = (content: string) => { latest.current = content; setDirty(true); clearTimeout(timer.current); timer.current = setTimeout(() => flush(content), 1500) }
  useEffect(() => { const h = (e: BeforeUnloadEvent) => { if (dirty) { e.preventDefault(); e.returnValue = '' } }; window.addEventListener('beforeunload', h); return () => window.removeEventListener('beforeunload', h) }, [dirty])
  const rename = async (title: string) => { setDoc({ ...doc, title }); await put('/documents/' + id, { title }) }
  const dl = (fmt: string) => dirty ? flush().then(() => download(`/documents/${id}/download?format=${fmt}`, `${doc.title}.${fmt}`).catch(setErr)) : download(`/documents/${id}/download?format=${fmt}`, `${doc.title}.${fmt}`).catch(setErr)
  return { doc, err, dirty, saving, change, flush, rename, dl, t }
}

export function Editor() {
  const { id } = useParams(); const s = useDoc(id!)
  if (s.err && !s.doc) return <ErrorBox e={s.err} />; if (!s.doc) return <Skeleton />
  const d = s.doc
  const head = (fmts: string[]) => <div className="row spread"><div className="row" style={{ flex: 1 }}><input style={{ maxWidth: 360, fontWeight: 600 }} value={d.title} onChange={e => s.rename(e.target.value)} aria-label="Title" /><span className={'pill ' + (s.dirty ? 'warn' : 'ok')}>{s.saving ? 'Saving...' : s.dirty ? 'Unsaved changes' : 'Saved'}</span></div><div className="row"><button className="btn sm" onClick={() => s.flush()}>Save</button>{fmts.map(f => <button key={f} className="btn sm" onClick={() => s.dl(f)}><Download size={13} /> {f.toUpperCase()}</button>)}</div></div>
  return <div className="stack"><nav className="small muted"><Link to="/studio">Studio</Link> / <Link to="/studio/docs">Documents</Link> / {d.title}</nav><ErrorBox e={s.err} />
    {d.kind === 'docx' && <>{head(['docx', 'pdf', 'txt', 'html'])}<DocxEditor html={d.content} onChange={s.change} /></>}
    {d.kind === 'xlsx' && <>{head(['xlsx', 'csv'])}<Sheets data={d.content} onChange={s.change} /></>}
    {d.kind === 'pptx' && <>{head(['pptx', 'pdf'])}<Slides data={d.content} onChange={s.change} /></>}
    {d.kind === 'text' && <>{head(d.ext === 'md' ? ['md', 'html', 'docx', 'pdf'] : d.ext === 'html' ? ['html', 'txt', 'docx', 'pdf'] : d.ext === 'csv' ? ['csv', 'xlsx', 'pdf'] : ['txt', 'docx', 'pdf'].filter(x => x !== d.ext || true))}<textarea style={{ minHeight: '60vh', fontFamily: 'monospace' }} defaultValue={d.content} onChange={e => s.change(e.target.value)} aria-label="Content" /></>}
    {d.kind === 'file' && <div className="card stack"><h2>{d.title}.{d.ext}</h2><p className="muted">{d.ext === 'pdf' ? 'Use PDF Tools to modify this file.' : 'This file type is stored as-is. It can be downloaded or converted, but not edited in the browser.'}</p><div className="row"><button className="btn primary" onClick={() => s.dl(d.ext)}><Download size={14} /> Download</button><Link className="btn" to="/studio/convert">Convert</Link>{d.ext === 'pdf' && <Link className="btn" to="/studio/pdf">PDF Tools</Link>}</div></div>}</div>
}

function DocxEditor({ html, onChange }: { html: string; onChange: (h: string) => void }) {
  const ed = useEditor({ extensions: [StarterKit, Underline, Image, Table.configure({ resizable: false }), TableRow, TableHeader, TableCell, TextAlign.configure({ types: ['heading', 'paragraph'] })], content: html || '<p></p>', onUpdate: ({ editor }) => onChange(editor.getHTML()) })
  const img = useRef<HTMLInputElement>(null); if (!ed) return null
  const B = ({ on, active, children, label }: any) => <button type="button" aria-label={label} title={label} className={active ? 'on' : ''} onClick={on}>{children}</button>
  const c = () => ed.chain().focus()
  return <div><div className="tb" role="toolbar" aria-label="Formatting">
    <select style={{ width: 'auto', padding: '.2rem' }} aria-label="Style" value={ed.isActive('heading', { level: 1 }) ? 'h1' : ed.isActive('heading', { level: 2 }) ? 'h2' : ed.isActive('heading', { level: 3 }) ? 'h3' : 'p'} onChange={e => e.target.value === 'p' ? c().setParagraph().run() : c().toggleHeading({ level: +e.target.value[1] as any }).run()}><option value="p">Paragraph</option><option value="h1">Heading 1</option><option value="h2">Heading 2</option><option value="h3">Heading 3</option></select>
    <B label="Bold" active={ed.isActive('bold')} on={() => c().toggleBold().run()}><Bold size={15} /></B><B label="Italic" active={ed.isActive('italic')} on={() => c().toggleItalic().run()}><Italic size={15} /></B><B label="Underline" active={ed.isActive('underline')} on={() => c().toggleUnderline().run()}><U size={15} /></B>
    <B label="Bullet list" active={ed.isActive('bulletList')} on={() => c().toggleBulletList().run()}><List size={15} /></B><B label="Numbered list" active={ed.isActive('orderedList')} on={() => c().toggleOrderedList().run()}><ListOrdered size={15} /></B>
    {['left', 'center', 'right', 'justify'].map((a, i) => { const I = [AlignLeft, AlignCenter, AlignRight, AlignJustify][i]; return <B key={a} label={'Align ' + a} active={ed.isActive({ textAlign: a })} on={() => c().setTextAlign(a).run()}><I size={15} /></B> })}
    <B label="Insert table" on={() => c().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()}><T size={15} /></B><B label="Insert image" on={() => img.current?.click()}><ImageIcon size={15} /></B><B label="Page break" on={() => c().setHorizontalRule().run()}><Minus size={15} /></B>
    <B label="Undo" on={() => c().undo().run()}><Undo2 size={15} /></B><B label="Redo" on={() => c().redo().run()}><Redo2 size={15} /></B>
    <input ref={img} type="file" accept="image/png,image/jpeg,image/gif" hidden onChange={async e => { const f = e.target.files?.[0]; if (f && f.size < 3e6) c().setImage({ src: await fileToDataUrl(f) }).run(); e.target.value = '' }} /></div>
    <div className="paper"><EditorContent editor={ed} /></div>
    <p className="small muted">Horizontal rule = page break in exports. Font size/colour and headers/footers are not supported in this editor.</p></div>
}

/* ---------- spreadsheet ---------- */
const colName = (i: number) => { let s = ''; i++; while (i > 0) { const m = (i - 1) % 26; s = String.fromCharCode(65 + m) + s; i = Math.floor((i - 1) / 26) } return s }
const colIdx = (s: string) => s.split('').reduce((a, ch) => a * 26 + ch.charCodeAt(0) - 64, 0) - 1
export function evalCell(rows: any[][], raw: any, depth = 0): any {
  if (typeof raw !== 'string' || !raw.startsWith('=')) return raw
  if (depth > 20) return '#CYCLE'
  const val = (ref: string) => { const m = /^([A-Z]+)(\d+)$/.exec(ref); if (!m) return 0; const v = evalCell(rows, rows[+m[2] - 1]?.[colIdx(m[1])] ?? '', depth + 1); const n = parseFloat(v); return isNaN(n) ? 0 : n }
  const range = (a: string, b: string) => { const A = /^([A-Z]+)(\d+)$/.exec(a)!, Bm = /^([A-Z]+)(\d+)$/.exec(b)!; const out: number[] = []; for (let r = +A[2]; r <= +Bm[2]; r++) for (let c = colIdx(A[1]); c <= colIdx(Bm[1]); c++) { const v = evalCell(rows, rows[r - 1]?.[c] ?? '', depth + 1); const n = parseFloat(v); if (v !== '' && !isNaN(n)) out.push(n) } return out }
  try {
    let e = raw.slice(1).toUpperCase()
    e = e.replace(/(SUM|AVERAGE|MIN|MAX|COUNT)\(([A-Z]+\d+):([A-Z]+\d+)\)/g, (_, f, a, b) => { const v = range(a, b); const r = f === 'SUM' ? v.reduce((x, y) => x + y, 0) : f === 'AVERAGE' ? (v.length ? v.reduce((x, y) => x + y, 0) / v.length : 0) : f === 'MIN' ? (v.length ? Math.min(...v) : 0) : f === 'MAX' ? (v.length ? Math.max(...v) : 0) : v.length; return String(r) })
    e = e.replace(/[A-Z]+\d+/g, r => String(val(r)))
    if (!/^[\d+\-*/().\s]+$/.test(e)) return '#ERR'
    const r = Function('"use strict";return (' + e + ')')(); return Number.isFinite(r) ? Math.round(r * 1e9) / 1e9 : '#DIV/0'
  } catch { return '#ERR' }
}
function Sheets({ data, onChange }: { data: string; onChange: (s: string) => void }) {
  const [wb, setWb] = useState<any>(() => JSON.parse(data || '{"sheets":[{"name":"Sheet1","rows":[],"styles":{}}]}')); const [si, setSi] = useState(0); const [sel, setSel] = useState('A1'); const [filter, setFilter] = useState(''); const [focus, setFocus] = useState<string | null>(null)
  const sh = wb.sheets[si]; const nCols = Math.max(8, ...sh.rows.map((r: any[]) => r.length)); const nRows = Math.max(20, sh.rows.length)
  const commit = (w: any) => { setWb({ ...w }); onChange(JSON.stringify(w)) }
  const setCell = (r: number, c: number, v: string) => { const rows = sh.rows.map((x: any[]) => [...x]); while (rows.length <= r) rows.push([]); while (rows[r].length <= c) rows[r].push(''); rows[r][c] = v; sh.rows = rows; commit(wb) }
  const style = (patch: any) => { sh.styles = { ...sh.styles, [sel]: { ...(sh.styles[sel] || {}), ...patch } }; commit(wb) }
  const sort = (c: number, dir: number) => { const body = [...sh.rows]; body.sort((a: any[], b: any[]) => { const x = evalCell(sh.rows, a[c] ?? ''), y = evalCell(sh.rows, b[c] ?? ''); const nx = parseFloat(x), ny = parseFloat(y); return (!isNaN(nx) && !isNaN(ny) ? nx - ny : String(x).localeCompare(String(y))) * dir }); sh.rows = body; commit(wb) }
  const st = sh.styles[sel] || {}
  const visible = [...Array(nRows).keys()].filter(r => !filter || (sh.rows[r] || []).some((v: any) => String(evalCell(sh.rows, v)).toLowerCase().includes(filter.toLowerCase())))
  return <div className="stack"><div className="row"><div className="tabs" style={{ margin: 0, flex: 1 }}>{wb.sheets.map((s: any, i: number) => <button key={i} className={i === si ? 'on' : ''} onClick={() => setSi(i)} onDoubleClick={() => { const n = prompt('Rename sheet', s.name); if (n) { s.name = n.slice(0, 31); commit(wb) } }}>{s.name}</button>)}</div>
      <button className="btn sm" onClick={() => { wb.sheets.push({ name: 'Sheet' + (wb.sheets.length + 1), rows: [], styles: {} }); commit(wb); setSi(wb.sheets.length - 1) }}><Plus size={13} /> Sheet</button>
      <button className="btn sm danger" disabled={wb.sheets.length < 2} onClick={() => { wb.sheets.splice(si, 1); commit(wb); setSi(0) }}>Remove sheet</button></div>
    <div className="row"><b>{sel}</b><button className={'btn sm' + (st.bold ? ' primary' : '')} onClick={() => style({ bold: !st.bold })}>Bold</button><button className="btn sm" onClick={() => style({ italic: !st.italic })}>Italic</button><button className="btn sm" onClick={() => style({ border: !st.border })}>Border</button><label className="small">Fill <input type="color" style={{ width: 40, padding: 0 }} value={st.bg || '#ffffff'} onChange={e => style({ bg: e.target.value })} /></label><label className="small">Size <input type="number" style={{ width: 64 }} min={8} max={36} value={st.size || 11} onChange={e => style({ size: +e.target.value })} /></label>
      <input style={{ maxWidth: 200 }} placeholder="Filter rows..." value={filter} onChange={e => setFilter(e.target.value)} aria-label="Filter" /><span className="small muted">Click a column header to sort (values only; formulas are not rewritten). Double-click a tab to rename.</span></div>
    <div className="card scroll" style={{ padding: 0, maxHeight: '60vh' }}><table className="sheet"><thead><tr><th>#</th>{[...Array(nCols).keys()].map(c => <th key={c} onClick={() => sort(c, 1)} onDoubleClick={() => sort(c, -1)} title="Click: A→Z · Double-click: Z→A">{colName(c)}</th>)}</tr></thead>
      <tbody>{visible.map(r => <tr key={r}><th>{r + 1}</th>{[...Array(nCols).keys()].map(c => { const ref = colName(c) + (r + 1); const raw = sh.rows[r]?.[c] ?? ''; const s = sh.styles[ref] || {}; return <td key={c} style={{ background: s.bg, border: s.border ? '1px solid var(--text)' : undefined }}><input aria-label={ref} style={{ fontWeight: s.bold ? 700 : 400, fontStyle: s.italic ? 'italic' : 'normal', fontSize: s.size }} value={focus === ref ? raw : String(evalCell(sh.rows, raw))} onFocus={() => { setSel(ref); setFocus(ref) }} onBlur={() => setFocus(null)} onChange={e => setCell(r, c, e.target.value)} /></td> })}</tr>)}</tbody></table></div>
    <div className="row"><button className="btn sm" onClick={() => { sh.rows = [...sh.rows, []]; commit(wb) }}>+ Row</button><button className="btn sm" onClick={() => { sh.rows = sh.rows.map((r: any[]) => [...r, '']); if (!sh.rows.length) sh.rows = [['']]; commit(wb) }}>+ Column</button><span className="small muted">Formulas: =SUM(A1:A5), AVERAGE, MIN, MAX, COUNT and + - * /. Exported to XLSX as real formulas. Not full Excel compatibility. Column resizing is not included.</span></div></div>
}

/* ---------- slides ---------- */
const THEMES: any = { midnight: ['#0B1020', '#FFFFFF', '#C9D1E8'], paper: ['#FFFFFF', '#111827', '#374151'], emerald: ['#F0FDF4', '#064E3B', '#14532D'], sunset: ['#FFF7ED', '#7C2D12', '#431407'] }
const SLIDE_TPL: any = { 'Title slide': { layout: 'title', title: 'Title', body: 'Subtitle' }, Introduction: { layout: 'content', title: 'Introduction', body: 'Context\nWhy it matters' }, 'Problem statement': { layout: 'content', title: 'Problem Statement', body: 'The problem\nWho is affected' }, Objectives: { layout: 'content', title: 'Objectives', body: 'Objective 1\nObjective 2' }, Methodology: { layout: 'content', title: 'Methodology', body: 'Data\nApproach\nEvaluation' }, Architecture: { layout: 'content', title: 'Architecture', body: 'Frontend\nBackend\nDatabase' }, Results: { layout: 'two-column', title: 'Results', body: 'What worked', body2: 'What did not' }, Conclusion: { layout: 'content', title: 'Conclusion', body: 'Takeaways\nFuture work' }, 'Thank you': { layout: 'title', title: 'Thank you', body: 'Questions?' } }
function Slides({ data, onChange }: { data: string; onChange: (s: string) => void }) {
  const [deck, setDeck] = useState<any>(() => JSON.parse(data || '{"theme":"midnight","slides":[]}')); const [i, setI] = useState(0); const [preview, setPreview] = useState(false)
  const commit = (d: any) => { setDeck({ ...d }); onChange(JSON.stringify(d)) }
  const s = deck.slides[i] || deck.slides[0]; const th = THEMES[deck.theme] || THEMES.midnight
  const upd = (p: any) => { deck.slides[i] = { ...s, ...p }; commit(deck) }
  const move = (d: number) => { const j = i + d; if (j < 0 || j >= deck.slides.length) return; [deck.slides[i], deck.slides[j]] = [deck.slides[j], deck.slides[i]]; commit(deck); setI(j) }
  const Render = ({ sl, scale = 1 }: any) => { const bg = sl.bg || th[0]; const bullets = (t: string) => (t || '').split('\n').filter(Boolean).map((l, k) => <div key={k}>• {l}</div>); return <div className="slide" style={{ background: bg, color: th[2], fontSize: 14 * scale }}>
    {sl.layout === 'title' ? <div style={{ textAlign: 'center', paddingTop: '14%' }}><div style={{ fontSize: 34 * scale, fontWeight: 800, color: th[1] }}>{sl.title}</div><div style={{ marginTop: 12 }}>{sl.body}</div></div> : <><div style={{ fontSize: 24 * scale, fontWeight: 800, color: th[1] }}>{sl.title}</div><div style={{ width: 50, height: 4, background: '#7c83ff', margin: '6px 0 10px' }} />
      {sl.layout === 'two-column' ? <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}><div>{bullets(sl.body)}</div><div>{bullets(sl.body2)}</div></div> : <div style={{ display: 'flex', gap: 12 }}><div style={{ flex: 1 }}>{bullets(sl.body)}</div>{sl.image && <img src={sl.image} style={{ maxWidth: '40%', maxHeight: 160, objectFit: 'contain' }} />}</div>}
      {sl.table?.length > 0 && <table style={{ marginTop: 8, fontSize: 11 * scale }}><tbody>{sl.table.map((r: string[], a: number) => <tr key={a}>{r.map((c, b) => <td key={b} style={{ color: th[2] }}>{c}</td>)}</tr>)}</tbody></table>}</>}</div> }
  if (!deck.slides.length) return <Empty title="No slides"><button className="btn primary" onClick={() => { deck.slides.push({ ...SLIDE_TPL['Title slide'] }); commit(deck) }}>Add title slide</button></Empty>
  if (preview) return <div className="stack"><div className="row"><button className="btn" onClick={() => setPreview(false)}>Back to editing</button><button className="btn" disabled={i === 0} onClick={() => setI(i - 1)}>Prev</button><button className="btn" disabled={i >= deck.slides.length - 1} onClick={() => setI(i + 1)}>Next</button><span>{i + 1}/{deck.slides.length}</span></div><Render sl={s} scale={1.8} /></div>
  return <div className="grid" style={{ gridTemplateColumns: 'minmax(150px,200px) 1fr', alignItems: 'start' }}>
    <div className="stack">{deck.slides.map((sl: any, k: number) => <div key={k} className={'thumb' + (k === i ? ' on' : '')} onClick={() => setI(k)}><Render sl={sl} scale={0.45} /></div>)}
      <select aria-label="Add slide from template" value="" onChange={e => { if (e.target.value) { deck.slides.splice(i + 1, 0, { ...SLIDE_TPL[e.target.value] }); commit(deck); setI(i + 1) } }}><option value="">+ Add slide...</option>{Object.keys(SLIDE_TPL).map(k => <option key={k}>{k}</option>)}</select></div>
    <div className="stack"><div className="row"><select style={{ width: 'auto' }} aria-label="Theme" value={deck.theme} onChange={e => { deck.theme = e.target.value; commit(deck) }}>{Object.keys(THEMES).map(k => <option key={k}>{k}</option>)}</select><button className="btn sm" onClick={() => { deck.slides.splice(i + 1, 0, JSON.parse(JSON.stringify(s))); commit(deck); setI(i + 1) }}><Copy size={13} /> Duplicate</button><button className="btn sm" onClick={() => move(-1)}><ArrowUp size={13} /></button><button className="btn sm" onClick={() => move(1)}><ArrowDown size={13} /></button><button className="btn sm danger" disabled={deck.slides.length < 2} onClick={() => { deck.slides.splice(i, 1); commit(deck); setI(Math.max(0, i - 1)) }}><Trash2 size={13} /> Delete</button><button className="btn sm primary" onClick={() => setPreview(true)}>Preview</button></div>
      <Render sl={s} />
      <div className="card stack"><div className="grid g2"><label>Layout<select value={s.layout} onChange={e => upd({ layout: e.target.value })}><option value="title">Title</option><option value="content">Title + bullets</option><option value="two-column">Two columns</option></select></label><label>Background<input type="color" value={s.bg || th[0]} onChange={e => upd({ bg: e.target.value })} /></label></div>
        <label>Title<input value={s.title || ''} onChange={e => upd({ title: e.target.value })} /></label><label>Text (one bullet per line)<textarea value={s.body || ''} onChange={e => upd({ body: e.target.value })} /></label>
        {s.layout === 'two-column' && <label>Right column<textarea value={s.body2 || ''} onChange={e => upd({ body2: e.target.value })} /></label>}
        <label>Table (CSV rows, optional)<textarea placeholder={'Name,Score\nA,90'} value={(s.table || []).map((r: string[]) => r.join(',')).join('\n')} onChange={e => upd({ table: e.target.value.trim() ? e.target.value.split('\n').map(r => r.split(',')) : [] })} /></label>
        <div className="row"><label className="btn sm">Add image<input type="file" hidden accept="image/png,image/jpeg,image/gif" onChange={async e => { const f = e.target.files?.[0]; if (f && f.size < 3e6) upd({ image: await fileToDataUrl(f) }) }} /></label>{s.image && <button className="btn sm" onClick={() => upd({ image: '' })}>Remove image</button>}</div>
        <label>Speaker notes<textarea value={s.notes || ''} onChange={e => upd({ notes: e.target.value })} /></label>
        <p className="small muted">Supported in PPTX export: themes, layouts, text, images, tables, backgrounds, notes. Shapes and charts are not supported yet. PDF export needs LibreOffice on the server.</p></div></div></div>
}

/* ---------- PDF tools ---------- */
export function PdfTools() {
  const [files, setFiles] = useState<File[]>([]); const [op, setOp] = useState('merge'); const [pages, setPages] = useState(''); const [angle, setAngle] = useState(90); const [texts, setTexts] = useState<any[]>([]); const [rects, setRects] = useState<any[]>([]); const [out, setOut] = useState<{ url: string; name: string } | null>(null); const [err, setErr] = useState<any>(); const [busy, setBusy] = useState(false); const [count, setCount] = useState<number | null>(null)
  const pick = async (f: File) => { const list = op === 'merge' ? [...files, f] : [f]; setFiles(list); setOut(null); setErr(null); try { const fd = new FormData(); fd.append('file', list[0]); setCount((await upload('/pdf/info', fd)).pages) } catch (e) { setErr(e); setFiles([]) } }
  const run = async () => { setBusy(true); setErr(null); try { const fd = new FormData(); fd.append('op', op); files.forEach(f => fd.append('files', f)); fd.append('pages', pages); fd.append('angle', String(angle)); fd.append('params', JSON.stringify({ texts, rects })); const b = await blob('/pdf/process', { method: 'POST', body: fd }); setOut({ url: URL.createObjectURL(b), name: op === 'split' ? 'split.zip' : 'result.pdf' }) } catch (e) { setErr(e) } setBusy(false) }
  const needsPages = ['extract', 'delete', 'reorder', 'rotate'].includes(op)
  return <div className="stack"><h1>PDF Tools <span className="pill ok">free</span></h1><p className="muted">Files are processed on the server and not stored. Encrypted or damaged PDFs are rejected with a message.</p>
    <div className="card stack"><label>Operation<select value={op} onChange={e => { setOp(e.target.value); setFiles(files.slice(0, 1)) }}>{[['merge', 'Merge PDFs'], ['split', 'Split into single pages (ZIP)'], ['extract', 'Extract pages'], ['delete', 'Delete pages'], ['reorder', 'Reorder pages'], ['rotate', 'Rotate pages'], ['number', 'Add page numbers'], ['annotate', 'Add text / highlights']].map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
      <Drop accept="application/pdf,.pdf" onFile={pick} label={op === 'merge' ? 'Add PDFs (one at a time, in order)' : 'Choose a PDF'} />{files.map((f, i) => <div key={i} className="row spread"><span>{i + 1}. {f.name}</span><button className="btn sm" onClick={() => setFiles(files.filter((_, j) => j !== i))}>Remove</button></div>)}{count != null && op !== 'merge' && <span className="muted small">{count} pages</span>}
      {needsPages && <label>Pages {op === 'reorder' ? '(full new order, e.g. 3,1,2)' : '(e.g. 1-3,5; blank = all for rotate)'}<input value={pages} onChange={e => setPages(e.target.value)} /></label>}{op === 'rotate' && <label>Angle<select value={angle} onChange={e => setAngle(+e.target.value)}><option>90</option><option>180</option><option>270</option></select></label>}
      {op === 'annotate' && <div className="stack"><b>Text</b>{texts.map((t, i) => <div className="row" key={i}><input style={{ width: 70 }} type="number" placeholder="page" value={t.page} onChange={e => setTexts(texts.map((x, j) => j === i ? { ...x, page: +e.target.value } : x))} /><input style={{ width: 80 }} type="number" placeholder="x" value={t.x} onChange={e => setTexts(texts.map((x, j) => j === i ? { ...x, x: +e.target.value } : x))} /><input style={{ width: 80 }} type="number" placeholder="y" value={t.y} onChange={e => setTexts(texts.map((x, j) => j === i ? { ...x, y: +e.target.value } : x))} /><input style={{ flex: 1 }} placeholder="text" value={t.text} onChange={e => setTexts(texts.map((x, j) => j === i ? { ...x, text: e.target.value } : x))} /></div>)}<button className="btn sm" onClick={() => setTexts([...texts, { page: 1, x: 72, y: 72, text: '', size: 14 }])}>+ Text</button>
        <b>Highlights / boxes</b>{rects.map((r, i) => <div className="row" key={i}>{['page', 'x', 'y', 'w', 'h'].map(k => <input key={k} style={{ width: 72 }} type="number" placeholder={k} value={r[k]} onChange={e => setRects(rects.map((x, j) => j === i ? { ...x, [k]: +e.target.value } : x))} />)}</div>)}<button className="btn sm" onClick={() => setRects([...rects, { page: 1, x: 72, y: 100, w: 200, h: 20, color: [1, 0.8, 0], fill: true }])}>+ Highlight</button><span className="small muted">Coordinates are in PDF points from the top-left of the page (A4 ≈ 595×842).</span></div>}
      <ErrorBox e={err} /><button className="btn primary" disabled={busy || !files.length} onClick={run}>{busy && <Spinner />} Run</button></div>
    {out && <div className="card stack"><div className="row"><a className="btn primary" href={out.url} download={out.name}><Download size={14} /> Download {out.name}</a></div>{out.name.endsWith('.pdf') && <iframe title="PDF preview (browser viewer: page navigation and zoom built in)" src={out.url} style={{ width: '100%', height: '70vh', border: '1px solid var(--line)', borderRadius: 10 }} />}</div>}</div>
}

/* ---------- converter ---------- */
export function Converter() {
  const fm = useAsync(() => api('/conversions/formats'), []); const docs = useAsync(() => api('/documents?per_page=100'), []); const [id, setId] = useState(''); const [target, setTarget] = useState(''); const [job, setJob] = useState<any>(null); const [err, setErr] = useState<any>(); const nav = useNavigate()
  const d = docs.data?.items.find((x: any) => String(x.id) === id); const opts = d ? (fm.data?.supported[d.ext || d.kind] || []) : []
  useEffect(() => { if (!job || ['done', 'failed'].includes(job.status)) return; const t = setTimeout(async () => setJob(await api('/conversions/' + job.id)), 1200); return () => clearTimeout(t) }, [job])
  const go = async () => { setErr(null); try { setJob(await post('/conversions', { document_id: +id, target })) } catch (e) { setErr(e) } }
  if (fm.loading) return <Skeleton />
  return <div className="stack"><h1>File Converter <span className="pill ok">free</span></h1><div className={'alert ' + (fm.data.libreoffice_available ? 'ok' : 'warn')}>{fm.data.libreoffice_available ? 'LibreOffice is available: Office-format conversions are enabled.' : 'LibreOffice is not installed on this server, so only native conversions are listed. Use the Docker setup for full Office conversion.'}</div><p className="muted small">{fm.data.warnings}</p>
    <div className="card stack"><label>File<select value={id} onChange={e => { setId(e.target.value); setTarget(''); setJob(null) }}><option value="">Choose a file from My Documents</option>{docs.data?.items.map((x: any) => <option key={x.id} value={x.id}>{x.title} (.{x.ext || x.kind})</option>)}</select></label>
      {d && (opts.length ? <label>Convert to<select value={target} onChange={e => setTarget(e.target.value)}><option value="">Choose</option>{opts.map((o: string) => <option key={o}>{o}</option>)}</select></label> : <div className="alert warn">No conversions available for .{d.ext || d.kind} on this server.</div>)}
      <ErrorBox e={err} /><button className="btn primary" disabled={!target} onClick={go}>Convert</button>
      {job && <div className={'alert ' + (job.status === 'failed' ? 'err' : '')}>Status: <b>{job.status}</b> {job.error}{job.status === 'done' && <><p className="small">{job.warning}</p><button className="btn sm primary" onClick={() => nav('/studio/doc/' + job.result_document_id)}>Open result</button></>}</div>}</div>
    <div className="card scroll"><h2>Supported conversions</h2><table><thead><tr><th>From</th><th>To</th></tr></thead><tbody>{Object.entries(fm.data.supported).map(([k, v]: any) => <tr key={k}><td>.{k}</td><td>{v.map((x: string) => '.' + x).join(', ')}</td></tr>)}</tbody></table></div></div>
}
