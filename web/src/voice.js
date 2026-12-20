// Read-aloud with pre-recorded Kokoro clips (made by infra/make_voice.py).
// Sentences without a clip, such as replies the language model worded itself, use the browser voice.
import clips from './voice.json'

const SENTENCE = /[^।.?!]+[।.?!]*/g // must match infra/make_voice.py
const sentences = (text) => (text.match(SENTENCE) || []).map((s) => s.split(/\s+/).filter(Boolean).join(' ')).filter(Boolean)

const player = typeof Audio === 'undefined' ? null : new Audio() // one element, so Safari keeps it unlocked
let turn = 0

function clip(file, id) {
  return new Promise((done) => {
    if (id !== turn) return done()
    player.onended = player.onerror = () => done()
    player.src = `${import.meta.env.BASE_URL}voice/${file}`
    player.play().catch(() => done())
  })
}

function browserVoice(text, lang, id) {
  return new Promise((done) => {
    if (id !== turn || !window.speechSynthesis) return done()
    const u = new SpeechSynthesisUtterance(text)
    u.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
    u.rate = 0.9
    u.onend = u.onerror = () => done()
    speechSynthesis.speak(u)
  })
}

export function hush() {
  turn++
  if (player) {
    player.pause()
    player.onended = player.onerror = null
  }
  window.speechSynthesis?.cancel()
}

export async function say(text, lang) {
  hush()
  const id = turn
  for (const s of sentences(text)) {
    if (id !== turn) return
    const file = player && clips[`${lang}|${s}`]
    await (file ? clip(file, id) : browserVoice(s, lang, id))
  }
}

export const canSpeak = Boolean(player || window.speechSynthesis)
