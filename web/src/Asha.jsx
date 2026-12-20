import { api } from './api.js'
import { Icon, Level, LoadState, time, useLive } from './ui.jsx'

export default function Asha({ t, lang }) {
  const { data, error, reload } = useLive(() => api.asha('rekha', lang), [lang])
  if (!data) return <LoadState t={t} error={error} reload={reload} />
  const visits = data.filter((r) => r.triage === 'RED' || r.triage === 'AMBER').length

  return (
    <div className="page narrow">
      <h1>{t.ashaTitle}</h1>
      <p className="lead">{t.ashaSub(visits, data.length)}</p>
      {error && <LoadState t={t} error reload={reload} />}
      <ul className="homes">
        {data.map((r) => (
          <li key={r.householdId} className={r.triage}>
            <div>
              <h2>{r.motherName} <small>{r.village}</small></h2>
              <Level level={r.triage} label={t.short[r.triage]} />
              {r.reasons.length > 0 && <p>{r.reasons.join(' · ')}</p>}
              <p className="muted">
                {t.days(r.babyAgeDays)}, {t.kg(r.birthWeightKg)}{r.lastCheckIn && `, ${time(r.lastCheckIn)}`}
              </p>
            </div>
            <a className="call" href={`tel:${r.phone}`} aria-label={t.callName(r.motherName)}><Icon name="phone" />{t.call}</a>
          </li>
        ))}
      </ul>
    </div>
  )
}
