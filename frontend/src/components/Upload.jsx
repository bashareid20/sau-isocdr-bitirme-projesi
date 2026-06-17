import { useState, useRef, useCallback, useEffect } from 'react'
import { motion } from 'framer-motion'

const FILE_TYPE_ICONS = {
  '.pdf': '📄',
  '.docx': '📝',
  '.xlsx': '📊',
  '.pptx': '📽',
  '.png': '🖼',
  '.jpg': '🖼',
  '.jpeg': '🖼',
  '.gif': '🖼',
  '.bmp': '🖼',
  '.tiff': '🖼',
}

const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.xlsx', '.pptx', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff']

const PIPELINE_STAGES = [
  { id: 'init', label: 'Initializing secure container', minProgress: 0 },
  { id: 'isolate', label: 'Isolating file', minProgress: 15 },
  { id: 'deconstruct', label: 'Deconstructing document', minProgress: 35 },
  { id: 'sanitize', label: 'Removing malicious payloads', minProgress: 55 },
  { id: 'rebuild', label: 'Rebuilding trusted output', minProgress: 75 },
  { id: 'neutral', label: 'Threat neutralized', minProgress: 100 },
]

const STATUS_LOG_LINES = {
  queued: ['[iso] queue_depth=1 priority=normal', '[ctr] provisioning ephemeral sandbox…'],
  quarantined: ['[qtn] blob sealed → vault:/quarantine', '[net] egress=disabled policy=strict'],
  processing: ['[anl] structural fingerprinting…', '[sig] heuristic pass: active-content scan'],
  deconstructing: ['[dcon] unpacking streams / ole / xml trees', '[map] surface reduction: trust-boundary'],
  sanitizing: ['[cdr] stripping macros, scripts, embedded executables', '[pol] whitelist-only reconstruction path'],
  reconstructing: ['[out] assembling sanitized artifact', '[hsh] computing integrity manifest'],
  completed: ['[ok] pipeline closed — artifact attested', '[iso] release channel: download ready'],
  failed: ['[err] pipeline halted — operator review required'],
}

const STATUS_AI_LINES = {
  queued: 'Workload accepted. Preparing an isolated execution boundary with no outbound connectivity.',
  quarantined: 'File quarantined at rest. Zero-Trust posture engaged: treat content as hostile until reconstructed.',
  processing: 'Deep structural analysis in progress. Binary and XML surfaces are being mapped for active vectors.',
  deconstructing:
    'Potential active scripting behavior is being disarmed. Components are validated before inclusion in output.',
  sanitizing:
    'Malicious or ambiguous payloads are being removed. IsoCDR reconstructs a trusted version with executable logic stripped.',
  reconstructing:
    'Sanitized primitives are being reassembled. Visual fidelity is preserved; execution paths are eliminated.',
  completed:
    'Sanitization complete. The output is a deterministic, inert document suitable for downstream trust domains.',
  failed: 'Processing did not complete. The object remains isolated; review logs and reattempt with a supported artifact.',
}

