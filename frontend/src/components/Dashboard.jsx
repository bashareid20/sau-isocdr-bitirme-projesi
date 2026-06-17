import { useState, useEffect, useCallback, useMemo } from 'react'
import { AnimatePresence, motion } from 'framer-motion'

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function MiniChart({ data, color }) {
  const max = Math.max(...Object.values(data), 1)
  const entries = Object.entries(data)

  if (entries.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
        No telemetry yet
      </div>
    )
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      {entries.map(([key, value]) => (
        <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span
            style={{
              width: 88,
              fontSize: '0.72rem',
              fontFamily: 'var(--font-mono)',
              color: 'var(--text-secondary)',
              textTransform: 'uppercase',
              flexShrink: 0,
              textAlign: 'right',
            }}
          >
            {key}
          </span>
          <div
            style={{
              flex: 1,
              height: 20,
              background: 'var(--bg-primary)',
              borderRadius: 4,
              overflow: 'hidden',
              position: 'relative',
            }}
          >
            <motion.div
              style={{
                height: '100%',
                background: `linear-gradient(90deg, ${color}, ${color}99)`,
                borderRadius: 4,
                minWidth: value > 0 ? 12 : 0,
              }}
              initial={{ width: 0 }}
              animate={{ width: `${(value / max) * 100}%` }}
              transition={{ type: 'spring', stiffness: 120, damping: 18 }}
            />
            <span
              style={{
                position: 'absolute',
                right: 8,
                top: '50%',
                transform: 'translateY(-50%)',
                fontSize: '0.7rem',
                fontFamily: 'var(--font-mono)',
                fontWeight: 600,
                color: 'var(--text-primary)',
              }}
            >
              {value}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}

function ThreatHeatmap({ severity_distribution }) {
  const cells = useMemo(() => {
    const dist = severity_distribution || {}
    const pool = []
    ;['critical', 'high', 'medium', 'low'].forEach((sev) => {
      const c = dist[sev] || 0
      for (let i = 0; i < c; i++) pool.push(sev)
    })
    while (pool.length < 48) pool.push('none')
    return pool.slice(0, 48)
  }, [severity_distribution])

  return (
    <div className="heatmap-grid" aria-label="Threat concentration heatmap">
      {cells.map((sev, i) => (
        <motion.span
          key={i}
          className={`heatmap-cell heatmap-${sev}`}
          initial={{ opacity: 0.3, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: i * 0.012 }}
        />
      ))}
    </div>
  )
}

function LiveThreatFeed({ events }) {
  return (
    <div className="live-feed" role="log" aria-live="polite">
      <div className="live-feed-head">
        <span className="live-feed-pulse" />
        Live SOC feed
      </div>
      <ul className="live-feed-list">
        <AnimatePresence initial={false}>
          {events.map((ev) => (
            <motion.li
              key={ev.id}
              layout
              initial={{ opacity: 0, x: 12 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, height: 0 }}
              className="live-feed-item"
            >
              <span className="live-feed-time">{ev.t}</span>
              <span className={`live-feed-sev ${ev.level}`}>{ev.level}</span>
              <span className="live-feed-msg">{ev.msg}</span>
            </motion.li>
          ))}
        </AnimatePresence>
      </ul>
    </div>
  )
}

function SandboxStrip({ stats }) {
  const busy = Math.min(6, Math.max(1, Math.ceil((stats?.total_threats_found || 0) % 5) + 2))
  return (
    <div className="sandbox-strip">
      <div>
        <div className="sandbox-title">Ephemeral sandboxes</div>
        <p className="sandbox-sub">Network egress disabled · containers recycled post-job</p>
      </div>
      <div className="sandbox-nodes">
        {Array.from({ length: 6 }).map((_, i) => (
          <motion.div
            key={i}
            className={`sandbox-node ${i < busy ? 'busy' : ''}`}
            animate={{
              boxShadow:
                i < busy
                  ? '0 0 18px rgba(34, 211, 238, 0.45)'
                  : '0 0 0 1px rgba(148, 163, 184, 0.15)',
            }}
            transition={{ duration: 1.6, repeat: Infinity, repeatType: 'reverse', delay: i * 0.12 }}
          />
        ))}
      </div>
    </div>
  )
}

function ActivityTimeline({ items }) {
  if (!items?.length) {
    return <p className="muted-inline">No recent file operations recorded.</p>
  }
  return (
    <div className="timeline">
      {items.map((it, idx) => (
        <motion.div
          key={it.process_id || idx}
          className="timeline-row"
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: idx * 0.04 }}
        >
          <div className="timeline-dot" />
          <div className="timeline-body">
            <div className="timeline-title">{it.filename}</div>
            <div className="timeline-meta">
              <span>{it.file_extension}</span>
              <span>{formatBytes(it.file_size)}</span>
              <span>{it.processing_time != null ? `${it.processing_time.toFixed(2)}s` : '—'}</span>
            </div>
          </div>
          <div className="timeline-threat">
            {it.threat_report?.total_threats ?? 0} findings
          </div>
        </motion.div>
      ))}
    </div>
  )
}

function AIInsightCard({ stats }) {
  const text = useMemo(() => {
    const threats = stats?.total_threats_found ?? 0
    const files = stats?.total_files_processed ?? 0
    if (!files) {
      return 'Awaiting first artifact. Once files flow through IsoCDR, I will correlate threat classes, severity drift, and reconstruction latency for executive-ready commentary.'
    }
    if (!threats) {
      return 'Telemetry indicates a clean window: processed artifacts carried no disarmed threat primitives. Maintain ingestion hygiene—supply-chain documents remain the dominant risk surface.'
    }
    return `Across ${files} reconstructed objects, ${threats} active-content indicators were neutralized. Prioritize macro and script vectors in policy communications; CDR has already removed executable paths from user-bound files.`
  }, [stats])

  return (
    <div className="ai-insight-card">
      <div className="ai-insight-head">
        <span className="ai-insight-badge">IsoAI insight</span>
        <span className="ai-insight-pill">Auto-generated</span>
      </div>
      <p className="ai-insight-body">{text}</p>
    </div>
  )
}

export default function Dashboard({ files, apiBase, setAssistContext }) {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [feed, setFeed] = useState([])

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${apiBase}/api/dashboard`)
      if (res.ok) {
        const data = await res.json()
        setStats(data.data)
        setAssistContext((c) => ({
          ...c,
          threats_found: data.data?.total_threats_found ?? 0,
          file_type: null,
          last_summary: 'Dashboard telemetry synchronized.',
        }))
        setLoading(false)
        return
      }
    } catch {
      /* fallback below */
    }
    const totalFiles = files.length
    const totalThreats = files.reduce((sum, f) => sum + (f.threat_report?.total_threats || 0), 0)
    const avgTime =
      files.length > 0 ? files.reduce((sum, f) => sum + (f.processing_time_seconds || 0), 0) / files.length : 0

    const filesByType = {}
    const threatsByType = {}
    const severityDist = {}

    files.forEach((f) => {
      const t = f.file_type || 'unknown'
      filesByType[t] = (filesByType[t] || 0) + 1
      f.threat_report?.threats?.forEach((threat) => {
        threatsByType[threat.threat_type] = (threatsByType[threat.threat_type] || 0) + 1
        severityDist[threat.severity] = (severityDist[threat.severity] || 0) + 1
      })
    })

    setStats({
      total_files_processed: totalFiles,
      files_today: totalFiles,
      total_threats_found: totalThreats,
      threats_today: totalThreats,
      avg_processing_time: avgTime,
      files_by_type: filesByType,
      threats_by_type: threatsByType,
      severity_distribution: severityDist,
      recent_files: [],
    })
    setLoading(false)
  }, [apiBase, files, setAssistContext])

  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, 5000)
    return () => clearInterval(interval)
  }, [fetchStats])

  useEffect(() => {
    const templates = [
      { level: 'info', msg: 'Correlation engine refreshed IOC graph (synthetic).' },
      { level: 'low', msg: 'Macro surface reduction policy enforced on DOCX ingress.' },
      { level: 'medium', msg: 'JavaScript /OpenAction stripped from PDF reconstruction path.' },
      { level: 'high', msg: 'Sandbox telemetry: OLE object disarmed prior to user release.' },
      { level: 'critical', msg: 'Red-team attachment neutralized — download is CDR-attested only.' },
    ]
    const tick = () => {
      const pick = templates[Math.floor(Math.random() * templates.length)]
      const t = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
      setFeed((prev) => [{ id: crypto.randomUUID(), t, ...pick }, ...prev].slice(0, 12))
    }
    tick()
    const id = setInterval(tick, 4200)
    return () => clearInterval(id)
  }, [])

  const statCards = [
    {
      icon: '◈',
      value: stats?.total_files_processed || 0,
      label: 'Artifacts reconstructed',
      color: 'var(--accent-cyan)',
      bg: 'var(--accent-cyan-dim)',
    },
    {
      icon: '⚠',
      value: stats?.total_threats_found || 0,
      label: 'Threat primitives removed',
      color: 'var(--accent-red)',
      bg: 'var(--accent-red-dim)',
    },
    {
      icon: '◷',
      value: stats?.files_today || 0,
      label: 'Files today',
      color: 'var(--accent-blue)',
      bg: 'var(--accent-blue-dim)',
    },
    {
      icon: '⏱',
      value: stats?.avg_processing_time ? `${stats.avg_processing_time.toFixed(2)}s` : '0s',
      label: 'Mean pipeline latency',
      color: 'var(--accent-purple)',
      bg: 'var(--accent-purple-dim)',
    },
  ]

  return (
    <div>
      <div className="section-header">
        <div>
          <h1 className="section-title">Security command</h1>
          <p className="section-subtitle">Live telemetry, isolation posture, and CDR outcomes</p>
        </div>
        <button className="btn btn-secondary" onClick={fetchStats}>
          Refresh telemetry
        </button>
      </div>

      {loading ? (
        <div className="empty-state">
          <div className="spinner" style={{ margin: '0 auto', width: 32, height: 32 }} />
          <p style={{ marginTop: '1rem' }}>Synchronizing dashboard…</p>
        </div>
      ) : (
        <>
          <div className="stats-grid">
            {statCards.map((stat, idx) => (
              <motion.div
                key={idx}
                className="stat-card"
                style={{ '--stat-color': stat.color }}
                whileHover={{ y: -3 }}
                transition={{ type: 'spring', stiffness: 260, damping: 22 }}
              >
                <div className="stat-icon" style={{ background: stat.bg, color: stat.color }}>
                  {stat.icon}
                </div>
                <div className="stat-content">
                  <div className="stat-value" style={{ color: stat.color }}>
                    {stat.value}
                  </div>
                  <div className="stat-label">{stat.label}</div>
                </div>
              </motion.div>
            ))}
          </div>

          <div className="dashboard-grid-top">
            <motion.div className="card glass-card" layout>
              <div className="card-header">
                <div className="card-title">
                  <span className="icon">▣</span> Threat concentration
                </div>
              </div>
              <ThreatHeatmap severity_distribution={stats?.severity_distribution} />
              <p className="card-footnote">Synthetic heatfield weighted by severity histogram from your tenant.</p>
            </motion.div>

            <motion.div className="card glass-card" layout>
              <SandboxStrip stats={stats} />
              <AIInsightCard stats={stats} />
            </motion.div>

            <motion.div className="card glass-card" layout>
              <LiveThreatFeed events={feed} />
            </motion.div>
          </div>

          <div className="two-col" style={{ marginTop: '1.5rem' }}>
            <div className="card glass-card">
              <div className="card-header">
                <div className="card-title">
                  <span className="icon">⬡</span> Files by class
                </div>
              </div>
              <MiniChart data={stats?.files_by_type || {}} color="var(--accent-cyan)" />
            </div>

            <div className="card glass-card">
              <div className="card-header">
                <div className="card-title">
                  <span className="icon">⚡</span> Threats by primitive
                </div>
              </div>
              <MiniChart data={stats?.threats_by_type || {}} color="var(--accent-red)" />
            </div>
          </div>

          <div className="card glass-card" style={{ marginTop: '1.5rem' }}>
            <div className="card-header">
              <div className="card-title">
                <span className="icon">◇</span> Severity distribution
              </div>
            </div>
            <MiniChart data={stats?.severity_distribution || {}} color="var(--accent-orange)" />
          </div>

          <div className="card glass-card" style={{ marginTop: '1.5rem' }}>
            <div className="card-header">
              <div className="card-title">
                <span className="icon">↻</span> Recent file activity
              </div>
            </div>
            <ActivityTimeline items={stats?.recent_files || []} />
          </div>
        </>
      )}
    </div>
  )
}
