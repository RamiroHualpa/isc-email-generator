import type { Finding } from './types'

export function Icon({ name }: { name: 'upload' | 'save' | 'spark' | 'download' | 'check' | 'warn' | 'settings' | 'close' | 'trash' | 'refresh' }) {
  const paths = {
    upload: <><path d="M12 16V4m0 0L7 9m5-5 5 5" /><path d="M4 15v5h16v-5" /></>,
    save: <><path d="M5 3h12l2 2v16H5z" /><path d="M8 3v6h8V3M8 21v-7h8v7" /></>,
    spark: <><path d="m12 3 1.3 4.2L17.5 9l-4.2 1.8L12 15l-1.3-4.2L6.5 9l4.2-1.8z" /><path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7z" /></>,
    download: <><path d="M12 4v12m0 0 5-5m-5 5-5-5" /><path d="M4 20h16" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    warn: <><path d="M12 3 2.5 20h19z" /><path d="M12 9v5m0 3h.01" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H2.8v-4H3a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1a1.7 1.7 0 0 0 1.9.3A1.7 1.7 0 0 0 10 3V2.8h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z" /></>,
    close: <path d="m6 6 12 12M18 6 6 18" />,
    refresh: <><path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 4v7h-7" /></>,
    trash: <><path d="M4 7h16M9 7V4h6v3M7 7l1 14h8l1-14" /><path d="M10 11v6m4-6v6" /></>,
  }
  return <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>{paths[name]}</svg>
}

export function Empty({ title, text }: { title: string; text: string }) { return <div className="empty"><div className="empty-mark">{`{ }`}</div><h3>{title}</h3><p>{text}</p></div> }

const SEVERITY_LABELS: Record<string, string> = { error: 'Error', warning: 'Advertencia', info: 'Info' }

export function FindingsList({ findings }: { findings: Finding[] }) {
  if (!findings.length) return <p className="muted">Sin hallazgos.</p>
  return <ul className="findings-list">{findings.map((finding, index) => <li key={`${finding.code}-${index}`} className={`finding ${finding.severity}`}>
    <div className="finding-head"><span className={`severity-badge ${finding.severity}`}>{SEVERITY_LABELS[finding.severity] ?? finding.severity}</span><code>{finding.code}</code><span>{finding.message}</span></div>
    {finding.excerpt && <pre className="finding-excerpt">{finding.excerpt}</pre>}
    {finding.suggestion && <p className="finding-suggestion"><strong>Sugerencia:</strong> {finding.suggestion}</p>}
  </li>)}</ul>
}
