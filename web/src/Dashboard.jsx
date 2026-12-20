import { useState } from 'react'
import { api } from './api.js'
import { Icon, Level, LoadState, time, useLive } from './ui.jsx'

const ORDER = ['RED', 'AMBER', 'PENDING', 'GREEN']

function ColdNight({ t, lang, cold, reload }) {
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  async function check(force) {
    setBusy(true)
    setFailed(false)
    try {
      await api.coldNight(force)
      await reload()
    } catch {
      setFailed(true)
    }
    setBusy(false)
  }

  return (
    <section>
      <h2>{t.cold}</h2>
      <p className="muted">{!cold ? t.notChecked : cold.forced ? t.forced : t.limit(cold.limitC)}</p>
      {cold && (
        <ul className="villages">
          {Object.entries(cold.villages).map(([name, v]) => (
            <li key={name}>
              <b>{lang === 'hi' ? v.nameHi : name}</b>
              <span>{v.minC == null ? '–' : `${v.minC}°C`}</span>
              <span className={v.cold ? 'is-cold' : 'muted'}>{v.cold && <Icon name="cold" />}{v.cold ? t.isCold : t.notCold}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="actions">
        <button className="primary" disabled={busy} onClick={() => check(true)}>{t.force}</button>
        <button className="quiet" disabled={busy} onClick={() => check(false)}>{t.real}</button>
      </div>
      {failed && <p className="notice" role="alert">{t.loadFailed}</p>}
    </section>
  )
}

export default function Dashboard({ t, lang }) {
  const { data: d, error, reload } = useLive(() => api.dashboard(lang), [lang])
  if (!d) return <LoadState t={t} error={error} reload={reload} />

  return (
    <div className="page">
      {error && <LoadState t={t} error reload={reload} />}
      <div className="figures">
        <p className="hero"><b>{d.counts.RED + d.counts.AMBER}</b><span>{t.visits}<br /><small>{t.outOf(d.households)}</small></span></p>
        <p><b>{d.counts.GREEN}</b><span>{t.noVisit}</span></p>
        <p><b>{d.kmcHoursAvg ?? '–'}</b><span>{t.kmc}</span></p>
      </div>

      <div className="columns">
        <section>
          <h2>{t.tonight}</h2>
          <div className="bar" role="img" aria-label={ORDER.map((l) => `${t.levels[l]}: ${d.counts[l]}`).join(', ')}>
            {ORDER.filter((l) => d.counts[l] > 0).map((l) => (
              <i key={l} className={l} style={{ flexGrow: d.counts[l] }} title={`${t.levels[l]}: ${d.counts[l]}`} />
            ))}
          </div>
          <ul className="legend">
            {ORDER.map((l) => <li key={l}><Level level={l} label={t.levels[l]} /><b>{d.counts[l]}</b></li>)}
          </ul>
        </section>
        <ColdNight t={t} lang={lang} cold={d.coldNight} reload={reload} />
      </div>

      <section>
        <h2>{t.latest}</h2>
        {d.checkIns.length === 0 ? <p className="muted">{t.noneYet}</p> : (
          <div className="scroll">
            <table>
              <thead><tr>{Object.values(t.cols).map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
              <tbody>
                {d.checkIns.map((c) => (
                  <tr key={c.householdId}>
                    <th scope="row">{c.motherName}</th>
                    <td>{c.village}</td>
                    <td><Level level={c.triage} label={t.levels[c.triage]} /></td>
                    <td className="reasons">{c.reasons.join(' · ') || '–'}</td>
                    <td className="num">{time(c.lastCheckIn)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
