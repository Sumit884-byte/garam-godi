import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { Icon, Level } from './ui.jsx'

const HOMES = {
  hi: ['सुनीता', 'मीना', 'राधा', 'कविता', 'पूजा', 'गीता', 'शबनम', 'अनीता', 'ममता', 'फ़रीदा', 'लक्ष्मी', 'सीमा'],
  en: ['Sunita', 'Meena', 'Radha', 'Kavita', 'Pooja', 'Geeta', 'Shabnam', 'Anita', 'Mamta', 'Farida', 'Lakshmi', 'Seema'],
}
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition

function say(text, lang) {
  if (!window.speechSynthesis) return
  speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
  u.rate = 0.9
  speechSynthesis.speak(u)
}

const hush = () => window.speechSynthesis?.cancel()

function Result({ t, result, onAgain }) {
  const card = useRef(null)
  useEffect(() => {
    card.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [])
  return (
    <section ref={card} className={`result ${result.triage}`}>
      <Level level={result.triage} label={t.levels[result.triage]} />
      <h2>{result.reply}</h2>
      {result.triage === 'RED' && <a className="call108" href="tel:108"><Icon name="phone" />{t.call108}</a>}
      <h3>{t.doNow}</h3>
      <ol>{result.guide.map((g) => <li key={g}>{g}</li>)}</ol>
      {result.reasons.length > 0 && (
        <>
          <h3>{t.why}</h3>
          <ul>{result.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
        </>
      )}
      <button className="quiet" onClick={onAgain}>{t.again}</button>
    </section>
  )
}

export default function Mother({ t, lang }) {
  const [home, setHome] = useState('1')
  const [session, setSession] = useState(() => crypto.randomUUID())
  const [info, setInfo] = useState(null)
  const [log, setLog] = useState([]) // { from: 'app' | 'mother', text }
  const [turn, setTurn] = useState(null) // the latest API response
  const [text, setText] = useState('')
  const [status, setStatus] = useState('idle') // idle | waiting | listening
  const [problem, setProblem] = useState(null) // { message, retry? }
  const [aloud, setAloud] = useState(false)
  const bottom = useRef(null)
  const mic = useRef(null)
  const latest = useRef(0)

  async function post(message) {
    const id = ++latest.current
    setProblem(null)
    setStatus('waiting')
    try {
      const out = await api.message({ householdId: home, sessionId: session, text: message, lang })
      if (id !== latest.current) return // the home or language changed meanwhile
      setTurn(out)
      if (!out.done) setLog((l) => [...l, { from: 'app', text: out.reply }])
      if (aloud) say(out.done ? [out.reply, ...out.guide].join(' ') : out.reply, lang)
    } catch {
      if (id === latest.current) setProblem({ message: t.failed, retry: () => post(message) })
    }
    if (id === latest.current) setStatus('idle')
  }

  // A new session starts with a greeting. A language switch repeats the current question.
  useEffect(() => {
    api.household(home, lang).then(setInfo, () => setInfo(null))
    post('')
    return () => mic.current?.abort()
  }, [session, lang])

  useEffect(() => {
    if (!turn?.done) bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [log, status, turn])

  function restart(nextHome = home) {
    hush()
    setHome(nextHome)
    setSession(crypto.randomUUID())
    setInfo(null)
    setLog([])
    setTurn(null)
    setText('')
  }

  function send(message) {
    const clean = message.trim()
    if (!clean) return
    hush()
    setLog((l) => [...l, { from: 'mother', text: clean }])
    setText('')
    post(clean)
  }

  function listen() {
    if (status === 'listening') {
      mic.current.stop()
      return
    }
    hush()
    const rec = new Recognition()
    mic.current = rec
    rec.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
    rec.onresult = (e) => send(e.results[0][0].transcript)
    rec.onerror = (e) => {
      if (e.error !== 'aborted') setProblem({ message: e.error === 'no-speech' ? t.micSilent : t.micBlocked })
    }
    rec.onend = () => setStatus((s) => (s === 'listening' ? 'idle' : s))
    setProblem(null)
    setStatus('listening')
    rec.start()
  }

  function toggleAloud() {
    if (aloud) hush()
    else say(turn.reply, lang)
    setAloud(!aloud)
  }

  const waiting = status === 'waiting'
  return (
    <div className="chat">
      <div className="who">
        <div>
          <h1>{HOMES[lang][home - 1]}</h1>
          <p>{info ? t.baby(info.babyAgeDays, info.birthWeightKg) : '\u00a0'}</p>
        </div>
        <label>{t.home}
          <select value={home} onChange={(e) => restart(e.target.value)}>
            {HOMES[lang].map((n, i) => <option key={n} value={String(i + 1)}>{n}</option>)}
          </select>
        </label>
        {info?.coldTonight && <p className="cold"><Icon name="cold" />{t.coldTonight}</p>}
      </div>

      <div className="log" role="log" aria-live="polite">
        {log.map((m, i) => <p key={i} className={m.from}>{m.text}</p>)}
        {waiting && <p className="app typing" aria-label={t.waiting}><i /><i /><i /></p>}
        {problem && (
          <div className="notice" role="alert">{problem.message}
            {problem.retry && <button className="quiet" onClick={problem.retry}>{t.retry}</button>}
          </div>
        )}
        {turn?.done && !waiting && <Result t={t} result={turn} onAgain={() => restart()} />}
      </div>

      {turn && !turn.done && (
        <div className="answer">
          <div className="answer-top">
            <span className="muted">{t.of(turn.progress.answered, turn.progress.total)}</span>
            {window.speechSynthesis && (
              <button className="quiet" aria-pressed={aloud} onClick={toggleAloud}>
                <Icon name={aloud ? 'sound' : 'mute'} />{t.readAloud}
              </button>
            )}
          </div>
          <div className="options">
            {turn.options.map((o) => <button key={o} disabled={waiting} onClick={() => send(o)}>{o}</button>)}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); if (!waiting) send(text) }}>
            {Recognition && (
              <button type="button" className={`mic ${status}`} disabled={waiting} onClick={listen}
                aria-label={t.speak} aria-pressed={status === 'listening'}><Icon name="mic" /></button>
            )}
            <input value={text} maxLength={1000} onChange={(e) => setText(e.target.value)} aria-label={t.type}
              placeholder={status === 'listening' ? t.listening : t.type} />
            <button className="send" disabled={!text.trim() || waiting} aria-label={t.send}><Icon name="send" /></button>
          </form>
        </div>
      )}
      <div ref={bottom} />
    </div>
  )
}
