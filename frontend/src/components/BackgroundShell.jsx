import { useEffect, useCallback } from 'react'

export default function BackgroundShell() {
  const onMove = useCallback((e) => {
    const x = (e.clientX / window.innerWidth) * 100
    const y = (e.clientY / window.innerHeight) * 100
    document.documentElement.style.setProperty('--pointer-x', `${x}%`)
    document.documentElement.style.setProperty('--pointer-y', `${y}%`)
  }, [])

  useEffect(() => {
    window.addEventListener('mousemove', onMove, { passive: true })
    return () => window.removeEventListener('mousemove', onMove)
  }, [onMove])

  return (
    <div className="bg-shell" aria-hidden>
      <div className="bg-shell-grid" />
      <div className="bg-shell-glow bg-shell-glow-a" />
      <div className="bg-shell-glow bg-shell-glow-b" />
      <div className="bg-shell-scanline" />
    </div>
  )
}
