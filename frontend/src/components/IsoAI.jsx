import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'

const DEFAULT_SUGGESTIONS = [
  'How does CDR sanitization work?',
  'What is Zero-Trust architecture?',
  'Explain detected threats in my last file',
  'How are macros and scripts neutralized?',
]

function formatInlineBold(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} className="iso-ai-strong">
          {part.slice(2, -2)}
        </strong>
      )
    }
    return <span key={i}>{part}</span>
  })
}

function MessageBody({ text }) {
  const blocks = text.split(/\n\n+/)
  return (
    <div className="iso-ai-msg-body">
      {blocks.map((block, idx) => (
        <p key={idx} className="iso-ai-msg-p">
          {block.split('\n').map((line, j) => (
            <span key={j}>
              {formatInlineBold(line)}
              {j < block.split('\n').length - 1 ? <br /> : null}
            </span>
          ))}
        </p>
      ))}
    </div>
  )
}

async function streamChat({ apiBase, message, context, onChunk, signal }) {
  const res = await fetch(`${apiBase}/api/ai/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ message, context }),
    signal,
  })

  if (!res.ok || !res.body) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `IsoAI service unavailable (${res.status})`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed.startsWith('data:')) continue
      const jsonStr = trimmed.slice(5).trim()
      if (!jsonStr) continue
      try {
        const data = JSON.parse(jsonStr)
        if (data.content) onChunk(data.content)
        if (data.done) return
      } catch {
        /* ignore parse errors for partial chunks */
      }
    }
  }
}

function ThinkingDots() {
  return (
    <span className="iso-ai-thinking" aria-hidden>
      <span className="iso-ai-dot" />
      <span className="iso-ai-dot" />
      <span className="iso-ai-dot" />
    </span>
  )
}

export default function IsoAI({ apiBase, assistContext }) {
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState(() => [
    {
      id: 'welcome',
      role: 'assistant',
      text:
        'IsoAI online. I am your embedded cybersecurity intelligence layer for IsoCDR. Ask about CDR pipelines, Zero-Trust isolation, threat findings, or sanitization policy. I will respond with operational-grade clarity.',
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [streamingId, setStreamingId] = useState(null)
  const [suggestions, setSuggestions] = useState(DEFAULT_SUGGESTIONS)
  const listRef = useRef(null)
  const abortRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const r = await fetch(`${apiBase}/api/ai/suggestions`)
        if (!r.ok) return
        const data = await r.json()
        if (!cancelled && Array.isArray(data.suggestions) && data.suggestions.length) {
          setSuggestions(data.suggestions)
        }
      } catch {
        /* keep defaults */
      }
    })()
    return () => { cancelled = true }
  }, [apiBase])

  useEffect(() => {
    if (!listRef.current) return
    listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages, sending, open])

  const sendMessage = useCallback(
    async (raw) => {
      const text = (raw ?? input).trim()
      if (!text || sending) return

      abortRef.current?.abort()
      const ac = new AbortController()
      abortRef.current = ac

      const userId = crypto.randomUUID()
      const asstId = crypto.randomUUID()
      setInput('')
      setSending(true)
      setMessages((m) => [...m, { id: userId, role: 'user', text }])
      setMessages((m) => [...m, { id: asstId, role: 'assistant', text: '' }])
      setStreamingId(asstId)

      const context = {
        page: assistContext?.page,
        file_type: assistContext?.file_type,
        threats_found: assistContext?.threats_found,
        filename: assistContext?.filename,
        last_summary: assistContext?.last_summary,
      }

      try {
        let acc = ''
        await streamChat({
          apiBase,
          message: text,
          context,
          signal: ac.signal,
          onChunk: (chunk) => {
            acc += chunk
            setMessages((m) =>
              m.map((msg) =>
                msg.id === asstId ? { ...msg, text: acc } : msg
              )
            )
          },
        })
      } catch (e) {
        if (e.name === 'AbortError') return
        const fallback =
          'The IsoAI intelligence plane could not be reached. Confirm the IsoCDR API is running and CORS allows this origin. I remain available once connectivity is restored.'
        setMessages((m) =>
          m.map((msg) =>
            msg.id === asstId
              ? { ...msg, text: fallback }
              : msg
          )
        )
      } finally {
        setStreamingId(null)
        setSending(false)
      }
    },
    [apiBase, assistContext, input, sending]
  )

  return (
    <>
      <motion.button
        type="button"
        className="iso-ai-fab"
        onClick={() => setOpen((v) => !v)}
        whileHover={{ scale: 1.04 }}
        whileTap={{ scale: 0.97 }}
        initial={false}
        animate={{
          boxShadow: open
            ? '0 0 0 2px rgba(56, 189, 248, 0.45), 0 0 48px rgba(34, 211, 238, 0.35)'
            : '0 0 0 1px rgba(56, 189, 248, 0.25), 0 12px 40px rgba(0, 0, 0, 0.55)',
        }}
        transition={{ type: 'spring', stiffness: 260, damping: 22 }}
        aria-expanded={open}
        aria-label={open ? 'Close IsoAI assistant' : 'Open IsoAI assistant'}
      >
        <span className="iso-ai-fab-ring" />
        <span className="iso-ai-fab-core">IA</span>
      </motion.button>

      <AnimatePresence>
        {open && (
          <motion.div
            className="iso-ai-panel"
            role="dialog"
            aria-label="IsoAI cybersecurity assistant"
            initial={{ opacity: 0, y: 28, scale: 0.94, filter: 'blur(8px)' }}
            animate={{ opacity: 1, y: 0, scale: 1, filter: 'blur(0px)' }}
            exit={{ opacity: 0, y: 20, scale: 0.96, filter: 'blur(6px)' }}
            transition={{ type: 'spring', stiffness: 320, damping: 28 }}
          >
            <header className="iso-ai-header">
              <div>
                <div className="iso-ai-title-row">
                  <span className="iso-ai-badge">IsoAI</span>
                  <span className="iso-ai-sub">Security Copilot</span>
                </div>
                <p className="iso-ai-tagline">
                  Operational intelligence for Zero-Trust CDR.
                </p>
              </div>
              <button
                type="button"
                className="iso-ai-close"
                onClick={() => setOpen(false)}
                aria-label="Close"
              >
                ×
              </button>
            </header>

            <div className="iso-ai-context" role="status">
              <span className="iso-ai-context-label">Context</span>
              <span className="iso-ai-context-val">
                {assistContext?.page || '—'}
                {assistContext?.filename
                  ? ` · ${assistContext.filename}`
                  : ''}
              </span>
            </div>

            <div className="iso-ai-messages" ref={listRef}>
              {messages.map((msg) => (
                <motion.div
                  key={msg.id}
                  layout
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`iso-ai-row iso-ai-row-${msg.role}`}
                >
                  <div
                    className={`iso-ai-bubble iso-ai-bubble-${msg.role} ${
                      streamingId === msg.id ? 'iso-ai-bubble-stream' : ''
                    }`}
                  >
                    {msg.role === 'assistant' &&
                    streamingId === msg.id &&
                    !msg.text ? (
                      <div className="iso-ai-typing">
                        Synthesizing response
                        <ThinkingDots />
                      </div>
                    ) : null}
                    {msg.text ? <MessageBody text={msg.text} /> : null}
                  </div>
                </motion.div>
              ))}
            </div>

            <div className="iso-ai-chips">
              {suggestions.slice(0, 4).map((s) => (
                <button
                  key={s}
                  type="button"
                  className="iso-ai-chip"
                  onClick={() => sendMessage(s)}
                  disabled={sending}
                >
                  {s}
                </button>
              ))}
            </div>

            <form
              className="iso-ai-form"
              onSubmit={(e) => {
                e.preventDefault()
                sendMessage()
              }}
            >
              <input
                className="iso-ai-input"
                placeholder="Ask about CDR, threats, or Zero-Trust…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending}
              />
              <button
                type="submit"
                className="iso-ai-send"
                disabled={sending || !input.trim()}
              >
                Send
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  )
}
