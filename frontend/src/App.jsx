import { useState, useCallback, useEffect } from 'react'
import './index.css'
import Header from './components/Header'
import Dashboard from './components/Dashboard'
import Upload from './components/Upload'
import History from './components/History'
import IsoAI from './components/IsoAI'
import BackgroundShell from './components/BackgroundShell'

const API_BASE = 'http://localhost:8000'

function App() {
  const [currentPage, setCurrentPage] = useState('upload')
  const [processedFiles, setProcessedFiles] = useState([])
  const [activeUploads, setActiveUploads] = useState([])
  const [assistContext, setAssistContext] = useState(() => ({
    page: 'upload',
    filename: null,
    file_type: null,
    threats_found: 0,
    risk_score: null,
    last_summary: null,
  }))

  const addProcessedFile = useCallback((file) => {
    setProcessedFiles((prev) => [file, ...prev])
  }, [])

  const addActiveUpload = useCallback((upload) => {
    setActiveUploads((prev) => [upload, ...prev])
  }, [])

  const updateUpload = useCallback((clientId, updates) => {
    setActiveUploads((prev) =>
      prev.map((u) => {
        if (u.clientId !== clientId) return u
        const merged = { ...u, ...updates }
        if (typeof updates.terminalLogs === 'function') {
          merged.terminalLogs = updates.terminalLogs(u.terminalLogs || [])
        }
        return merged
      })
    )
    if (updates.status === 'completed' || updates.status === 'failed') {
      if (updates.result) {
        addProcessedFile(updates.result)
        const tr = updates.result.threat_report
        setAssistContext((c) => ({
          ...c,
          filename: updates.result.original_filename,
          file_type: updates.result.file_type,
          threats_found: tr?.total_threats ?? 0,
          risk_score: tr?.risk_score ?? null,
          last_summary: tr?.summary || null,
        }))
      }
    }
  }, [addProcessedFile])

  useEffect(() => {
    setAssistContext((c) => ({ ...c, page: currentPage }))
  }, [currentPage])

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return (
          <Dashboard
            files={processedFiles}
            apiBase={API_BASE}
            setAssistContext={setAssistContext}
          />
        )
      case 'upload':
        return (
          <Upload
            apiBase={API_BASE}
            activeUploads={activeUploads}
            addActiveUpload={addActiveUpload}
            updateUpload={updateUpload}
            setAssistContext={setAssistContext}
          />
        )
      case 'history':
        return <History files={processedFiles} apiBase={API_BASE} />
      default:
        return (
          <Upload
            apiBase={API_BASE}
            activeUploads={activeUploads}
            addActiveUpload={addActiveUpload}
            updateUpload={updateUpload}
            setAssistContext={setAssistContext}
          />
        )
    }
  }

  return (
    <div className="app-layout">
      <BackgroundShell />
      <Header currentPage={currentPage} setCurrentPage={setCurrentPage} />
      <main className="app-main">{renderPage()}</main>
      <IsoAI apiBase={API_BASE} assistContext={assistContext} />
    </div>
  )
}

export default App
