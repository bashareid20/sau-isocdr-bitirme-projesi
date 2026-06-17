import { useState, useEffect } from 'react'

const FILE_TYPE_ICONS = {
  '.pdf': '📄', '.docx': '📝', '.xlsx': '📊', '.pptx': '📽',
  '.png': '🖼', '.jpg': '🖼', '.jpeg': '🖼', '.gif': '🖼',
}

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  return d.toLocaleString()
}

export default function History({ files, apiBase }) {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchHistory()
  }, [])

  const fetchHistory = async () => {
    try {
      const res = await fetch(`${apiBase}/api/history`)
      if (res.ok) {
        const data = await res.json()
        setHistory(data.data || [])
      }
    } catch {
      setHistory(files || [])
    }
    setLoading(false)
  }

  const handleDownload = (processId) => {
    window.open(`${apiBase}/api/download/${processId}`, '_blank')
  }

  return (
    <div>
      <div className="section-header">
        <div>
          <h1 className="section-title">📋 Processing History</h1>
          <p className="section-subtitle">Complete audit trail of sanitized files</p>
        </div>
        <button className="btn btn-secondary" onClick={fetchHistory}>
          🔄 Refresh
        </button>
      </div>

      {loading ? (
        <div className="empty-state">
          <div className="spinner" style={{ margin: '0 auto', width: 32, height: 32 }} />
          <p style={{ marginTop: '1rem' }}>Loading history...</p>
        </div>
      ) : history.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">📭</div>
          <p>No files processed yet</p>
          <p style={{ fontSize: '0.8rem', marginTop: '0.5rem', color: 'var(--text-muted)' }}>
            Upload files to see processing history
          </p>
        </div>
      ) : (
        <div className="card glass-card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="history-table">
            <thead>
              <tr>
                <th>File</th>
                <th>Type</th>
                <th>Size</th>
                <th>Threats</th>
                <th>Risk</th>
                <th>Time</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {history.map((item, idx) => {
                const ext = item.file_type || ''
                const icon = FILE_TYPE_ICONS[ext] || '📄'
                const threats = item.threat_report?.total_threats || 0
                const risk = item.threat_report?.risk_score || 0
                const riskClass = risk <= 10 ? 'low' : risk <= 40 ? 'medium' : 'high'

                return (
                  <tr key={item.process_id || idx}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span>{icon}</span>
                        <span style={{ fontWeight: 500, maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {item.original_filename}
                        </span>
                      </div>
                    </td>
                    <td>
                      <span className="format-badge">{ext}</span>
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>
                      {formatBytes(item.original_size)}
                    </td>
                    <td>
                      <span style={{
                        fontFamily: 'var(--font-mono)', fontWeight: 700,
                        color: threats > 0 ? 'var(--accent-red)' : 'var(--accent-green)'
                      }}>
                        {threats}
                      </span>
                    </td>
                    <td>
                      <span className={`risk-score ${riskClass}`} style={{ fontSize: '1rem' }}>
                        {risk.toFixed(0)}
                      </span>
                    </td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                      {item.processing_time_seconds?.toFixed(2)}s
                    </td>
                    <td>
                      <span className={`status-badge ${item.status}`}>
                        {item.status}
                      </span>
                    </td>
                    <td>
                      {item.status === 'completed' && (
                        <button
                          className="btn btn-ghost"
                          style={{ padding: '4px 10px', fontSize: '0.8rem' }}
                          onClick={() => handleDownload(item.process_id)}
                        >
                          ⬇ Download
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
