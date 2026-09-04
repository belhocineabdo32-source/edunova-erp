import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type ReportConfig, type ReportConfigPayload, type TemplateItem, type TemplateVersionItem } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-045 T2 — generic Report / Operational Form configuration form.
// References a published Template version + a Typed Data Source.
export default function ConfigForm({ category }: { category: 'reports' | 'operational-forms' }) {
  const { itemId } = useParams<{ itemId?: string }>()
  const isEdit = itemId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()
  const perm = category === 'reports' ? 'report' : 'operational_form'
  const requiredPermission = isEdit ? `${perm}.update` : `${perm}.create`
  const canAct = user?.permissions?.includes(requiredPermission) ?? false

  const [code, setName] = useState('')
  const [name, setFullName] = useState('')
  const [dataSourceCode, setDataSourceCode] = useState('')
  const [templateId, setTemplateId] = useState('')
  const [templateVersion, setTemplateVersion] = useState('1')
  const [defaults, setDefaults] = useState('{}')
  const [excelSchema, setExcelSchema] = useState('')
  const [isActive, setIsActive] = useState('true')
  const [templates, setTemplates] = useState<TemplateItem[]>([])
  const [versions, setVersions] = useState<TemplateVersionItem[]>([])
  const [initial, setInitial] = useState<ReportConfig | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const loadRefs = async () => {
      const [t] = await Promise.all([
        api.get<TemplateItem[]>('/api/v1/templates'),
      ])
      if (t.ok) setTemplates(t.data ?? [])
    }
    void loadRefs()
  }, [])

  useEffect(() => {
    if (!templateId) {
      setVersions([])
      return
    }
    const loadVersions = async () => {
      const r = await api.get<TemplateVersionItem[]>(`/api/v1/templates/${templateId}/versions`)
      if (r.ok) setVersions((r.data ?? []).filter((v) => v.status === 'PUBLISHED'))
    }
    void loadVersions()
  }, [templateId])

  useEffect(() => {
    if (!isEdit || !itemId) return
    const load = async () => {
      setError(null)
      const r = await api.get<ReportConfig>(`/api/v1/${category}/${itemId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Not found')
        return
      }
      setInitial(r.data)
      setName(r.data.code)
      setFullName(r.data.name)
      setDataSourceCode(r.data.data_source_code)
      setTemplateId(r.data.template_id)
      setTemplateVersion(String(r.data.template_version))
      setDefaults(JSON.stringify(r.data.default_parameters ?? {}, null, 2))
      setExcelSchema(r.data.excel_schema ? JSON.stringify(r.data.excel_schema, null, 2) : '')
      setIsActive(r.data.is_active ? 'true' : 'false')
    }
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isEdit, itemId, category])

  if (!canAct) {
    return <EmptyState title="No access" hint={permissionDenied(requiredPermission, { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    let parsedDefaults: Record<string, unknown> = {}
    let parsedExcel: unknown = undefined
    try {
      parsedDefaults = defaults.trim() === '' ? {} : JSON.parse(defaults)
    } catch {
      setError('Invalid JSON in default parameters.')
      return
    }
    if (excelSchema.trim() !== '') {
      try {
        parsedExcel = JSON.parse(excelSchema)
      } catch {
        setError('Invalid JSON in Excel schema.')
        return
      }
    }
    const payload: ReportConfigPayload = {
      code,
      name,
      data_source_code: dataSourceCode,
      template_id: templateId,
      template_version: Number(templateVersion),
      default_parameters: parsedDefaults,
      excel_schema: parsedExcel,
      is_active: isActive === 'true',
    }
    setBusy(true)
    const r = isEdit
      ? await api.put<ReportConfig>(`/api/v1/${category}/${itemId}`, payload)
      : await api.post<ReportConfig>(`/api/v1/${category}`, payload)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to save')
      return
    }
    navigate(`/${category}`, { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading…" />

  return (
    <div>
      <Link to={`/${category}`}>← {category === 'reports' ? 'Reports' : 'Operational Forms'}</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit' : 'New'} {category === 'reports' ? 'Report' : 'Operational Form'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="code">Code</label>
            <input id="code" className="input" style={{ width: '100%' }} maxLength={50} value={code} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" style={{ width: '100%' }} maxLength={100} value={name} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="data_source_code">Data source</label>
            <input id="data_source_code" className="input" style={{ width: '100%' }} maxLength={100} value={dataSourceCode} onChange={(e) => setDataSourceCode(e.target.value)} />
            <p className="text-muted" role="note" style={{ marginTop: 4 }}>Built-ins: enrollment.student_roster · academic.group_list · academic.level_list · finance.payment_list · attendance.roster_sheet</p>
          </div>
          <div className="field">
            <label className="label" htmlFor="template_id">Template</label>
            <select id="template_id" className="select" style={{ width: '100%' }} value={templateId} onChange={(e) => { setTemplateId(e.target.value); setTemplateVersion('1') }}>
              <option value="">Select template</option>
              {templates.map((t) => <option key={t.id} value={t.id}>{t.code} · {t.name}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="template_version">Template version</label>
            <select id="template_version" className="select" style={{ width: '100%' }} value={templateVersion} onChange={(e) => setTemplateVersion(e.target.value)}>
              {versions.map((v) => <option key={v.number} value={v.number}>v{v.number} ({v.status})</option>)}
              {versions.length === 0 ? <option value="1">v1</option> : null}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="is_active">Status</label>
            <select id="is_active" className="select" style={{ width: '100%' }} value={isActive} onChange={(e) => setIsActive(e.target.value)}>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="defaults">Default parameters (JSON, optional)</label>
            <textarea id="defaults" className="input" style={{ width: '100%', minHeight: 90, fontFamily: 'monospace' }} value={defaults} onChange={(e) => setDefaults(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="excel_schema">Excel schema (JSON, optional — controlled formulas only)</label>
            <textarea id="excel_schema" className="input" style={{ width: '100%', minHeight: 90, fontFamily: 'monospace' }} value={excelSchema} onChange={(e) => setExcelSchema(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save' : 'Create'}
          </button>
          <Link className="btn btn-secondary" to={`/${category}`}>Cancel</Link>
        </div>
      </form>
    </div>
  )
}
