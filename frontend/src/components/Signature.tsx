/** "Developed and integrated in India by Abhinn": rotating saffron/white/green ring + slowly turning 24-spoke chakra. */
export default function Signature({ small = false }: { small?: boolean }) {
  const spokes = Array.from({ length: 24 }, (_, i) => { const a = (i * 15 * Math.PI) / 180; return <line key={i} x1={12 + 3 * Math.cos(a)} y1={12 + 3 * Math.sin(a)} x2={12 + 9 * Math.cos(a)} y2={12 + 9 * Math.sin(a)} /> })
  return (
    <span className={'sig' + (small ? ' small' : '')} title="Developed and integrated in India by Abhinn" aria-label="Developed and integrated in India by Abhinn">
      <span className="sig-in">
        <svg className="sig-chakra" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="0.8" aria-hidden="true"><circle cx="12" cy="12" r="10" strokeWidth="1.2" /><circle cx="12" cy="12" r="2" fill="currentColor" />{spokes}</svg>
        <span>Developed and integrated in India by <b>Abhinn</b></span>
      </span>
    </span>
  )
}
export function Logo({ size = 30 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#7c83ff" /><stop offset="1" stopColor="#38bdf8" /></linearGradient></defs><rect width="64" height="64" rx="16" fill="#182042" /><path d="M14 46 L26 30 L34 38 L50 16" fill="none" stroke="url(#lg)" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" /><circle cx="50" cy="16" r="5" fill="#ff9933" /><circle cx="14" cy="46" r="4" fill="#138808" /></svg>
}
