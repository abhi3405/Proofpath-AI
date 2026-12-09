import { createContext, useContext, useState, useCallback, ReactNode, useEffect } from 'react'
import { Loader2 } from 'lucide-react'

const ToastCtx = createContext<(m: string) => void>(() => {})
export const useToast = () => useContext(ToastCtx)
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, set] = useState<{ id: number; m: string }[]>([])
  const push = useCallback((m: string) => { const id = Math.random(); set(s => [...s, { id, m }]); setTimeout(() => set(s => s.filter(x => x.id !== id)), 4200) }, [])
  return <ToastCtx.Provider value={push}>{children}<div className="toast" role="status" aria-live="polite">{items.map(i => <div key={i.id}>{i.m}</div>)}</div></ToastCtx.Provider>
}
export function Spinner() { return <Loader2 className="spin" size={16} style={{ animation: 'rot 1s linear infinite' }} /> }
export function Skeleton({ n = 3 }: { n?: number }) { return <div className="grid g3">{Array.from({ length: n }).map((_, i) => <div key={i} className="skel" />)}</div> }
export function Empty({ title, hint, children }: { title: string; hint?: string; children?: ReactNode }) {
  return <div className="card" style={{ textAlign: 'center', padding: '2rem' }}><h3>{title}</h3>{hint && <p className="muted">{hint}</p>}{children}</div>
}
export function ErrorBox({ e }: { e: any }) { return e ? <div className="alert err" role="alert">{e.message || String(e)}</div> : null }
export function Confirm({ text, onYes, onNo }: { text: string; onYes: () => void; onNo: () => void }) {
  return <div className="modal" role="dialog" aria-modal="true"><div className="card"><p>{text}</p><div className="row"><button className="btn danger" onClick={onYes}>Confirm</button><button className="btn" onClick={onNo}>Cancel</button></div></div></div>
}
export function Score({ value, label }: { value: number | null | undefined; label?: string }) {
  const v = value ?? 0
  return <div><div className="row spread"><span className="muted small">{label}</span><b>{value == null ? '-' : v}</b></div><div className="bar"><i style={{ width: v + '%' }} /></div></div>
}
export function useAsync<T>(fn: () => Promise<T>, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null); const [error, setError] = useState<any>(null); const [loading, setLoading] = useState(true)
  const reload = useCallback(() => { setLoading(true); fn().then(d => { setData(d); setError(null) }).catch(setError).finally(() => setLoading(false)) }, deps)
  useEffect(reload, [reload]); return { data, error, loading, reload, setData }
}
export function Tabs({ tabs, value, onChange }: { tabs: string[]; value: string; onChange: (t: string) => void }) {
  return <div className="tabs" role="tablist">{tabs.map(t => <button key={t} role="tab" aria-selected={t === value} className={t === value ? 'on' : ''} onClick={() => onChange(t)}>{t}</button>)}</div>
}
export function fileToDataUrl(f: File): Promise<string> { return new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result as string); r.onerror = rej; r.readAsDataURL(f) }) }
export function Drop({ accept, onFile, label }: { accept: string; onFile: (f: File) => void; label: string }) {
  const [over, setOver] = useState(false)
  return <label className={'dropzone' + (over ? ' over' : '')} onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files[0]; if (f) onFile(f) }}>
    <input type="file" accept={accept} hidden onChange={e => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = '' }} />{label}
  </label>
}
