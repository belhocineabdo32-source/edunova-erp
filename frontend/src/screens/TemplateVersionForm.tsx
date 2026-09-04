import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type TemplateVersionItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-045 T1 — Template Version form (schema-driven definition, TQ1).
// JSON textareas for the structured parts; the backend re-validates the
// allowed schema, bindings, capabilities, asset refs and localization
// variants (published versions are immutable — edit is DRAFT-only).
const DEFAULT_SCHEMA = '{\n  "name": {"type": "str", "required": true}\n}'
const DEFAULT_BINDINGS = '{}'
const DEFAULT_CAPS = '["html", "print"]'
const DEFAULT_ASSETS = '[]'
const DEFAULT_LOCALES = '{"en": {"direction": "ltr", "default": true}}'
const DEFAULT_BODY = '<html><body><h1>Sample Document</h1><p>{{ data.name }}</p></body></html>'

function parseJson(value: string, _label: string): unknown | null {
  if (value.trim() === '') return null
  try {
    return JSON.parse(value)
  } catch {
    return undefined // marker for invalid
  }
}

export default function TemplateVersionForm() {
  const { templateId, number } = useParams<{ templateId: string; number?: string }>()
  const isEdit = number !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()

  const requiredPermission = 'template.update'
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [body, setBody] = useState(DEFAULT_BODY)
  const [schema, setSchema] = useState(DEFAULT_SCHEMA)
  const [bindings, setBindings] = useState(DEFAULT_BINDINGS)
  const [caps, setCaps] = useState(DEFAULT_CAPS)
  const [assets, setAssets] = useState(DEFAULT_ASSETS)
  const [locales, setLocales] = useState(DEFAULT_LOCALES)
  const [initial, setInitial] = useState<TemplateVersionItem | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !number) return
    const load = async () => {
      setError(null)
      const r = await api.get<TemplateVersionItem>(`/api/v1/templates/${templateId}/versions/${number}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Version not found')
        return
      }
      setInitial(r.data)
      const d = r.data.definition
      if (d) {
        setBody(d.body_html)
        setSchema(JSON.stringify(d.allowed_schema, null, 2))
        setBindings(JSON.stringify(d.bindings, null, 2))
        setCaps(JSON.stringify(d.output_capabilities, null, 2))
        setAssets(JSON.stringify(d.asset_refs, null, 2))
        setLocales(JSON.stringify(d.localization_variants, null, 2))
      }
    }
    void load()
  }, [isEdit, number, templateId])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!body.trim()) {
      setError('Template body is required.')
      return
    }
    const parsed = {
      allowed_schema: parseJson(schema, 'allowed schema'),
      bindings: parseJson(bindings, 'bindings'),
      output_capabilities: parseJson(caps, 'output capabilities'),
      asset_refs: parseJson(assets, 'asset refs'),
      localization_variants: parseJson(locales, 'localization variants'),
    }
    for (const [label, value] of Object.entries(parsed)) {
      if (value === undefined) {
        setError(`Invalid JSON in ${label}.`)
        return
      }
    }
    setBusy(true)
    const payload = {
      body_html: body,
      allowed_schema: parsed.allowed_schema ?? {},
      bindings: parsed.bindings ?? {},
      output_capabilities: parsed.output_capabilities ?? ['html', 'print'],
      asset_refs: parsed.asset_refs ?? [],
      localization_variants: parsed.localization_variants ?? {},
    }
    const r = isEdit
      ? await api.put<TemplateVersionItem>(`/api/v1/templates/${templateId}/versions/${number}`, payload)
      : await api.post<TemplateVersionItem>(`/api/v1/templates/${templateId}/versions`, payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save version' : 'Failed to create version'))
      return
    }
    navigate(`/templates/${templateId}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading version…" />

  return (
    <div>
      <Link to={`/templates/${templateId}`}>← Versions</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? `Edit version ${number}` : 'New version'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="field" style={{ marginBottom: 12 }}>
          <label className="label" htmlFor="body_html">Body (sandboxed Jinja — only `data`, `bindings`, `locale` are available)</label>
          <textarea id="body_html" className="input" style={{ width: '100%', minHeight: 140, fontFamily: 'monospace' }} value={body} onChange={(e) => setBody(e.target.value)} />
        </div>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="allowed_schema">Allowed schema (JSON)</label>
            <textarea id="allowed_schema" className="input" style={{ width: '100%', minHeight: 120, fontFamily: 'monospace' }} value={schema} onChange={(e) => setSchema(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="bindings">Bindings (JSON: name → schema path)</label>
            <textarea id="bindings" className="input" style={{ width: '100%', minHeight: 120, fontFamily: 'monospace' }} value={bindings} onChange={(e) => setBindings(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="caps">Output capabilities (JSON)</label>
            <textarea id="caps" className="input" style={{ width: '100%', minHeight: 60, fontFamily: 'monospace' }} value={caps} onChange={(e) => setCaps(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="assets">Asset refs (JSON — controlled references only)</label>
            <textarea id="assets" className="input" style={{ width: '100%', minHeight: 60, fontFamily: 'monospace' }} value={assets} onChange={(e) => setAssets(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="locales">Localization variants (JSON: locale → {'{direction, labels, default}'})</label>
            <textarea id="locales" className="input" style={{ width: '100%', minHeight: 120, fontFamily: 'monospace' }} value={locales} onChange={(e) => setLocales(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save version' : 'Create version'}
          </button>
          <Link className="btn btn-secondary" to={`/templates/${templateId}`}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
