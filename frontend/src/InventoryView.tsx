import { Fragment, useEffect, useMemo, useState } from 'react'
import { ApiRequestCancelled, api } from './api'
import { ENVIRONMENT_LABELS } from './constants'
import type { ISCConnection, Inventory, InventoryImportResult, InventoryRow, InventorySource } from './types'
import { Empty, FindingsList, Icon } from './ui'

const rowId = (row: { key: string; locale: string }) => `${row.key}\u0000${row.locale}`
const STATUS_ORDER = ['con_errores', 'sin_personalizar', 'en_ingles', 'sin_diseno', 'lista']
const LANGUAGE_LABELS: Record<string, string> = { es: 'Español', en: 'Inglés', mixed: 'Mixto', mixto: 'Mixto', unknown: '—' }
const PRIORITY_ORDER: Record<string, number> = { Alta: 0, Media: 1, Baja: 2 }

function localLabel(row: InventoryRow): { text: string; kind: string } | null {
  const local = row.local
  if (!local) return null
  if (local.published) return { text: 'Publicada', kind: 'published' }
  if (local.suspicious) return { text: 'Adaptada · revisar', kind: 'unsafe' }
  if (local.has_result) return { text: 'Adaptada', kind: 'adapted' }
  return { text: 'Importada', kind: 'imported' }
}

