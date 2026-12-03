import { useEffect, useMemo, useState } from 'react'
import { ApiRequestCancelled, api } from './api'
import { sanitizeHtml } from './sanitizeHtml'
import type { Outline, OutlineChain, OutlineLoop, PreviewSource, StructureComparison, TemplateLogic, TemplatePreview } from './types'
import { Empty, FindingsList, Icon } from './ui'

type Item = { kind: 'chain'; id: number; chain: OutlineChain } | { kind: 'loop'; id: number; loop: OutlineLoop }
type SampleRow = { name: string; value: string }
type Choices = Record<number, number>

const SOURCE_LABELS: Record<PreviewSource, string> = { original: 'Original', result: 'Adaptación', default: 'Por defecto de ISC' }

function itemsOf(outline: Outline, parent: string): Item[] {
  const own = (path: string[]) => (path[path.length - 1] ?? '') === parent
  return [
    ...outline.chains.filter((chain) => own(chain.path)).map((chain): Item => ({ kind: 'chain', id: chain.id, chain })),
    ...outline.loops.filter((loop) => own(loop.path)).map((loop): Item => ({ kind: 'loop', id: loop.id, loop })),
  ].sort((a, b) => a.id - b.id)
}

function Tree({ outline, parent, choices, onChoose, scope = 'body' }: { outline: Outline; parent: string; choices: Choices; onChoose: (chainId: number, branch: number) => void; scope?: string }) {
  const items = itemsOf(outline, parent)
  if (!items.length) return null
  return <div className="logic-tree">{items.map((item) => {
    if (item.kind === 'loop') return <div className="logic-loop" key={`loop-${item.id}`}><div className="logic-loop-head"><span className="logic-tag">Bucle {item.id}</span><code>#foreach({item.loop.header})</code></div><Tree outline={outline} parent={`foreach${item.id}`} choices={choices} onChoose={onChoose} scope={scope} /></div>
    const { chain } = item, selected = choices[chain.id] ?? 0
    return <fieldset className="logic-chain" key={`chain-${chain.id}`}>
      <legend><span className="logic-tag">Condicional {chain.id}</span></legend>
      {chain.branches.map((branch) => <div className={`logic-branch ${selected === branch.index ? 'active' : ''}`} key={branch.index}>
        <label className="logic-branch-radio"><input type="radio" name={`${scope}-chain-${chain.id}`} checked={selected === branch.index} onChange={() => onChoose(chain.id, branch.index)} />
          <span><span className="logic-keyword">{branch.keyword === 'if' ? '#if' : branch.keyword === 'elseif' ? '#elseif' : '#else'}</span>{branch.condition && <code className="logic-condition">{branch.condition}</code>}</span></label>
        {chain.preview_text[branch.index] && <p className="logic-preview-text">{chain.preview_text[branch.index]}</p>}
        <Tree outline={outline} parent={`#${chain.id}.${branch.index}`} choices={choices} onChoose={onChoose} scope={scope} />
      </div>)}
      {!chain.has_else && <label className={`logic-branch-radio none ${selected === -1 ? 'active' : ''}`}><input type="radio" name={`${scope}-chain-${chain.id}`} checked={selected === -1} onChange={() => onChoose(chain.id, -1)} /><span>Ninguna (el condicional no tiene #else)</span></label>}
    </fieldset>
  })}</div>
}

function subjectText(html: string): string { return new DOMParser().parseFromString(html, 'text/html').body.textContent ?? '' }

function Comparison({ label, comparison }: { label: string; comparison: StructureComparison }) {
  return <div className={`comparison ${comparison.equivalent ? 'ok' : 'differs'}`}><Icon name={comparison.equivalent ? 'check' : 'warn'} /><div><strong>{label}: {comparison.equivalent ? 'estructura equivalente' : 'la estructura cambió'}</strong>{!comparison.equivalent && <ul>{comparison.differences.map((difference) => <li key={difference}>{difference}</li>)}</ul>}</div></div>
}

export function LogicPanel({ projectId, internalId, version }: { projectId: string; internalId: string; version: unknown }) {
  const [logic, setLogic] = useState<TemplateLogic | null>(null), [error, setError] = useState('')
  const [choices, setChoices] = useState<Choices>({}), [subjectChoices, setSubjectChoices] = useState<Choices>({}), [samples, setSamples] = useState<SampleRow[]>([]), [loopRepeat, setLoopRepeat] = useState(1), [showDefault, setShowDefault] = useState(false)
  const [previews, setPreviews] = useState<Partial<Record<PreviewSource, TemplatePreview | { error: string }>>>({})

  useEffect(() => {
    const controller = new AbortController()
    setError('')
    api.templateLogic(projectId, internalId, controller.signal).then((loaded) => {
      setLogic(loaded)
      // Conserva las elecciones previas válidas; las ramas nuevas arrancan en la primera.
      const keep = (outline: Outline) => (current: Choices) => Object.fromEntries(outline.chains.map((chain) => [chain.id, chain.id in current && current[chain.id] < chain.branches.length ? current[chain.id] : 0]))
      setChoices(keep(loaded.original.body_outline))
      setSubjectChoices(keep(loaded.original.subject_outline))
    }).catch((caught) => { if (!(caught instanceof ApiRequestCancelled)) { setLogic(null); setError((caught as Error).message) } })
    return () => controller.abort()
  }, [projectId, internalId, version])

  const sources = useMemo<PreviewSource[]>(() => {
    const list: PreviewSource[] = ['original']
    if (logic?.result) list.push('result')
    if (logic?.default_available && showDefault) list.push('default')
    return list
  }, [logic, showDefault])
  const sampleValues = useMemo(() => Object.fromEntries(samples.filter((row) => row.name.trim()).map((row) => [row.name.trim().replace(/^\$!?\{?|\}$/g, ''), row.value])), [samples])

  useEffect(() => {
    if (!logic) return
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      sources.forEach((source) => {
        api.templatePreview(projectId, internalId, source, choices, subjectChoices, sampleValues, loopRepeat, controller.signal)
          .then((rendered) => setPreviews((current) => ({ ...current, [source]: rendered })))
          .catch((caught) => { if (!(caught instanceof ApiRequestCancelled)) setPreviews((current) => ({ ...current, [source]: { error: (caught as Error).message } })) })
      })
    }, 250)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [logic, sources, choices, subjectChoices, sampleValues, loopRepeat, projectId, internalId])

  if (error) return <Empty title="No se pudo analizar la lógica" text={error} />
  if (!logic) return <Empty title="Analizando…" text="Leyendo los condicionales y bucles Velocity de la plantilla." />

  const outline = logic.original.body_outline, subjectOutline = logic.original.subject_outline
  const setAll = (mode: 'first' | 'last') => setChoices(Object.fromEntries(outline.chains.map((chain) => [chain.id, mode === 'first' ? 0 : chain.branches.length - 1])))
  const choose = (chainId: number, branch: number) => setChoices((current) => ({ ...current, [chainId]: branch }))
  const updateSample = (index: number, patch: Partial<SampleRow>) => setSamples((current) => current.map((row, rowIndex) => rowIndex === index ? { ...row, ...patch } : row))
  const total = outline.chains.length

  return <div className="logic-panel">
    <section className="logic-column logic-structure">
      <header className="logic-section-head"><div><span className="eyebrow">Estructura Velocity</span><h3>Condicionales y bucles</h3></div><div className="scenario-buttons"><button className="button secondary" disabled={!total} onClick={() => setAll('first')}>Primera rama en todo</button><button className="button secondary" disabled={!total} onClick={() => setAll('last')}>Última rama en todo</button></div></header>
      {!outline.ok && <div className="dialog-notice error">El cuerpo original no tiene una estructura válida: {outline.error}</div>}
      {outline.ok && !total && !outline.loops.length && <p className="muted">El cuerpo no tiene condicionales ni bucles: se muestra siempre igual.</p>}
      {outline.ok && <Tree outline={outline} parent="" choices={choices} onChoose={choose} />}
      {subjectOutline.ok && (subjectOutline.chains.length > 0 || subjectOutline.loops.length > 0) && <div className="subject-logic"><strong>Asunto</strong><Tree outline={subjectOutline} parent="" choices={subjectChoices} onChoose={(chainId, branch) => setSubjectChoices((current) => ({ ...current, [chainId]: branch }))} scope="subject" /></div>}
      <div className="sample-values">
        <div className="sample-head"><strong>Valores de ejemplo</strong><label className="inline-select"><span>Repetir bucles</span><select value={loopRepeat} onChange={(event) => setLoopRepeat(Number(event.target.value))}>{[1, 2, 3].map((count) => <option key={count} value={count}>{count} {count === 1 ? 'vez' : 'veces'}</option>)}</select></label></div>
        {samples.map((row, index) => <div className="sample-row" key={index}><input aria-label={`Variable ${index + 1}`} placeholder="variable (sin $)" value={row.name} onChange={(event) => updateSample(index, { name: event.target.value })} /><span>=</span><input aria-label={`Valor ${index + 1}`} placeholder="valor" value={row.value} onChange={(event) => updateSample(index, { value: event.target.value })} /><button type="button" className="icon-button" aria-label="Quitar valor de ejemplo" onClick={() => setSamples((current) => current.filter((_, rowIndex) => rowIndex !== index))}>×</button></div>)}
        <button type="button" className="text-button" onClick={() => setSamples((current) => [...current, { name: '', value: '' }])}>+ Agregar valor</button>
      </div>
    </section>

    <section className="logic-column logic-previews">
      <header className="logic-section-head"><div><span className="eyebrow">Vista previa con las ramas elegidas</span><h3>{sources.map((source) => SOURCE_LABELS[source]).join(' vs ')}</h3></div>{logic.default_available && <label className="switch"><input type="checkbox" checked={showDefault} onChange={(event) => setShowDefault(event.target.checked)} /><span>Comparar con la plantilla por defecto de ISC</span></label>}</header>
      {!logic.result && <div className="inline-info"><Icon name="spark" /><span>Todavía no hay adaptación: se muestra solo el original.</span></div>}
      <div className={`preview-columns cols-${sources.length}`}>{sources.map((source) => {
        const preview = previews[source]
        const failure = preview && 'error' in preview ? preview.error : preview && !preview.body.ok ? preview.body.error : ''
        return <div className="preview-column" key={source}>
          <div className="preview-version-label"><span className={source === 'result' ? 'adapted' : 'original'}>{SOURCE_LABELS[source]}</span><strong>{preview && !('error' in preview) ? subjectText(preview.subject.html) || 'Sin asunto' : '…'}</strong></div>
          {failure ? <div className="dialog-notice error">{failure}</div> : <iframe title={`Vista previa lógica: ${SOURCE_LABELS[source]}`} sandbox="" srcDoc={preview && !('error' in preview) ? sanitizeHtml(preview.body.html) : ''} />}
        </div>
      })}</div>
      <p className="preview-warning">Vista aislada: las variables aparecen resaltadas y solo se muestra la rama elegida de cada condicional.</p>
    </section>

    <section className="logic-column logic-checks">
      <header className="logic-section-head"><div><span className="eyebrow">Control automático</span><h3>Comparación y hallazgos</h3></div></header>
      {logic.comparison ? <div className="comparison-list"><Comparison label="Cuerpo" comparison={logic.comparison.body} /><Comparison label="Asunto" comparison={logic.comparison.subject} /></div> : <p className="muted">La comparación de estructura aparece cuando existe una adaptación.</p>}
      <div className="lint-grid">
        <div className="lint-block"><h4>Original <span>{logic.original.lint.errors} err. · {logic.original.lint.warnings} adv.</span></h4><FindingsList findings={logic.original.lint.findings} /></div>
        {logic.result && <div className="lint-block"><h4>Adaptación <span>{logic.result.lint.errors} err. · {logic.result.lint.warnings} adv.</span></h4><FindingsList findings={logic.result.lint.findings} /></div>}
      </div>
    </section>
  </div>
}