function formatBytes(bytes) {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function getFileIcon(filename) {
  const ext = '.' + filename.split('.').pop().toLowerCase()
  return FILE_TYPE_ICONS[ext] || '📄'
}

function getSeverityClass(score) {
  if (score <= 10) return 'low'
  if (score <= 40) return 'medium'
  return 'high'
}

function stageIndexForStatus(status, progress) {
  if (status === 'failed') return 0
  if (status === 'completed') return PIPELINE_STAGES.length - 1
  const p = progress ?? 0
  for (let i = PIPELINE_STAGES.length - 1; i >= 0; i--) {
    if (p >= PIPELINE_STAGES[i].minProgress) return i
  }
  return 0
}

function appendLogs(prev, status) {
  const lines = STATUS_LOG_LINES[status]
  if (!lines?.length) return prev
  const stamp = () => new Date().toISOString().split('T')[1].slice(0, 12)
  const next = [...(prev || [])]
  for (const line of lines) {
    const entry = `${stamp()} ${line}`
    if (!next.includes(entry)) next.push(entry)
  }
  return next.slice(-80)
}

function ThreatReport({ report }) {
  if (!report || report.total_threats === 0) {
    return (
      <div className="threat-report">
        <div className="threat-report-header">
          <span style={{ fontSize: '1.5rem' }}>✓</span>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--accent-green)' }}>No Threats Detected</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Artifact passed structural invariants</div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="threat-report">
      <div className="threat-report-header">
        <span className={`risk-score ${getSeverityClass(report.risk_score)}`}>{report.risk_score.toFixed(0)}</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600 }}>
            Risk score — {report.total_threats} finding{report.total_threats > 1 ? 's' : ''} neutralized
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Max severity:{' '}
            <span className={`severity-${report.max_severity}`}>{report.max_severity?.toUpperCase()}</span>
          </div>
        </div>
      </div>
      <ul className="threat-list">
        {report.threats?.slice(0, 8).map((threat, idx) => (
          <li key={idx} className={`threat-item ${threat.severity}`}>
            <span
              className="threat-type-badge"
              style={{
                background:
                  threat.severity === 'critical'
                    ? 'var(--accent-red-dim)'
                    : threat.severity === 'high'
                      ? 'var(--accent-orange-dim)'
                      : threat.severity === 'medium'
                        ? 'var(--accent-blue-dim)'
                        : 'var(--accent-green-dim)',
                color:
                  threat.severity === 'critical'
                    ? 'var(--accent-red)'
                    : threat.severity === 'high'
                      ? 'var(--accent-orange)'
                      : threat.severity === 'medium'
                        ? 'var(--accent-blue)'
                        : 'var(--accent-green)',
              }}
            >
              {threat.threat_type}
            </span>
            <span style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', flex: 1 }}>{threat.description}</span>
            <span
              style={{
                fontSize: '0.7rem',
                color: 'var(--accent-green)',
                fontFamily: 'var(--font-mono)',
                textTransform: 'uppercase',
              }}
            >
              {threat.action_taken}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function TerminalPane({ lines }) {
  const ref = useRef(null)
  useEffect(() => {
    if (ref.current) ref.current.scrollTop = ref.current.scrollHeight
  }, [lines])

  return (
    <div className="cdr-terminal">
      <div className="cdr-terminal-head">
        <span className="cdr-terminal-dot" />
        <span className="cdr-terminal-dot cdr-terminal-dim" />
        <span className="cdr-terminal-title">iso-engine · live trace</span>
      </div>
      <pre className="cdr-terminal-body" ref={ref}>
        {lines.map((ln, i) => (
          <span key={i} className="cdr-terminal-line">
            {ln}
            {'\n'}
          </span>
        ))}
      </pre>
    </div>
  )
}

function StageRail({ status, progress }) {
  const idx = stageIndexForStatus(status, progress)
  return (
    <div className="cdr-stage-rail">
      {PIPELINE_STAGES.map((s, i) => {
        const done = i < idx || status === 'completed'
        const active = i === idx && status !== 'completed' && status !== 'failed'
        return (
          <div key={s.id} className={`cdr-stage ${done ? 'done' : ''} ${active ? 'active' : ''}`}>
            <div className="cdr-stage-node">{done ? '✓' : active ? <span className="cdr-stage-pulse" /> : i + 1}</div>
            <div className="cdr-stage-meta">
              <span className="cdr-stage-label">{s.label}</span>
            </div>
            {i < PIPELINE_STAGES.length - 1 ? <div className="cdr-stage-connector" /> : null}
          </div>
        )
      })}
    </div>
  )
}

function ProcessingCard({ upload, apiBase }) {
  const handleDownload = () => {
    const pid = upload.serverProcessId || upload.result?.process_id
    if (pid) window.open(`${apiBase}/api/download/${pid}`, '_blank')
  }

  const isComplete = upload.status === 'completed'
  const isFailed = upload.status === 'failed'
  const isProcessing = !isComplete && !isFailed

  return (
    <motion.div
      layout
      className="processing-card cdr-process-card"
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: 'spring', stiffness: 280, damping: 28 }}
    >
      <div className="processing-header">
        <div className="file-info">
          <div
            className="file-icon"
            style={{
              background: isComplete ? 'var(--accent-green-dim)' : isFailed ? 'var(--accent-red-dim)' : 'var(--accent-blue-dim)',
            }}
          >
            {getFileIcon(upload.filename)}
          </div>
          <div>
            <div className="file-name">{upload.filename}</div>
            <div className="file-size">{formatBytes(upload.fileSize)}</div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <span className={`status-badge ${upload.status}`}>
            {isProcessing && <span className="spinner" style={{ width: 12, height: 12 }} />}
            {upload.status}
          </span>
          {isComplete && (
            <button className="btn btn-primary" onClick={handleDownload} style={{ padding: '6px 14px', fontSize: '0.8rem' }}>
              Download
            </button>
          )}
        </div>
      </div>

      {isProcessing && (
        <>
          <div className="cdr-ai-insight">
            <span className="cdr-ai-label">IsoAI</span>
            <p>{upload.aiInsight || STATUS_AI_LINES[upload.status] || STATUS_AI_LINES.processing}</p>
          </div>
          <StageRail status={upload.status} progress={upload.progress} />
          <div className="progress-container">
            <div className="progress-bar-wrapper">
              <motion.div
                className="progress-bar"
                initial={false}
                animate={{ width: `${upload.progress || 0}%` }}
                transition={{ type: 'spring', stiffness: 120, damping: 18 }}
              />
            </div>
            <div className="progress-text">
              <span className="progress-status">{upload.message || 'Processing…'}</span>
              <span className="progress-percent">{(upload.progress || 0).toFixed(0)}%</span>
            </div>
          </div>
          <div className="cdr-process-split">
            <TerminalPane lines={upload.terminalLogs || []} />
            <div className="cdr-radar">
              <div className="cdr-radar-ring" />
              <div className="cdr-radar-sweep" />
              <span className="cdr-radar-caption">Live scan</span>
            </div>
          </div>
        </>
      )}

      {isComplete && upload.result && (
        <>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: '12px',
              margin: '1rem 0',
              padding: '1rem',
              background: 'var(--bg-tertiary)',
              borderRadius: 'var(--radius-md)',
            }}
          >
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 4 }}>
                Processing time
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>{upload.result.processing_time_seconds?.toFixed(2)}s</div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 4 }}>
                Original hash
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                {upload.result.original_hash?.slice(0, 16)}…
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 4 }}>
                Clean hash
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--accent-cyan)' }}>
                {upload.result.sanitized_hash?.slice(0, 16)}…
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 4 }}>
                Size change
              </div>
              <div style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>
                {formatBytes(upload.result.original_size)} → {formatBytes(upload.result.sanitized_size || 0)}
              </div>
            </div>
          </div>
          <ThreatReport report={upload.result.threat_report} />
        </>
      )}

      {isFailed && (
        <div style={{ padding: '1rem', background: 'var(--accent-red-dim)', borderRadius: 'var(--radius-md)', marginTop: '0.5rem' }}>
          <span style={{ color: 'var(--accent-red)' }}>{upload.message || 'Processing failed'}</span>
        </div>
      )}
    </motion.div>
  )
}