export function InventoryView({ projectId, connections, onImported, onOpenTemplate, onManageConnections, notify }: {
  projectId: string
  connections: ISCConnection[]
  onImported: (result: InventoryImportResult) => Promise<void>
  onOpenTemplate: (internalId: string) => void
  onManageConnections: () => void
  notify: (kind: 'ok' | 'error', text: string) => void
}) {
  const [sources, setSources] = useState<InventorySource[]>([]), [sourceId, setSourceId] = useState('')
  const [inventory, setInventory] = useState<Inventory | null>(null), [production, setProduction] = useState(false)
  const [busy, setBusy] = useState(''), [statusFilter, setStatusFilter] = useState(''), [priorityFilter, setPriorityFilter] = useState(''), [categoryFilter, setCategoryFilter] = useState(''), [text, setText] = useState('')
  const [selected, setSelected] = useState<Set<string>>(new Set()), [expanded, setExpanded] = useState<Set<string>>(new Set())
  const [base, setBase] = useState<'auto' | 'standard' | 'custom'>('auto'), [strategy, setStrategy] = useState<'skip' | 'replace' | 'copy'>('skip')
  const [reloadKey, setReloadKey] = useState(0)

  // Fuentes del cliente activo.
  useEffect(() => {
    let cancelled = false
    setSources([]); setSourceId(''); setInventory(null); setSelected(new Set()); setExpanded(new Set())
    api.inventorySources(projectId).then((response) => {
      if (cancelled) return
      setSources(response.sources)
      setSourceId((current) => current || response.sources[0]?.source_id || '')
    }).catch((error) => { if (!cancelled) notify('error', (error as Error).message) })
    return () => { cancelled = true }
  }, [projectId])

  // Inventario de la fuente elegida.
  useEffect(() => {
    if (!sourceId) { setInventory(null); return }
    const controller = new AbortController()
    setBusy('load')
    api.inventory(projectId, sourceId, production, controller.signal).then((loaded) => { setInventory(loaded); setSelected(new Set()) })
      .catch((error) => { if (!(error instanceof ApiRequestCancelled)) { setInventory(null); notify('error', (error as Error).message) } })
      .finally(() => { if (!controller.signal.aborted) setBusy('') })
    return () => controller.abort()
  }, [projectId, sourceId, production, reloadKey])

  const readTenant = async (connection: ISCConnection) => {
    setBusy(`read-${connection.id}`)
    try {
      const refreshed = await api.refreshInventory(projectId, connection.id)
      const list = await api.inventorySources(projectId)
      setSources(list.sources)
      setProduction(connection.environment === 'production')
      setSourceId(connection.id)
      setReloadKey((key) => key + 1)
      notify('ok', `Inventario leído de «${connection.name}»: ${refreshed.rows.length} plantilla(s).`)
    } catch (error) { notify('error', (error as Error).message) } finally { setBusy('') }
  }

  const rows = inventory?.rows ?? []
  const priorities = useMemo(() => [...new Set(rows.map((row) => row.prioridad).filter(Boolean))].sort((a, b) => (PRIORITY_ORDER[a] ?? 9) - (PRIORITY_ORDER[b] ?? 9)), [rows])
  const categories = useMemo(() => [...new Set(rows.map((row) => row.categoria).filter(Boolean))].sort(), [rows])
  const visible = useMemo(() => {
    const query = text.trim().toLocaleLowerCase()
    return rows.filter((row) => (!statusFilter || row.status === statusFilter) && (!priorityFilter || row.prioridad === priorityFilter) && (!categoryFilter || row.categoria === categoryFilter) && (!query || [row.nombre_es, row.name, row.key, row.locale].some((value) => value.toLocaleLowerCase().includes(query))))
  }, [rows, statusFilter, priorityFilter, categoryFilter, text])
  const toggle = (set: Set<string>, id: string) => { const next = new Set(set); if (next.has(id)) next.delete(id); else next.add(id); return next }
  const allVisibleSelected = visible.length > 0 && visible.every((row) => selected.has(rowId(row)))
  const importable = rows.filter((row) => selected.has(rowId(row)))
  const replacing = importable.filter((row) => row.local?.has_result).length

  const importSelected = async () => {
    if (!importable.length || !sourceId) return
    if (strategy === 'replace' && replacing > 0 && !window.confirm(`Reemplazar el original local de ${importable.filter((row) => row.local).length} plantilla(s) eliminará ${replacing} adaptación(es) existentes.\n\n¿Continuar?`)) return
    setBusy('import')
    try {
      const result = await api.importInventory(projectId, sourceId, importable.map((row) => ({ key: row.key, locale: row.locale })), base, strategy)
      await onImported(result)
      setReloadKey((key) => key + 1)
      notify('ok', `Importación para diseñar: ${result.imported} importada(s), ${result.copied} como copia(s), ${result.skipped} omitida(s), ${result.replaced} reemplazada(s)${result.missing.length ? `, ${result.missing.length} no encontrada(s)` : ''}.`)
    } catch (error) { notify('error', (error as Error).message) } finally { setBusy('') }
  }

  const statusKeys = inventory ? [...STATUS_ORDER.filter((key) => key in inventory.totals), ...Object.keys(inventory.totals).filter((key) => !STATUS_ORDER.includes(key))] : []
  const currentSource = sources.find((source) => source.source_id === sourceId)

  return <main className="inventory-view">
    <section className="panel inventory-sources">
      <div className="panel-heading"><div><span className="eyebrow">Inventario del tenant</span><h2>Fuentes</h2></div></div>
      <div className="source-body">
        <div className="source-list">
          {sources.map((source) => <button key={source.source_id} className={`source-item ${sourceId === source.source_id ? 'selected' : ''}`} onClick={() => setSourceId(source.source_id)}><strong>{source.source_label}</strong><span>{source.origin === 'conexion' ? 'Leída de una conexión' : source.origin} · {new Date(source.read_at).toLocaleString()}</span><span>{source.standard} estándar · {source.custom} personalizadas</span></button>)}
          {!sources.length && <p className="muted source-empty">Todavía no hay inventarios guardados para este cliente.</p>}
        </div>
        <div className="source-actions">
          {connections.map((connection) => <button key={connection.id} className="button secondary" disabled={Boolean(busy)} title="Lee las plantillas estándar y personalizadas del tenant (solo lectura)." onClick={() => void readTenant(connection)}><Icon name="refresh" />{busy === `read-${connection.id}` ? 'Leyendo…' : `Leer del tenant: ${connection.name} · ${ENVIRONMENT_LABELS[connection.environment]}`}</button>)}
          {!connections.length && <div className="inline-info"><Icon name="spark" /><span>No hay conexiones ISC para este cliente. Se puede cargar el inventario desde el ISC Auditor (Claude) o <button className="text-button" onClick={onManageConnections}>crear una conexión en Conexiones ISC</button>.</span></div>}
        </div>
      </div>
    </section>

    <section className="panel inventory-panel">
      {!inventory ? <Empty title={busy === 'load' ? 'Cargando inventario…' : 'Sin inventario'} text={sources.length ? 'Elegí una fuente para ver sus plantillas.' : 'Leé el tenant desde una conexión o cargá un inventario con el ISC Auditor.'} /> : <>
        <header className="inventory-header">
          <div><span className="eyebrow">{currentSource?.origin === 'conexion' ? 'Leído del tenant' : 'Inventario cargado'}</span><h2>{inventory.source_label}</h2><p className="muted">Leído {new Date(inventory.read_at).toLocaleString()} · {rows.length} plantilla(s) EMAIL{inventory.other_media && (inventory.other_media.standard || inventory.other_media.custom) ? ` · ${inventory.other_media.standard + inventory.other_media.custom} de otros medios ignoradas` : ''}</p></div>
          <label className="switch" title="Las URLs de sandbox pasan a ser errores."><input type="checkbox" checked={production} onChange={(event) => setProduction(event.target.checked)} /><span>Revisar como producción</span></label>
        </header>
        <div className="status-cards">{statusKeys.map((key) => <button key={key} className={`status-tile ${key} ${statusFilter === key ? 'active' : ''}`} aria-pressed={statusFilter === key} onClick={() => setStatusFilter(statusFilter === key ? '' : key)}><strong>{inventory.totals[key]}</strong><span>{inventory.status_labels[key] ?? key}</span></button>)}</div>
        <div className="inventory-filters">
          <div className="search"><span>⌕</span><input aria-label="Filtrar inventario" placeholder="Nombre, key o locale" value={text} onChange={(event) => setText(event.target.value)} /></div>
          <label><span className="sr-only">Prioridad</span><select aria-label="Prioridad" value={priorityFilter} onChange={(event) => setPriorityFilter(event.target.value)}><option value="">Toda prioridad</option>{priorities.map((value) => <option key={value}>{value}</option>)}</select></label>
          <label><span className="sr-only">Categoría</span><select aria-label="Categoría" value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}><option value="">Toda categoría</option>{categories.map((value) => <option key={value}>{value}</option>)}</select></label>
          {(statusFilter || priorityFilter || categoryFilter || text) && <button className="text-button" onClick={() => { setStatusFilter(''); setPriorityFilter(''); setCategoryFilter(''); setText('') }}>Quitar filtros</button>}
          <span className="filter-count">{visible.length} de {rows.length}</span>
        </div>
        <div className="inventory-table-wrap">
          <table className="inventory-table">
            <thead><tr><th className="col-check"><input type="checkbox" aria-label="Seleccionar visibles" checked={allVisibleSelected} onChange={() => setSelected((current) => { const next = new Set(current); visible.forEach((row) => allVisibleSelected ? next.delete(rowId(row)) : next.add(rowId(row))); return next })} /></th><th>Notificación</th><th>Prioridad</th><th>Estado</th><th>Idioma</th><th>Trato</th><th>Hallazgos</th><th>Local</th></tr></thead>
            <tbody>{visible.map((row) => {
              const id = rowId(row), open = expanded.has(id), local = localLabel(row)
              return <Fragment key={id}>
                <tr className={`${selected.has(id) ? 'selected' : ''} ${open ? 'open' : ''}`}>
                  <td className="col-check"><input type="checkbox" aria-label={`Seleccionar ${row.nombre_es || row.name}`} checked={selected.has(id)} onChange={() => setSelected((current) => toggle(current, id))} /></td>
                  <td><button className="row-toggle" aria-expanded={open} aria-label={`Ver hallazgos de ${row.nombre_es || row.name}`} onClick={() => setExpanded((current) => toggle(current, id))}><span className="caret">{open ? '▾' : '▸'}</span><span className="row-name"><strong>{row.nombre_es || row.name}</strong><code>{row.key} · {row.locale}</code></span></button></td>
                  <td><span className={`priority ${row.prioridad.toLocaleLowerCase()}`}>{row.prioridad || '—'}</span></td>
                  <td><span className={`status-badge ${row.status}`}>{row.status_label || row.status}</span>{row.customized && <small className="status-note">Personalizada</small>}</td>
                  <td>{LANGUAGE_LABELS[row.language] ?? row.language}</td>
                  <td>{row.treatment || '—'}</td>
                  <td><span className={row.errors ? 'count-error' : 'muted'}>{row.errors} err.</span> · <span className={row.warnings ? 'count-warning' : 'muted'}>{row.warnings} adv.</span></td>
                  <td>{local ? <span className="local-state"><span className={`local-chip ${local.kind}`}>{local.text}</span>{row.local && <button className="text-button" onClick={() => onOpenTemplate(row.local!.internal_id)}>Abrir</button>}</span> : <span className="muted">—</span>}</td>
                </tr>
                {open && <tr className="finding-row"><td /><td colSpan={7}>{row.subject && <p className="finding-subject"><strong>Asunto:</strong> {row.subject}</p>}<FindingsList findings={row.findings} /></td></tr>}
              </Fragment>
            })}{!visible.length && <tr><td colSpan={8}><Empty title="Sin coincidencias" text="Probá con otros filtros." /></td></tr>}</tbody>
          </table>
        </div>
        <footer className="inventory-footer">
          <strong>{importable.length} seleccionada(s)</strong>
          <label className="inline-select"><span>Base</span><select value={base} onChange={(event) => setBase(event.target.value as typeof base)}><option value="auto">Automática (personalizada si existe)</option><option value="standard">Estándar</option><option value="custom">Personalizada</option></select></label>
          <label className="inline-select"><span>Duplicadas</span><select value={strategy} onChange={(event) => setStrategy(event.target.value as typeof strategy)}><option value="skip">Omitir</option><option value="replace">Reemplazar</option><option value="copy">Importar como copia</option></select></label>
          {strategy === 'replace' && replacing > 0 && <span className="danger-text">Se perderán {replacing} adaptación(es).</span>}
          <span className="action-spacer" />
          {importable.length > 0 && <button className="text-button" onClick={() => setSelected(new Set())}>Limpiar selección</button>}
          <button className="button primary" disabled={!importable.length || Boolean(busy)} onClick={() => void importSelected()}><Icon name="upload" />{busy === 'import' ? 'Importando…' : 'Importar para diseñar'}</button>
        </footer>
      </>}
    </section>
  </main>
}
