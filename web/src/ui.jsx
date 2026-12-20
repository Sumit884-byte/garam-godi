import { useCallback, useEffect, useState } from 'react'

const PATHS = {
  RED: 'M12 3 2 20h20L12 3Zm0 6v5m0 3v.5',
  AMBER: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 4v6m0 3v.5',
  GREEN: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm-4 9 3 3 5-6',
  PENDING: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm-4 9h.5m3.5 0h.5m3.5 0h.5',
  phone: 'M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A15 15 0 0 1 3 6a2 2 0 0 1 2-2Z',
  mic: 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Zm-7 8a7 7 0 0 0 14 0m-7 7v3',
  sound: 'M4 9v6h4l5 4V5L8 9H4Zm12 0a4 4 0 0 1 0 6m2.5-8.5a8 8 0 0 1 0 11',
  mute: 'M4 9v6h4l5 4V5L8 9H4Zm12.5.5 5 5m0-5-5 5',
  send: 'M4 12h15m-6-6 6 6-6 6',
  cold: 'M12 2v20M3.5 7l17 10m0-10-17 10M9 3.5l3 3 3-3m-6 17 3-3 3 3',
}

export const Icon = ({ name }) => (
  <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>
)

export const Level = ({ level, label }) => (
  <span className={`level ${level}`}><Icon name={level} />{label}</span>
)

/** Load data, refresh it every 10 s while the page is visible, and allow a manual reload. */
export function useLive(load, deps) {
  const [state, setState] = useState({ data: null, error: false })
  const fetcher = useCallback(load, deps)
  const reload = useCallback(async () => {
    try {
      const data = await fetcher()
      setState({ data, error: false })
    } catch {
      setState((s) => ({ ...s, error: true }))
    }
  }, [fetcher])
  useEffect(() => {
    reload()
    const timer = setInterval(() => document.visibilityState === 'visible' && reload(), 10000)
    return () => clearInterval(timer)
  }, [reload])
  return { ...state, reload }
}

export const LoadState = ({ t, error, reload }) =>
  error ? (
    <div className="notice" role="alert">{t.loadFailed} <button className="quiet" onClick={reload}>{t.retry}</button></div>
  ) : (
    <p className="muted" role="status">{t.loading}…</p>
  )

export const time = (iso) =>
  new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' })
