import { motion } from 'framer-motion'

export default function Header({ currentPage, setCurrentPage }) {
  const pages = [
    { id: 'upload', label: 'Upload', short: 'Ingest' },
    { id: 'dashboard', label: 'Dashboard', short: 'Command' },
    { id: 'history', label: 'History', short: 'Audit' },
  ]

  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="logo-block">
          <motion.div
            className="logo-mark"
            animate={{ rotate: [0, 2, -2, 0] }}
            transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}
          >
            <span className="logo-orbit" />
            <span className="logo-core">I</span>
          </motion.div>
          <div className="logo-copy">
            <div className="logo-title-row">
              <span className="logo-title">IsoCDR</span>
              <span className="logo-badge">Enterprise CDR</span>
            </div>
            <p className="logo-tagline">Trust Nothing. Rebuild Everything.</p>
          </div>
        </div>
        <nav className="nav-links">
          {pages.map((page) => (
            <button
              key={page.id}
              className={`nav-link ${currentPage === page.id ? 'active' : ''}`}
              onClick={() => setCurrentPage(page.id)}
              type="button"
            >
              <span className="nav-short">{page.short}</span>
              <span className="nav-full">{page.label}</span>
            </button>
          ))}
        </nav>
      </div>
    </header>
  )
}
