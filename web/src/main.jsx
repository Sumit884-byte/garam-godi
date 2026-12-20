import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource/mukta/400.css'
import '@fontsource/mukta/600.css'
import '@fontsource/mukta/700.css'
import './style.css'
import Asha from './Asha.jsx'
import Dashboard from './Dashboard.jsx'
import Mother from './Mother.jsx'
import { STRINGS } from './strings.js'

const PAGES = { mother: Mother, asha: Asha, dashboard: Dashboard }

function currentPage() {
  const name = location.hash.slice(2)
  return PAGES[name] ? name : 'mother'
}

function App() {
  const [page, setPage] = useState(currentPage)
  const [lang, setLang] = useState('hi')
  const t = STRINGS[lang]
  const other = lang === 'hi' ? 'en' : 'hi'
  const Page = PAGES[page]

  useEffect(() => {
    const onHash = () => {
      setPage(currentPage())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  useEffect(() => { document.documentElement.lang = lang }, [lang])

  return (
    <>
      <p className="banner">{t.banner} <a href="tel:108">108</a></p>
      <header>
        <a className="brand" href="#/mother">
          <img src="/icon.svg" alt="" />
          <span><b>{t.name}</b><small>{t.tagline}</small></span>
        </a>
        <button className="lang" lang={other} onClick={() => setLang(other)}>{t.switchLang}</button>
        <nav>
          {Object.keys(PAGES).map((p) => (
            <a key={p} href={`#/${p}`} aria-current={p === page ? 'page' : undefined}>{t.tabs[p]}</a>
          ))}
        </nav>
      </header>
      <main><Page t={t} lang={lang} /></main>
    </>
  )
}

createRoot(document.getElementById('root')).render(<App />)
