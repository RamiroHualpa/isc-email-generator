import { useEffect, useState } from 'react'
import { api } from './api'
import type { ClientPreset, ClientProject } from './types'
import { Icon } from './ui'

const slugify = (value: string) => value.trim().toLocaleLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40)

function NewClientDialog({ presets, projects, onCreated, onClose }: { presets: ClientPreset[]; projects: ClientProject[]; onCreated: (projectId: string) => void; onClose: () => void }) {
  const [displayName, setDisplayName] = useState(''), [projectId, setProjectId] = useState(''), [idTouched, setIdTouched] = useState(false), [presetId, setPresetId] = useState('')
  const [busy, setBusy] = useState(false), [error, setError] = useState('')
  const preset = presets.find((candidate) => candidate.id === presetId)
  const effectiveId = idTouched ? projectId : slugify(displayName)
  const duplicate = projects.some((project) => project.project_id === effectiveId)
  const create = async () => {
    setBusy(true); setError('')
    try { await api.createProject(effectiveId, displayName.trim() || effectiveId, presetId); onCreated(effectiveId) }
    catch (caught) { setError((caught as Error).message) } finally { setBusy(false) }
  }
  return <div className="config-backdrop"><section className="config-dialog ai-dialog" role="dialog" aria-modal="true" aria-label="Nuevo cliente">
    <header className="config-header"><div><span className="eyebrow">ISC Email Studio</span><h2>Nuevo cliente</h2><p>Cada cliente tiene sus propias plantillas, conexiones, guía de estilo e inventarios.</p></div><button className="icon-button close-button" aria-label="Cerrar nuevo cliente" onClick={onClose}><Icon name="close" /></button></header>
    <div className="config-scroll"><div className="form-stack">
      <label className="field"><span>Nombre del cliente</span><input value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder="Ej.: Compartamos Banco" autoFocus /></label>
      <label className="field"><span>Identificador</span><input value={effectiveId} onChange={(event) => { setIdTouched(true); setProjectId(event.target.value) }} placeholder="compartamos" /><small>Solo letras, números y guiones. {duplicate ? 'Ya existe un cliente con este identificador.' : ''}</small></label>
      <label className="field"><span>Preset (opcional)</span><select value={presetId} onChange={(event) => setPresetId(event.target.value)}><option value="">Sin preset: empezar vacío</option>{presets.map((option) => <option key={option.id} value={option.id}>{option.display_name}</option>)}</select></label>
      {preset && <div className="preset-card"><div className="preset-head"><strong>{preset.display_name}</strong><span className="preset-status">{preset.status}</span></div><p>{preset.description}</p>{preset.pending_decisions.length > 0 && <><strong>Decisiones pendientes</strong><ul>{preset.pending_decisions.map((decision) => <li key={decision}>{decision}</li>)}</ul></>}</div>}
      {error && <div className="dialog-notice error">{error}</div>}
    </div></div>
    <footer className="config-footer"><span>El preset carga el branding y la guía de estilo; se pueden cambiar después.</span><div className="footer-actions"><button className="button secondary" disabled={busy} onClick={onClose}>Cancelar</button><button className="button primary" disabled={busy || !effectiveId || duplicate} onClick={() => void create()}>{busy ? 'Creando…' : 'Crear cliente'}</button></div></footer>
  </section></div>
}

export function ClientSelector({ activeId, refreshKey, onChange }: { activeId: string; refreshKey: number; onChange: (projectId: string) => void }) {
  const [projects, setProjects] = useState<ClientProject[]>([]), [presets, setPresets] = useState<ClientPreset[]>([]), [creating, setCreating] = useState(false), [error, setError] = useState('')
  const load = () => api.projects().then((response) => { setProjects(response.projects); setPresets(response.presets); setError('') }).catch((caught) => setError((caught as Error).message))
  useEffect(() => { void load() }, [refreshKey, activeId])
  const options = projects.some((project) => project.project_id === activeId) ? projects : [...projects, { project_id: activeId, display_name: activeId, preset: '', templates: 0, connections: 0 }]
  return <div className="client-selector">
    <label><span className="client-label">Cliente</span><select aria-label="Cliente activo" value={activeId} title={error} onChange={(event) => onChange(event.target.value)}>{options.map((project) => <option key={project.project_id} value={project.project_id}>{project.display_name}{project.display_name !== project.project_id ? ` (${project.project_id})` : ''} · {project.templates}</option>)}</select></label>
    <button type="button" className="client-new" title="Crear un cliente nuevo" onClick={() => setCreating(true)}>+ Nuevo</button>
    {creating && <NewClientDialog presets={presets} projects={projects} onClose={() => setCreating(false)} onCreated={(projectId) => { setCreating(false); void load(); onChange(projectId) }} />}
  </div>
}