export default function Upload({ apiBase, activeUploads, addActiveUpload, updateUpload, setAssistContext }) {
  const [isDragOver, setIsDragOver] = useState(false)
  const fileInputRef = useRef(null)

  const pollStatus = useCallback(
    (clientId, serverId) => {
      const maxAttempts = 60
      let attempt = 0

      const poll = async () => {
        try {
          const response = await fetch(`${apiBase}/api/status/${serverId}`)
          if (!response.ok) throw new Error('Status check failed')

          const data = await response.json()
          const result = data.data

          const statusMap = {
            queued: { progress: 12, message: 'Queued inside orchestrator…' },
            quarantined: { progress: 18, message: 'Object sealed in quarantine vault…' },
            processing: { progress: 32, message: 'Deep structural analysis…' },
            deconstructing: { progress: 48, message: 'Deconstructing document surfaces…' },
            sanitizing: { progress: 66, message: 'Neutralizing active threat primitives…' },
            reconstructing: { progress: 86, message: 'Rebuilding attested clean artifact…' },
            completed: { progress: 100, message: 'Threat surface eliminated — artifact ready.' },
            failed: { progress: 0, message: 'Processing failed' },
          }

          const statusInfo = statusMap[result.status] || { progress: 50, message: result.status }

          updateUpload(clientId, {
            status: result.status,
            progress: statusInfo.progress,
            message: statusInfo.message,
            result: result.status === 'completed' || result.status === 'failed' ? result : null,
            terminalLogs: (logs) => appendLogs(logs, result.status),
            aiInsight: STATUS_AI_LINES[result.status] || STATUS_AI_LINES.processing,
          })

          if (result.status === 'completed' || result.status === 'failed') {
            return
          }

          attempt++
          if (attempt < maxAttempts) {
            setTimeout(poll, 1000)
          } else {
            updateUpload(clientId, {
              status: 'failed',
              message: 'Processing timeout',
              terminalLogs: (logs) => appendLogs(logs, 'failed'),
            })
          }
        } catch {
          attempt++
          if (attempt < maxAttempts) {
            setTimeout(poll, 2000)
          }
        }
      }

      setTimeout(poll, 500)
    },
    [apiBase, updateUpload]
  )

  const handleUpload = useCallback(
    async (file) => {
      const clientId = crypto.randomUUID()
      const seedLogs = appendLogs([], 'queued')
      const upload = {
        clientId,
        serverProcessId: null,
        filename: file.name,
        fileSize: file.size,
        status: 'queued',
        progress: 5,
        message: 'Initializing secure pipeline…',
        result: null,
        terminalLogs: seedLogs,
        aiInsight: STATUS_AI_LINES.queued,
      }
      addActiveUpload(upload)
      setAssistContext((c) => ({
        ...c,
        filename: file.name,
        file_type: '.' + file.name.split('.').pop().toLowerCase(),
      }))

      try {
        const formData = new FormData()
        formData.append('file', file)

        updateUpload(clientId, {
          progress: 12,
          message: 'Uploading artifact to quarantine plane…',
        })

        const response = await fetch(`${apiBase}/api/upload`, {
          method: 'POST',
          body: formData,
        })

        if (!response.ok) {
          const err = await response.json().catch(() => ({ detail: 'Upload failed' }))
          throw new Error(err.detail || 'Upload failed')
        }

        const data = await response.json()
        const serverProcessId = data.data?.process_id

        if (serverProcessId) {
          updateUpload(clientId, {
            serverProcessId,
            status: 'processing',
            progress: 22,
            message: 'Isolated container online — ingesting object…',
            terminalLogs: (logs) => appendLogs(logs || seedLogs, 'quarantined'),
            aiInsight: STATUS_AI_LINES.quarantined,
          })
          pollStatus(clientId, serverProcessId)
        }
      } catch (err) {
        updateUpload(clientId, {
          status: 'failed',
          message: err.message,
          progress: 0,
          terminalLogs: (logs) => appendLogs(logs || seedLogs, 'failed'),
          aiInsight: STATUS_AI_LINES.failed,
        })
      }
    },
    [apiBase, addActiveUpload, updateUpload, pollStatus, setAssistContext]
  )

  const handleFiles = useCallback(
    (files) => {
      Array.from(files).forEach((file) => {
        const ext = '.' + file.name.split('.').pop().toLowerCase()
        if (ALLOWED_EXTENSIONS.includes(ext)) {
          handleUpload(file)
        }
      })
    },
    [handleUpload]
  )

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault()
      setIsDragOver(false)
      handleFiles(e.dataTransfer.files)
    },
    [handleFiles]
  )

  const handleDragOver = (e) => {
    e.preventDefault()
    setIsDragOver(true)
  }
  const handleDragLeave = () => setIsDragOver(false)

  return (
    <div>
      <motion.section
        className="hero-cdr"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
      >
        <p className="hero-kicker">Zero-Trust Content Disarm & Reconstruction</p>
        <h1 className="hero-headline">
          Trust Nothing.
          <span className="hero-headline-accent"> Rebuild Everything.</span>
        </h1>
        <p className="hero-lede">
          IsoCDR isolates every artifact inside a non-networked sandbox, strips executable surfaces, and emits an attested clean
          document—enterprise CDR without blind trust.
        </p>
      </motion.section>

      <div className="section-header">
        <div>
          <h1 className="section-title">Secure upload</h1>
          <p className="section-subtitle">Ingest → quarantine → deconstruct → neutralize → release</p>
        </div>
      </div>

      <motion.div
        className={`upload-zone ${isDragOver ? 'drag-over' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => fileInputRef.current?.click()}
        whileHover={{ scale: 1.005 }}
        transition={{ type: 'spring', stiffness: 400, damping: 30 }}
      >
        <div className="upload-icon">⬡</div>
        <div className="upload-title">Deploy file into isolation plane</div>
        <div className="upload-subtitle">Drag-and-drop or select. Processing is deterministic, logged, and container-bound.</div>
        <div className="upload-formats">
          {ALLOWED_EXTENSIONS.map((ext) => (
            <span key={ext} className="format-badge">
              {ext}
            </span>
          ))}
        </div>
        <input
          ref={fileInputRef}
          type="file"
          style={{ display: 'none' }}
          accept={ALLOWED_EXTENSIONS.join(',')}
          multiple
          onChange={(e) => handleFiles(e.target.files)}
        />
      </motion.div>

      {activeUploads.length > 0 && (
        <div style={{ marginTop: '2rem' }}>
          <h2 className="queue-title">
            <span className="queue-glow">Operations queue</span>
            <span className="queue-count">{activeUploads.length}</span>
          </h2>
          {activeUploads.map((upload) => (
            <ProcessingCard key={upload.clientId} upload={upload} apiBase={apiBase} />
          ))}
        </div>
      )}

      {activeUploads.length === 0 && (
        <div className="empty-state" style={{ marginTop: '2rem' }}>
          <div className="empty-state-icon">◇</div>
          <p>No active operations</p>
          <p style={{ fontSize: '0.8rem', marginTop: '0.5rem' }}>Upload an artifact to initiate the CDR pipeline.</p>
        </div>
      )}
    </div>
  )
}
